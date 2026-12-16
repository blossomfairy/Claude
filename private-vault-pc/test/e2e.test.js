'use strict';
// End-to-end test: drives the real app with Playwright's Electron support.
// Linux (headless):  xvfb-run -a npm run test:e2e      Windows/macOS:  npm run test:e2e
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const dgram = require('node:dgram');
const http = require('node:http');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const zlib = require('node:zlib');
const { spawnSync, execSync } = require('node:child_process');

function loadPlaywright() {
  try { return require('playwright'); } catch { /* fall through to the global install */ }
  const root = execSync('npm root -g', { encoding: 'utf8' }).trim();
  return require(path.join(root, 'playwright'));
}
const { _electron } = loadPlaywright();

const APP_DIR = path.join(__dirname, '..');
const PASSWORD = 'correct horse battery staple';
const UUID_FILE = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.(bin|thm|meta)$/;
const rand = () => crypto.randomBytes(6).toString('hex');

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-e2e-'));
const userData = path.join(work, 'userdata');
const srcDir = path.join(work, 'originals');
fs.mkdirSync(userData);
fs.mkdirSync(srcDir);

// ---------- fixtures ----------
function pngChunk(type, data) {
  const body = Buffer.concat([Buffer.from(type, 'latin1'), data]);
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(zlib.crc32(body) >>> 0);
  return Buffer.concat([len, body, crc]);
}
function makePng(w, h, marker) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2; // 8-bit RGB
  const raw = Buffer.alloc(h * (1 + w * 3));
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const o = y * (1 + w * 3) + 1 + x * 3;
    raw[o] = (x * 4) & 255; raw[o + 1] = (y * 4) & 255; raw[o + 2] = 160;
  }
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    pngChunk('IHDR', ihdr),
    pngChunk('tEXt', Buffer.from('Comment\0' + marker, 'latin1')), // uncompressed, so the marker is literally in the file
    pngChunk('IDAT', zlib.deflateSync(raw)),
    pngChunk('IEND', Buffer.alloc(0)),
  ]);
}

const pngMarker = `PVMARK-PNG-${crypto.randomBytes(16).toString('hex')}`;
const heicMarker = `PVMARK-HEIC-${crypto.randomBytes(16).toString('hex')}`;
const pngName = `secret-holiday-${rand()}.png`;
const heicName = `odd-format-${rand()}.heic`;
const mp4Name = `private-clip-${rand()}.mp4`;
const png2Name = `to-be-removed-${rand()}.png`;
const pngPath = path.join(srcDir, pngName);
const heicPath = path.join(srcDir, heicName);
const mp4Path = path.join(srcDir, mp4Name);
const png2Path = path.join(srcDir, png2Name);
const pngBytes = makePng(64, 48, pngMarker);
fs.writeFileSync(pngPath, pngBytes);
fs.writeFileSync(png2Path, makePng(40, 40, pngMarker));
fs.writeFileSync(heicPath, Buffer.concat([crypto.randomBytes(5000), Buffer.from(heicMarker), crypto.randomBytes(5000)]));

let haveVideo = false;
let mp4Bytes = null;
{
  // ~20 MB of noisy H.264 with the index (moov) at the end: playing and seeking needs real Range requests.
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=size=640x360:rate=30,noise=alls=60:allf=t', '-t', '8',
    '-c:v', 'libx264', '-preset', 'ultrafast', '-b:v', '20M', '-minrate', '20M', '-maxrate', '20M', '-bufsize', '20M',
    '-g', '30', '-pix_fmt', 'yuv420p', mp4Path], { encoding: 'utf8' });
  haveVideo = r.status === 0 && fs.existsSync(mp4Path);
  if (haveVideo) mp4Bytes = fs.readFileSync(mp4Path);
  else console.log('NOTE: ffmpeg with libx264 not available — video assertions are SKIPPED.', r.error ? r.error.message : r.stderr);
}
const markers = [
  ['png marker', Buffer.from(pngMarker)],
  ['heic marker', Buffer.from(heicMarker)],
  ['png pixel data', pngBytes.subarray(pngBytes.length - 60, pngBytes.length - 20)],
];
if (haveVideo) {
  const mid = Math.floor(mp4Bytes.length / 2);
  markers.push(['mp4 middle bytes', mp4Bytes.subarray(mid, mid + 32)], ['mp4 start bytes', mp4Bytes.subarray(48, 80)]);
}
for (const n of [pngName, heicName, mp4Name, png2Name]) {
  markers.push([`file name ${n}`, Buffer.from(n, 'utf8')], [`file name ${n} (utf16)`, Buffer.from(n, 'utf16le')]);
}

function walk(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p));
    else if (e.isFile()) out.push(p);
  }
  return out;
}
/** Scans every file under the app's data dir for plaintext fragments and original names. */
function scanForPlaintext() {
  const files = walk(userData);
  const hits = [];
  for (const f of files) {
    const data = fs.readFileSync(f);
    for (const [label, needle] of markers) if (data.includes(needle)) hits.push(`${label} in ${path.relative(userData, f)}`);
    for (const n of [pngName, heicName, mp4Name, png2Name]) if (f.includes(n)) hits.push(`name in path ${f}`);
  }
  return { count: files.length, hits };
}

// ---------- app ----------
let app, page, server, serverHits = 0, serverUrl;
const main = (fn, arg) => app.evaluate(fn, arg);
const vaultState = () => main(() => globalThis.__pvTest.state());
const screen = name => page.waitForSelector(`body[data-screen="${name}"]`, { timeout: 30000 });
const itemsDir = path.join(userData, 'vault', 'items');

async function unlock(pw = PASSWORD) {
  await screen('unlock');
  await page.fill('#unlock-pw', pw);
  await page.click('#unlock-go');
}
/** The wipe confirmation is a native dialog in the main process; tests answer it here (0 = Cancel, 1 = Wipe). */
async function stubWipeConfirm(response) {
  await main(({ dialog }, r) => { globalThis.__wipeAsked = 0; dialog.showMessageBox = async () => { globalThis.__wipeAsked++; return { response: r }; }; }, response);
}
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function stubDialog(paths) {
  await main(({ dialog }, p) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: p }); }, paths);
}
async function vaultFetch(urlPath, range) {
  return main(async ({ session }, { urlPath, range }) => {
    const r = await session.fromPartition('vault').fetch('vault://app' + urlPath, range ? { headers: { Range: range } } : {});
    const body = Buffer.from(await r.arrayBuffer());
    return { status: r.status, headers: Object.fromEntries(r.headers.entries()), body: body.toString('base64') };
  }, { urlPath, range });
}
const waitCount = n => page.waitForSelector(`body[data-count="${n}"][data-thumbs="done"]`, { timeout: 60000 });

test.before(async () => {
  server = http.createServer((_q, s) => { serverHits++; s.end('reached'); });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  serverUrl = `http://127.0.0.1:${server.address().port}/`;
  const args = [APP_DIR];
  if (process.platform === 'linux' && process.getuid && process.getuid() === 0) args.push('--no-sandbox'); // Chromium refuses root otherwise
  app = await _electron.launch({
    executablePath: require(path.join(APP_DIR, 'node_modules', 'electron')),
    args,
    timeout: 60000,
    env: { ...process.env, PRIVATE_VAULT_USER_DATA: userData },
  });
  page = await app.firstWindow();
  page.on('pageerror', e => console.log('PAGE ERROR', e.message));
});

test.after(async () => {
  if (app) await app.close().catch(() => {});
  if (server) server.close();
  fs.rmSync(work, { recursive: true, force: true });
});

test('uses the temp data dir and starts on the setup screen', async () => {
  assert.equal(await main(({ app }) => app.getPath('userData')), userData);
  assert.equal(await main(({ app }) => app.isPackaged), false);
  assert.equal(await main(() => globalThis.__pvTest.dev), true);
  await screen('setup');
  assert.match(await page.textContent('#setup-rule'), /At least 10 characters/);
});

test('renderer has no Node access and only the narrow bridge', async () => {
  const r = await page.evaluate(() => ({
    require: typeof window.require, process: typeof window.process, module: typeof window.module,
    buffer: typeof window.Buffer, global: typeof window.global, ipc: typeof window.ipcRenderer,
    pv: Object.keys(window.pv).sort(), frozen: Object.isFrozen(window.pv), url: location.href,
  }));
  assert.equal(r.require, 'undefined');
  assert.equal(r.process, 'undefined');
  assert.equal(r.module, 'undefined');
  assert.equal(r.buffer, 'undefined');
  assert.equal(r.global, 'undefined');
  assert.equal(r.ipc, 'undefined');
  assert.equal(r.url, 'vault://app/ui/index.html');
  assert.deepEqual(r.pv, ['activity', 'addContact', 'cameraClose', 'cameraOpen', 'contacts', 'create', 'identity', 'importMedia',
    'list', 'lock', 'onImportProgress', 'onShareProgress', 'openIdentity', 'photo', 'previewContact', 'recAbort', 'recChunk', 'recStart', 'recStop',
    'receive', 'remove', 'removeContact', 'saveIdentity', 'send', 'setName', 'setThumb', 'state', 'unlock', 'wipe']);
  const prefs = await main(({ BrowserWindow, Menu }) => {
    const w = BrowserWindow.getAllWindows()[0];
    const p = w.webContents.getLastWebPreferences();
    return { sandbox: p.sandbox, ctx: p.contextIsolation, node: p.nodeIntegration, sec: p.webSecurity,
      persistent: w.webContents.session.isPersistent(), storage: w.webContents.session.storagePath, menu: !!Menu.getApplicationMenu() };
  });
  assert.deepEqual(prefs, { sandbox: true, ctx: true, node: false, sec: true, persistent: false, storage: null, menu: false });
});

test('bridge rejects malformed arguments', async () => {
  const r = await page.evaluate(async () => {
    const tryIt = async f => { try { const v = await f(); return v && v.ok === false ? 'refused:' + v.code : 'accepted'; } catch (e) { return 'threw'; } };
    return {
      traversal: await tryIt(() => window.pv.remove('../../key.json')),
      upper: await tryIt(() => window.pv.remove('AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA')),
      thumbId: await tryIt(() => window.pv.setThumb('..\\..\\x', new Uint8Array([255, 216, 255, 0]))),
      thumbType: await tryIt(() => window.pv.setThumb('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'text')),
      importArg: await tryIt(() => window.pv.importMedia('yes')),
      pwType: await tryIt(() => window.pv.unlock({ length: 12 })),
      lockedList: await tryIt(() => window.pv.list()),
    };
  });
  assert.deepEqual(r, { traversal: 'threw', upper: 'threw', thumbId: 'threw', thumbType: 'threw', importArg: 'threw', pwType: 'threw', lockedList: 'refused:LOCKED' });
});

test('short password is refused, then the vault is created', async () => {
  await page.fill('#setup-pw', 'short1234');
  await page.fill('#setup-pw2', 'short1234');
  await page.click('#setup-go');
  assert.match(await page.textContent('#setup-error'), /at least 10 characters/);
  assert.ok(!fs.existsSync(path.join(userData, 'vault', 'key.json')));
  // the main process enforces the rule too, not just the page
  assert.equal((await page.evaluate(() => window.pv.create('short1234'))).code, 'WEAK_PASSWORD');
  await page.fill('#setup-pw', PASSWORD);
  await page.fill('#setup-pw2', PASSWORD + 'x');
  await page.click('#setup-go');
  assert.match(await page.textContent('#setup-error'), /do not match/);
  await page.fill('#setup-pw2', PASSWORD);
  await page.click('#setup-go');
  await screen('vault');
  const kf = JSON.parse(fs.readFileSync(path.join(userData, 'vault', 'key.json'), 'utf8'));
  assert.equal(kf.kdf.name, 'scrypt');
  assert.deepEqual([kf.kdf.N, kf.kdf.r, kf.kdf.p], [131072, 8, 1]);
  assert.ok(Array.isArray(kf.layers) && kf.layers[0] === 'password');
  console.log(`NOTE: key layers used on this machine: ${kf.layers.join('+')}`);
  assert.ok(!fs.existsSync(path.join(userData, 'vault', 'key.json.tmp')));
  assert.equal((await vaultState()).unlocked, true);
});

test('network is blocked for the page and for the main process', async () => {
  const r = await page.evaluate(async url => {
    const out = {};
    try { await fetch(url); out.fetch = 'ok'; } catch { out.fetch = 'failed'; }
    try { await fetch('http://example.com/'); out.fetch2 = 'ok'; } catch { out.fetch2 = 'failed'; }
    out.img = await new Promise(res => { const i = new Image(); i.onload = () => res('ok'); i.onerror = () => res('failed'); i.src = url + 'x.png'; });
    out.beacon = navigator.sendBeacon ? navigator.sendBeacon(url, 'x') : false;
    try { const ws = new WebSocket(url.replace('http', 'ws')); out.ws = await new Promise(res => { ws.onopen = () => res('ok'); ws.onerror = () => res('failed'); }); } catch { out.ws = 'failed'; }
    return out;
  }, serverUrl);
  assert.equal(r.fetch, 'failed');
  assert.equal(r.fetch2, 'failed');
  assert.equal(r.img, 'failed');
  assert.equal(r.ws, 'failed');
  // Independent of CSP: the session-level block also stops requests made outside the page.
  const m = await main(async ({ net, session }, url) => {
    const out = {};
    try { await net.fetch(url); out.def = 'ok'; } catch { out.def = 'failed'; }
    try { await session.fromPartition('vault').fetch(url); out.vault = 'ok'; } catch { out.vault = 'failed'; }
    return out;
  }, serverUrl);
  assert.deepEqual(m, { def: 'failed', vault: 'failed' });
  await new Promise(r => setTimeout(r, 300));
  assert.equal(serverHits, 0, 'no request may reach the local test server');
});

test('SEC-1: WebRTC cannot send UDP (STUN/ICE) or open TCP to an IP-literal peer', async () => {
  const sock = dgram.createSocket('udp4');
  let udp = 0, tcp = 0;
  sock.on('message', () => { udp++; });
  await new Promise(r => sock.bind(0, '0.0.0.0', r));
  const srv = net.createServer(c => { tcp++; c.on('error', () => {}); c.destroy(); });
  await new Promise(r => srv.listen(0, '0.0.0.0', r));
  const ips = Object.values(os.networkInterfaces()).flat().filter(i => i.family === 'IPv4').map(i => i.address);
  assert.ok(ips.length > 0);
  try {
    const policy = await main(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].webContents.getWebRTCIPHandlingPolicy());
    assert.equal(policy, 'disable_non_proxied_udp');
    const res = await page.evaluate(async ({ ips, port, tport }) => {
      if (typeof RTCPeerConnection === 'undefined') return { state: 'absent', local: 0 };
      const pc = new RTCPeerConnection({ iceServers: [{ urls: `turn:${ips[ips.length - 1]}:${tport}?transport=tcp`, username: 'u', credential: 'p' }] });
      pc.createDataChannel('x');
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      const mid = (/a=mid:(\S+)/.exec(offer.sdp) || [])[1] || '0';
      let n = 1;
      const cands = ips.map(ip => `a=candidate:${n++} 1 udp 2122260223 ${ip} ${port} typ host\r\n` +
        `a=candidate:${n++} 1 tcp 1518280447 ${ip} ${tport} typ host tcptype passive\r\n`).join('');
      const sdp = 'v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\na=group:BUNDLE ' + mid + '\r\n' +
        'm=application 9 UDP/DTLS/SCTP webrtc-datachannel\r\nc=IN IP4 0.0.0.0\r\na=ice-ufrag:abcd\r\na=ice-pwd:abcdefghijklmnopqrstuvwx\r\n' +
        'a=fingerprint:sha-256 ' + Array(32).fill('AB').join(':') + '\r\na=setup:passive\r\na=mid:' + mid + '\r\na=sctp-port:5000\r\n' + cands;
      await pc.setRemoteDescription({ type: 'answer', sdp });
      await new Promise(r => setTimeout(r, 4000));
      const out = { state: pc.iceConnectionState, local: (pc.localDescription.sdp.match(/a=candidate.*/g) || []).length };
      pc.close();
      return out;
    }, { ips, port: sock.address().port, tport: srv.address().port });
    console.log(`NOTE: WebRTC attempt: ice=${res.state}, local candidates=${res.local}, UDP packets received=${udp}, TCP connections=${tcp}`);
    assert.equal(udp, 0, 'no STUN/ICE packet may leave the app');
    assert.equal(tcp, 0, 'no TCP connection may leave the app');
    assert.equal(res.local, 0, 'no local ICE candidates may be gathered');
    assert.notEqual(res.state, 'connected');
  } finally {
    sock.close();
    srv.close();
  }
});

test('import encrypts files and builds thumbnails', async () => {
  const files = [pngPath, heicPath, ...(haveVideo ? [mp4Path] : []), path.join(srcDir, 'missing.png'), __filename];
  await stubDialog(files);
  assert.equal(await page.isChecked('#chk-remove'), false, 'remove-originals must default to OFF');
  await page.click('#btn-import');
  const n = haveVideo ? 3 : 2;
  await waitCount(n);
  const status = await page.textContent('#status');
  assert.match(status, new RegExp(`Added ${n}\\.`));
  assert.match(status, /missing\.png \(file not found\)/); // F4: the real cause, not a generic "could not be read"
  assert.match(status, /e2e\.test\.js \(not a supported photo or video file\)/);
  // originals untouched when the box is not ticked
  assert.ok(fs.existsSync(pngPath) && fs.readFileSync(pngPath).equals(pngBytes));

  const tiles = await page.$$eval('.tile', els => els.map(e => ({
    title: e.title, thumb: e.dataset.thumb, w: e.querySelector('img') ? e.querySelector('img').naturalWidth : 0, text: e.textContent,
  })));
  const by = name => tiles.find(t => t.title === name);
  assert.equal(by(pngName).thumb, 'ok');
  await page.waitForFunction(() => [...document.querySelectorAll('.tile img')].every(i => i.complete && i.naturalWidth > 0));
  assert.equal(by(heicName).thumb, 'none');
  assert.match(by(heicName).text, /Preview not supported/);
  if (haveVideo) {
    assert.equal(by(mp4Name).thumb, 'ok');
    assert.match(by(mp4Name).text, /video/);
  }
  const names = fs.readdirSync(itemsDir);
  assert.equal(names.length, n * 3);
  for (const f of names) assert.match(f, UUID_FILE);
});

test('encrypted files are larger than and unlike the originals; thumbnails are capped', async () => {
  const bins = fs.readdirSync(itemsDir).filter(f => f.endsWith('.bin')).map(f => fs.statSync(path.join(itemsDir, f)).size).sort((a, b) => a - b);
  const expect = [pngBytes.length, 10000 + heicMarker.length, ...(haveVideo ? [mp4Bytes.length] : [])]
    .map(s => 4 + s + Math.max(1, Math.ceil(s / (1 << 20))) * 28).sort((a, b) => a - b);
  assert.deepEqual(bins, expect);
  for (const f of fs.readdirSync(itemsDir)) {
    assert.equal(fs.readFileSync(path.join(itemsDir, f)).subarray(0, 4).toString(), 'PVD1');
    if (f.endsWith('.thm')) assert.ok(fs.statSync(path.join(itemsDir, f)).size <= 400 * 1024 + 64);
  }
  const dims = await page.$$eval('.tile img', els => els.map(i => Math.max(i.naturalWidth, i.naturalHeight)));
  for (const d of dims) assert.ok(d <= 320, `thumbnail ${d}px`);
});

test('open image in the viewer', async () => {
  await page.click(`.tile[title="${pngName}"]`);
  await page.waitForFunction(() => { const i = document.querySelector('img#viewer-media'); return i && i.complete && i.naturalWidth > 0; });
  const d = await page.$eval('#viewer-media', i => [i.naturalWidth, i.naturalHeight, i.draggable]);
  assert.deepEqual(d, [64, 48, false]);
  assert.equal(await page.textContent('#viewer-name'), pngName);
  await page.click('#viewer-close');
  assert.equal(await page.isHidden('#viewer'), true);
});

test('unsupported format shows a clear message instead of failing', async () => {
  await page.click(`.tile[title="${heicName}"]`);
  await page.waitForSelector('#viewer-unsupported');
  assert.match(await page.textContent('#viewer-unsupported'), /Preview not supported/);
  await page.click('#viewer-close');
});

test('media protocol: exact bytes, Range, no-store', async () => {
  const list = await page.evaluate(() => window.pv.list());
  const png = list.items.find(i => i.name === pngName);
  const full = await vaultFetch(`/media/${png.id}`);
  assert.equal(full.status, 200);
  assert.ok(Buffer.from(full.body, 'base64').equals(pngBytes));
  assert.equal(full.headers['content-type'], 'image/png');
  assert.match(full.headers['cache-control'], /no-store/);
  assert.equal(full.headers['accept-ranges'], 'bytes');
  const part = await vaultFetch(`/media/${png.id}`, 'bytes=10-29');
  assert.equal(part.status, 206);
  assert.equal(part.headers['content-range'], `bytes 10-29/${pngBytes.length}`);
  assert.equal(part.headers['content-length'], '20');
  assert.ok(Buffer.from(part.body, 'base64').equals(pngBytes.subarray(10, 30)));
  const tail = await vaultFetch(`/media/${png.id}`, 'bytes=-7');
  assert.equal(tail.status, 206);
  assert.ok(Buffer.from(tail.body, 'base64').equals(pngBytes.subarray(pngBytes.length - 7)));
  const bad = await vaultFetch(`/media/${png.id}`, `bytes=${pngBytes.length}-`);
  assert.equal(bad.status, 416);
  assert.equal(bad.headers['content-range'], `bytes */${pngBytes.length}`);
  assert.equal((await vaultFetch('/media/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa')).status, 404);
  assert.equal((await vaultFetch('/media/..%2F..%2Fkey.json')).status, 400);
  assert.equal((await vaultFetch('/ui/../../package.json')).status, 404);
  assert.equal((await vaultFetch('/ui/main.js')).status, 404);
  const thumb = await vaultFetch(`/thumb/${png.id}`);
  assert.equal(thumb.status, 200);
  assert.deepEqual([...Buffer.from(thumb.body, 'base64').subarray(0, 3)], [0xff, 0xd8, 0xff]);
  assert.match(thumb.headers['cache-control'], /no-store/);

  if (!haveVideo) return;
  const vid = list.items.find(i => i.name === mp4Name);
  assert.ok(mp4Bytes.length > 2 * (1 << 20), 'test clip must span several encrypted chunks');
  const a = (1 << 20) - 100, b = 2 * (1 << 20) + 100; // crosses two chunk boundaries
  const mid = await vaultFetch(`/media/${vid.id}`, `bytes=${a}-${b}`);
  assert.equal(mid.status, 206);
  assert.equal(mid.headers['content-range'], `bytes ${a}-${b}/${mp4Bytes.length}`);
  assert.ok(Buffer.from(mid.body, 'base64').equals(mp4Bytes.subarray(a, b + 1)));
  const open = await vaultFetch(`/media/${vid.id}`, `bytes=${mp4Bytes.length - 50}-`);
  assert.ok(Buffer.from(open.body, 'base64').equals(mp4Bytes.subarray(mp4Bytes.length - 50)));
  const whole = await vaultFetch(`/media/${vid.id}`);
  assert.ok(Buffer.from(whole.body, 'base64').equals(mp4Bytes));
});

test('video plays and seeks through Range requests', { skip: !haveVideo && 'ffmpeg/libx264 not available' }, async () => {
  const before = await main(() => ({ ...globalThis.__pvTest.stats }));
  await page.click(`.tile[title="${mp4Name}"]`);
  await page.waitForFunction(() => { const v = document.querySelector('video#viewer-media'); return v && v.readyState >= 2; }, null, { timeout: 30000 });
  const info = await page.$eval('#viewer-media', v => ({ d: v.duration, w: v.videoWidth, cl: v.getAttribute('controlsList'), pip: v.disablePictureInPicture }));
  assert.ok(Math.abs(info.d - 8) < 0.5, `duration ${info.d}`);
  assert.equal(info.w, 640);
  assert.match(info.cl, /nodownload/);
  assert.equal(info.pip, true);
  await page.$eval('#viewer-media', v => { v.muted = true; return v.play(); });
  await page.waitForFunction(() => document.querySelector('#viewer-media').currentTime > 0.4, null, { timeout: 20000 });
  // seek far ahead: the player has to fetch a different byte range
  await page.$eval('#viewer-media', v => new Promise(res => { v.addEventListener('seeked', res, { once: true }); v.currentTime = 6; }));
  const t1 = await page.$eval('#viewer-media', v => v.currentTime);
  assert.ok(t1 >= 5.9 && t1 < 7.5, `after seek ${t1}`);
  await page.waitForFunction(t => document.querySelector('#viewer-media').currentTime > t + 0.3, t1, { timeout: 20000 });
  // seek back
  await page.$eval('#viewer-media', v => new Promise(res => { v.addEventListener('seeked', res, { once: true }); v.currentTime = 1; }));
  await page.waitForFunction(() => { const t = document.querySelector('#viewer-media').currentTime; return t > 1.2 && t < 5; }, null, { timeout: 20000 });
  assert.equal(await page.$eval('#viewer-media', v => v.error), null);
  const after = await main(() => ({ ...globalThis.__pvTest.stats }));
  assert.ok(after.range206 - before.range206 >= 2, `Range requests served while playing/seeking: ${after.range206 - before.range206}`);
  console.log(`NOTE: video viewing used ${after.range206 - before.range206} Range (206) responses`);
  await page.click('#viewer-close');
  assert.equal(await page.$('video'), null);
});

test('no plaintext on disk while unlocked', async () => {
  const s = scanForPlaintext();
  assert.ok(s.count > 5, `scanned ${s.count} files`);
  assert.deepEqual(s.hits, []);
  console.log(`NOTE: scanned ${s.count} files under the data dir, no plaintext markers or original names`);
});

test('export paths are closed', async () => {
  const r = await page.evaluate(async () => {
    const out = {};
    const w = window.open('https://example.com/'); out.open = w === null ? 'blocked' : 'opened';
    const tile = document.querySelector('.tile');
    const ev = new DragEvent('dragstart', { bubbles: true, cancelable: true }); tile.dispatchEvent(ev); out.drag = ev.defaultPrevented;
    const cm = new MouseEvent('contextmenu', { bubbles: true, cancelable: true }); tile.dispatchEvent(cm); out.menu = cm.defaultPrevented;
    const cp = new ClipboardEvent('copy', { bubbles: true, cancelable: true }); tile.dispatchEvent(cp); out.copy = cp.defaultPrevented;
    try { await navigator.clipboard.writeText('x'); out.clip = 'ok'; } catch { out.clip = 'denied'; }
    try { out.perm = (await navigator.permissions.query({ name: 'geolocation' })).state; } catch { out.perm = 'denied'; }
    try { await navigator.mediaDevices.getDisplayMedia({ video: true }); out.capture = 'ok'; } catch { out.capture = 'denied'; }
    try { eval('1'); out.eval = 'ran'; } catch { out.eval = 'blocked'; }
    const s = document.createElement('script'); s.textContent = 'window.__inline = 1'; document.head.append(s); out.inline = window.__inline === 1 ? 'ran' : 'blocked';
    return out;
  });
  assert.deepEqual(r, { open: 'blocked', drag: true, menu: true, copy: true, clip: 'denied', perm: 'denied', capture: 'denied', eval: 'blocked', inline: 'blocked' });
  const m = await main(async ({ BrowserWindow }) => {
    const w = BrowserWindow.getAllWindows()[0];
    w.webContents.openDevTools();
    await new Promise(r => setTimeout(r, 300));
    return { windows: BrowserWindow.getAllWindows().length, devtools: w.webContents.isDevToolsOpened(), protectedCall: typeof w.setContentProtection };
  });
  assert.equal(m.windows, 1);
  assert.equal(m.devtools, false);
  await screen('vault');
  assert.equal(serverHits, 0);
});

test('Lock button zeroes the key, clears the page and blocks media', async () => {
  const list = await page.evaluate(() => window.pv.list());
  const id = list.items[0].id;
  await main(() => { globalThis.__k = globalThis.__pvTest.keyRef(); });
  assert.equal(await main(() => globalThis.__k.length === 32 && globalThis.__k.some(b => b !== 0)), true);
  await page.click('#btn-lock');
  await screen('unlock');
  assert.deepEqual(await vaultState(), { unlocked: false, keyIsNull: true, readers: 0, dialogOpen: false });
  assert.equal(await main(() => globalThis.__k.every(b => b === 0)), true, 'key bytes must be zeroed');
  assert.equal(await page.$$eval('.tile, img, video', e => e.length), 0);
  assert.equal((await vaultFetch(`/media/${id}`)).status, 403);
  assert.equal((await vaultFetch(`/thumb/${id}`)).status, 403);
  assert.equal((await page.evaluate(() => window.pv.list())).code, 'LOCKED');
  assert.equal((await page.evaluate(() => window.pv.importMedia(false))).code, 'LOCKED');
});

test('wrong password is rejected with a growing delay; right password unlocks', async () => {
  await unlock('this is the wrong password');
  await page.waitForFunction(() => /Wrong password/.test(document.querySelector('#unlock-error').textContent));
  assert.equal((await vaultState()).unlocked, false);
  // immediately trying again — even with the right password — is refused until the delay has passed
  const early = await page.evaluate(p => window.pv.unlock(p), PASSWORD);
  assert.equal(early.ok, false);
  assert.equal(early.code, 'WAIT');
  await new Promise(r => setTimeout(r, early.waitMs + 100));
  const second = await page.evaluate(() => window.pv.unlock('still not the password'));
  assert.equal(second.code, 'WRONG_PASSWORD');
  assert.ok(second.waitMs >= 2000, `second delay ${second.waitMs} ms`);
  await new Promise(r => setTimeout(r, second.waitMs + 100));
  await unlock();
  await waitCount(haveVideo ? 3 : 2);
  assert.equal((await vaultState()).unlocked, true);
  assert.ok(!fs.existsSync(path.join(userData, 'vault', 'attempts.json')));
});

test('SEC-5: a lock event that arrives while the password is being checked is not lost', async () => {
  await page.click('#btn-lock');
  await screen('unlock');
  const locks = await main(() => globalThis.__pvTest.stats.locks);
  const pending = page.evaluate(p => window.pv.unlock(p), PASSWORD).catch(() => 'page reloaded');
  const wasBusy = await main(async ({ powerMonitor }) => {
    for (let i = 0; i < 200 && !globalThis.__pvTest.busyKdf(); i++) await new Promise(r => setTimeout(r, 5));
    const busy = globalThis.__pvTest.busyKdf();
    powerMonitor.emit('lock-screen'); // Win+L right after pressing Enter
    return busy;
  });
  assert.equal(wasBusy, true, 'the lock event must land during the key derivation');
  const r = await pending;
  assert.ok(r === 'page reloaded' || (r.ok === false && r.code === 'LOCKED'), JSON.stringify(r));
  await sleep(1500); // longer than the key derivation
  assert.deepEqual(await vaultState(), { unlocked: false, keyIsNull: true, readers: 0, dialogOpen: false });
  assert.equal(await main(() => globalThis.__pvTest.stats.locks), locks + 1);
  await unlock();
  await waitCount(haveVideo ? 3 : 2);
});

test('auto-lock: minimize, idle timeout, OS lock screen, suspend — but not while the import dialog is open', async () => {
  // the native picker is open: minimize/hide must not lock
  await main(({ dialog, BrowserWindow }) => {
    dialog.showOpenDialog = () => new Promise(res => { globalThis.__closeDialog = () => res({ canceled: true, filePaths: [] }); });
  });
  await page.click('#btn-import');
  await page.waitForFunction(() => document.querySelector('#status').textContent === 'Choose files…');
  await main(async ({ BrowserWindow }) => { while (!globalThis.__closeDialog) await new Promise(r => setTimeout(r, 20)); BrowserWindow.getAllWindows()[0].emit('minimize'); });
  assert.deepEqual(await vaultState(), { unlocked: true, keyIsNull: false, readers: 0, dialogOpen: true });
  await main(() => globalThis.__closeDialog());
  await page.waitForFunction(() => /Added 0/.test(document.querySelector('#status').textContent));

  await main(({ BrowserWindow }) => { BrowserWindow.getAllWindows()[0].emit('minimize'); });
  await screen('unlock');
  assert.equal((await vaultState()).keyIsNull, true);

  await unlock(); await screen('vault');
  await main(() => globalThis.__pvTest.setIdleMs(400));
  await screen('unlock');
  assert.equal((await vaultState()).keyIsNull, true);
  await main(() => globalThis.__pvTest.setIdleMs(180000));

  await unlock(); await screen('vault');
  await main(({ powerMonitor }) => { powerMonitor.emit('lock-screen'); });
  await screen('unlock');
  assert.equal((await vaultState()).keyIsNull, true);

  await unlock(); await screen('vault');
  await main(({ powerMonitor }) => { powerMonitor.emit('suspend'); });
  await screen('unlock');
  assert.equal((await vaultState()).keyIsNull, true);

  await unlock(); await screen('vault');
  await main(({ BrowserWindow }) => { BrowserWindow.getAllWindows()[0].emit('hide'); });
  await screen('unlock');
  await unlock();
  await waitCount(haveVideo ? 3 : 2);
});

test('SEC-4: the idle lock also fires behind an open import dialog, and that dialog can no longer import', async () => {
  const n = haveVideo ? 3 : 2;
  const before = fs.readdirSync(itemsDir).length;
  await main(({ dialog }, p) => {
    globalThis.__closeDialog = null;
    dialog.showOpenDialog = () => new Promise(res => { globalThis.__closeDialog = () => res({ canceled: false, filePaths: [p] }); });
  }, pngPath);
  await page.click('#btn-import');
  await page.waitForFunction(() => document.querySelector('#status').textContent === 'Choose files…');
  await main(async () => { while (!globalThis.__closeDialog) await new Promise(r => setTimeout(r, 20)); globalThis.__pvTest.setIdleMs(400); });
  await screen('unlock'); // locked although the picker is still open
  assert.deepEqual(await vaultState(), { unlocked: false, keyIsNull: true, readers: 0, dialogOpen: true });
  await main(() => globalThis.__pvTest.setIdleMs(180000));
  // unlocked again with the stale picker still up: minimize must lock again (the exemption ended with the lock)
  await unlock(); await waitCount(n);
  await main(({ BrowserWindow }) => { BrowserWindow.getAllWindows()[0].emit('minimize'); });
  await screen('unlock');
  assert.equal((await vaultState()).keyIsNull, true);
  await unlock(); await waitCount(n);
  // someone now picks a file in the stale dialog: nothing may be imported
  await main(() => globalThis.__closeDialog());
  await main(async () => { while (globalThis.__pvTest.state().dialogOpen) await new Promise(r => setTimeout(r, 20)); });
  await sleep(700);
  assert.equal(fs.readdirSync(itemsDir).length, before, 'stale dialog result must be discarded');
  assert.deepEqual(await vaultState(), { unlocked: true, keyIsNull: false, readers: 0, dialogOpen: false });
});

test('remove originals: only after a verified import, and the file is really gone', async () => {
  await stubDialog([png2Path]);
  await page.check('#chk-remove');
  assert.match(await page.textContent('#remove-note'), /OneDrive/);
  await page.click('#btn-import');
  assert.match(await page.textContent('#modal-text'), /not moved to the Recycle Bin/);
  await page.click('#modal-ok');
  const n = (haveVideo ? 3 : 2) + 1;
  await waitCount(n);
  assert.match(await page.textContent('#status'), /Originals removed: 1\./);
  assert.ok(!fs.existsSync(png2Path), 'original must be deleted');
  assert.ok(fs.existsSync(pngPath), 'other originals untouched');
  await page.uncheck('#chk-remove');
});

test('delete one item with confirmation', async () => {
  const before = fs.readdirSync(itemsDir).length;
  const total = (haveVideo ? 3 : 2) + 1;
  await page.click(`.tile[title="${png2Name}"]`);
  await page.waitForSelector('#viewer-media');
  await page.click('#viewer-delete');
  assert.match(await page.textContent('#modal-text'), /permanently/);
  await page.click('#modal-cancel');                    // cancel keeps it
  assert.equal(fs.readdirSync(itemsDir).length, before);
  await page.click('#viewer-delete');
  await page.click('#modal-ok');
  await waitCount(total - 1);
  assert.equal(fs.readdirSync(itemsDir).length, before - 3);
  assert.equal(await page.$(`.tile[title="${png2Name}"]`), null);
});

test('still no plaintext on disk; only random ids as file names', async () => {
  for (const f of fs.readdirSync(itemsDir)) assert.match(f, UUID_FILE);
  assert.deepEqual(fs.readdirSync(path.join(userData, 'vault')).sort(), ['items', 'key.json']);
  assert.deepEqual(scanForPlaintext().hits, []);
});

test('a copied vault file under another id is rejected (no swapping items)', async () => {
  const list = await page.evaluate(() => window.pv.list());
  const a = list.items.find(i => i.name === pngName), b = list.items.find(i => i.name === heicName);
  const keepA = fs.readFileSync(path.join(itemsDir, `${a.id}.bin`));
  fs.copyFileSync(path.join(itemsDir, `${b.id}.bin`), path.join(itemsDir, `${a.id}.bin`));
  // authentication fails on the first chunk: the response errors out and carries no data
  let got = null;
  try { got = await vaultFetch(`/media/${a.id}`); } catch { got = null; }
  assert.ok(got === null || (got.status !== 200 && got.status !== 206), 'swapped file must not be served');
  fs.writeFileSync(path.join(itemsDir, `${a.id}.bin`), keepA);
  assert.ok(Buffer.from((await vaultFetch(`/media/${a.id}`)).body, 'base64').equals(pngBytes));
});

test('SEC-8: wipe is confirmed by the main process; the page alone cannot wipe', async () => {
  const key = path.join(userData, 'vault', 'key.json');
  const before = fs.readdirSync(itemsDir).length;
  await stubWipeConfirm(0); // the person at the PC presses Cancel in the native dialog
  const direct = await page.evaluate(() => window.pv.wipe());
  assert.deepEqual([direct.ok, direct.code], [false, 'CANCELLED']);
  assert.equal(await main(() => globalThis.__wipeAsked), 1, 'the native confirmation must have been shown');
  assert.equal((await page.evaluate(() => window.pv.wipe('WIPE').catch(() => 'threw'))).ok, false);
  assert.ok(fs.existsSync(key));
  assert.equal(fs.readdirSync(itemsDir).length, before);
  // through the UI, with Cancel in the native dialog: still nothing happens and the vault stays open
  await page.click('#btn-wipe');
  await page.fill('#modal-input', 'WIPE');
  await page.click('#modal-ok');
  await page.waitForFunction(() => document.querySelector('#modal').hidden);
  await sleep(300);
  assert.ok(fs.existsSync(key));
  assert.equal(fs.readdirSync(itemsDir).length, before);
  assert.equal((await vaultState()).unlocked, true);
  assert.equal(await page.$$eval('.tile', e => e.length), before / 3);
});

test('wipe needs the confirmation word and the native confirmation, then destroys key and data', async () => {
  await stubWipeConfirm(1);
  await page.click('#btn-wipe');
  assert.equal(await page.isDisabled('#modal-ok'), true);
  await page.fill('#modal-input', 'wipe');
  assert.equal(await page.isDisabled('#modal-ok'), true);
  await page.fill('#modal-input', 'WIPE');
  await page.click('#modal-ok');
  await screen('setup');
  assert.equal(await main(() => globalThis.__wipeAsked), 1);
  assert.ok(!fs.existsSync(path.join(userData, 'vault', 'key.json')));
  assert.deepEqual(fs.readdirSync(itemsDir), []);
  assert.deepEqual(await vaultState(), { unlocked: false, keyIsNull: true, readers: 0, dialogOpen: false });
  assert.equal(await page.$$eval('.tile', e => e.length), 0);
});

test('navigation away from the app is blocked', async () => {
  // Done last: a cancelled navigation leaves Playwright's page handle waiting, so only the main process is queried.
  const url = await main(async ({ BrowserWindow }) => {
    const wc = BrowserWindow.getAllWindows()[0].webContents;
    wc.executeJavaScript("location.href = 'https://example.com/'; 0").catch(() => {});
    await new Promise(r => setTimeout(r, 700));
    return { url: wc.getURL(), windows: BrowserWindow.getAllWindows().length };
  });
  assert.deepEqual(url, { url: 'vault://app/ui/index.html', windows: 1 });
});

test('after quitting: nothing readable left in the data dir', async () => {
  await app.close();
  app = null;
  assert.deepEqual(scanForPlaintext().hits, []);
  assert.equal(serverHits, 0);
});

test('SEC-2: a packaged-style copy whose exe is named "electron" still refuses debug switches and the data-dir override',
  { skip: process.platform !== 'linux' && 'builds a Linux-style tree' }, () => {
    // Same layout as a shipped build (app under resources/, no path argument => process.defaultApp unset), but
    // the binary keeps the name "electron", which makes app.isPackaged false. Hardening must not depend on that.
    const exe = require(path.join(APP_DIR, 'node_modules', 'electron'));
    const dist = path.dirname(exe);
    const tree = path.join(work, 'renamed');
    fs.mkdirSync(path.join(tree, 'resources'), { recursive: true });
    for (const name of fs.readdirSync(dist)) {
      if (name === 'resources') continue; // leaves out default_app.asar
      if (name === path.basename(exe)) { fs.copyFileSync(exe, path.join(tree, name)); fs.chmodSync(path.join(tree, name), 0o755); }
      else fs.symlinkSync(path.join(dist, name), path.join(tree, name));
    }
    fs.symlinkSync(APP_DIR, path.join(tree, 'resources', 'app'));
    const override = path.join(work, 'renamed-userdata');
    const run = extra => spawnSync(path.join(tree, path.basename(exe)), ['--no-sandbox', ...extra], {
      encoding: 'utf8', timeout: 60000,
      env: { ...process.env, PRIVATE_VAULT_USER_DATA: override, XDG_CONFIG_HOME: path.join(work, 'renamed-config') },
    });
    const a = run(['--remote-debugging-port=0']);
    assert.equal(a.status, 1, `exit ${a.status} ${a.signal || ''} ${a.stderr}`);
    assert.match(a.stderr, /Private Vault: refusing to start with --remote-debugging-port/);
    const b = run([]); // --no-sandbox alone is refused as well (only development mode may drop the sandbox)
    assert.equal(b.status, 1, `exit ${b.status} ${b.signal || ''} ${b.stderr}`);
    assert.match(b.stderr, /Private Vault: refusing to start with --no-sandbox/);
    // a fake-capture switch would grant camera/microphone without Electron's permission handler being asked
    const c = run(['--use-fake-ui-for-media-stream']);
    assert.equal(c.status, 1, `exit ${c.status} ${c.signal || ''} ${c.stderr}`);
    assert.match(c.stderr, /Private Vault: refusing to start with .*--use-fake-ui-for-media-stream/);
    assert.ok(!fs.existsSync(override), 'PRIVATE_VAULT_USER_DATA must be ignored outside development mode');
  });
