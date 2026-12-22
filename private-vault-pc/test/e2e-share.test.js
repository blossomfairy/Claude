'use strict';
// End-to-end: two vaults (two app instances, two temp data dirs) exchange vault codes (QR scan, .pvid file and
// paste), compare safety codes, send and receive an item; the in-app camera takes a photo and records videos.
// Uses Chromium's fake camera (--use-fake-device-for-media-stream, test mode only). It deliberately does NOT use
// --use-fake-ui-for-media-stream: that switch skips Electron's permission handler, so the app's camera gate
// would not be tested (the packaged app refuses to start with either switch).
// Linux (headless):  xvfb-run -a npm run test:e2e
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
const { zeroDurations } = require('../src/mp4');
const { execSync } = require('node:child_process');

function loadPlaywright() {
  try { return require('playwright'); } catch { /* fall through to the global install */ }
  return require(path.join(execSync('npm root -g', { encoding: 'utf8' }).trim(), 'playwright'));
}
const { _electron } = loadPlaywright();

const APP_DIR = path.join(__dirname, '..');
const REF = require(path.join(APP_DIR, '..', 'private-vault-spec', 'reference', 'pvshare.js'));
const qrcode = require(path.join(APP_DIR, 'vendor', 'qrcode-generator', 'qrcode.js'));
const PASSWORD = 'correct horse battery staple';
const rand = () => crypto.randomBytes(6).toString('hex');
const sleep = ms => new Promise(r => setTimeout(r, ms));

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-e2e-share-'));
const outDir = path.join(work, 'outside');
fs.mkdirSync(outDir);
const nameA = `Anna-${rand()}`, nameB = `Ben-${rand()}`;

// ---------- fixtures ----------
function pngChunk(type, data) {
  const body = Buffer.concat([Buffer.from(type, 'latin1'), data]);
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(zlib.crc32(body) >>> 0);
  return Buffer.concat([len, body, crc]);
}
function makePng(w, h, marker) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  const raw = Buffer.alloc(h * (1 + w * 3));
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const o = y * (1 + w * 3) + 1 + x * 3; raw[o] = x * 3; raw[o + 1] = y * 3; raw[o + 2] = 90; }
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), pngChunk('IHDR', ihdr),
    pngChunk('tEXt', Buffer.from('Comment\0' + marker, 'latin1')), pngChunk('IDAT', zlib.deflateSync(raw)), pngChunk('IEND', Buffer.alloc(0))]);
}
const pngMarker = `PVMARK-SHARE-${crypto.randomBytes(16).toString('hex')}`;
const pngName = `shared-${rand()}.png`;
const pngPath = path.join(work, pngName);
const pngBytes = makePng(80, 60, pngMarker);
fs.writeFileSync(pngPath, pngBytes);

/** A Y4M still image of a QR code, used as the fake camera of vault A (so A really scans B's QR code). */
function qrY4m(text, file) {
  const q = qrcode(0, 'M'); q.addData(text, 'Byte'); q.make();
  const W = 640, H = 480, n = q.getModuleCount(), cell = Math.floor(440 / (n + 8)), size = (n + 8) * cell;
  const ox = (W - size) >> 1, oy = (H - size) >> 1;
  const Y = Buffer.alloc(W * H, 235);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) {
    for (let y = 0; y < cell; y++) Y.fill(16, (oy + (r + 4) * cell + y) * W + ox + (c + 4) * cell, (oy + (r + 4) * cell + y) * W + ox + (c + 5) * cell);
  }
  const UV = Buffer.alloc((W / 2) * (H / 2), 128);
  const frame = Buffer.concat([Buffer.from('FRAME\n'), Y, UV, UV]);
  fs.writeFileSync(file, Buffer.concat([Buffer.from(`YUV4MPEG2 W${W} H${H} F30:1 Ip A1:1 C420jpeg\n`), frame, frame]));
}

function walk(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p)); else if (e.isFile()) out.push(p);
  }
  return out;
}
const markers = [['png marker', Buffer.from(pngMarker)], ['png pixels', pngBytes.subarray(pngBytes.length - 60, pngBytes.length - 20)]];
for (const n of [pngName, nameA, nameB]) markers.push([`text ${n}`, Buffer.from(n)], [`text ${n} utf16`, Buffer.from(n, 'utf16le')]);
function scan(dir) {
  const hits = [];
  const files = walk(dir);
  for (const f of files) {
    const data = fs.readFileSync(f);
    for (const [label, needle] of markers) if (data.includes(needle)) hits.push(`${label} in ${path.relative(dir, f)}`);
  }
  return { count: files.length, hits };
}

// ---------- apps ----------
const V = {}; // A and B: { app, page, userData }
async function launch(key, extraArgs = []) {
  const userData = path.join(work, `userdata-${key}`);
  fs.mkdirSync(userData, { recursive: true });
  const args = [APP_DIR, '--use-fake-device-for-media-stream', ...extraArgs];
  if (process.platform === 'linux' && process.getuid && process.getuid() === 0) args.push('--no-sandbox');
  const app = await _electron.launch({
    executablePath: require(path.join(APP_DIR, 'node_modules', 'electron')), args, timeout: 60000,
    env: { ...process.env, PRIVATE_VAULT_USER_DATA: userData },
  });
  const page = await app.firstWindow();
  page.on('pageerror', e => console.log(`PAGE ERROR (${key})`, e.message));
  V[key] = { app, page, userData, items: path.join(userData, 'vault', 'items') };
  return V[key];
}
const main = (v, fn, arg) => v.app.evaluate(fn, arg);
const screen = (v, name) => v.page.waitForSelector(`body[data-screen="${name}"]`, { timeout: 30000 });
const waitCount = (v, n) => v.page.waitForSelector(`body[data-count="${n}"][data-thumbs="done"]`, { timeout: 60000 });
const state = v => main(v, () => globalThis.__pvTest.state());
async function createVault(v) {
  await screen(v, 'setup');
  await v.page.fill('#setup-pw', PASSWORD);
  await v.page.fill('#setup-pw2', PASSWORD);
  await v.page.click('#setup-go');
  await screen(v, 'vault');
}
async function unlock(v) {
  await screen(v, 'unlock');
  await v.page.fill('#unlock-pw', PASSWORD);
  await v.page.click('#unlock-go');
  await screen(v, 'vault');
}
async function openSharing(v) {
  await v.page.click('#btn-share');
  await v.page.waitForSelector('body[data-identity="ready"]');
  await v.page.waitForFunction(() => document.querySelector('#my-code').value.startsWith('PVID1:'));
}
const myCode = v => v.page.$eval('#my-code', e => e.value);
const stubSave = (v, p) => main(v, ({ dialog }, p) => { dialog.showSaveDialog = async () => ({ canceled: false, filePath: p }); }, p);
const stubOpen = (v, p) => main(v, ({ dialog }, p) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [p] }); }, p);
async function vaultFetch(v, urlPath) {
  return main(v, async ({ session }, urlPath) => {
    const r = await session.fromPartition('vault').fetch('vault://app' + urlPath);
    return { status: r.status, type: r.headers.get('content-type'), body: Buffer.from(await r.arrayBuffer()).toString('base64') };
  }, urlPath);
}
/** Answers the native yes/no dialogs of the main process (1 = yes) and records what they said. */
const stubAsk = (v, response) => main(v, ({ dialog }, r) => {
  globalThis.__asked = [];
  dialog.showMessageBox = async (_w, o) => { globalThis.__asked.push({ message: o.message, detail: o.detail }); return { response: r }; };
}, response);
const asked = v => main(v, () => globalThis.__asked);
/** Sharing needs the vault password once per unlock: type it if the page asks. */
async function passwordIfAsked(v, doneSelector) {
  const pw = v.page.waitForSelector('#pwmodal:not([hidden])', { timeout: 30000 }).then(() => 'pw', () => null);
  const done = v.page.waitForSelector(doneSelector, { timeout: 30000 }).then(() => 'done', () => null);
  if ((await Promise.race([pw, done])) === 'pw') {
    await v.page.fill('#pw-input', PASSWORD);
    await v.page.click('#pw-ok');
    await v.page.waitForSelector(doneSelector, { timeout: 30000 });
  }
}
const shareMsg = v => v.page.textContent('#share-msg');
const noLeftovers = dir => fs.readdirSync(dir).filter(f => f.endsWith('.tmp') || f.endsWith('.part'));
function orphanBins(dir) {
  const names = new Set(fs.readdirSync(dir));
  return [...names].filter(f => f.endsWith('.bin') && !names.has(f.replace(/\.bin$/, '.meta')));
}
async function receive(v, file) {
  await stubOpen(v, file);
  await v.page.$eval('#share-msg', e => { e.textContent = ''; });
  await v.page.click('#share-receive');
  await v.page.waitForFunction(() => /^(Received|Not received)/.test(document.querySelector('#share-msg').textContent), null, { timeout: 60000 });
  await sleep(300); // a late progress event must not replace the result
  return shareMsg(v);
}

/** A third vault (Carol) whose keys the test holds: the spec's vector key "alice". It seals packages for B. */
const VEC = JSON.parse(fs.readFileSync(path.join(APP_DIR, '..', 'private-vault-spec', 'vectors', 'vectors.json'), 'utf8'));
const carol = { agreePub: Buffer.from(VEC.keys.alice.agree.pubHex, 'hex'),
  sign: { priv: Buffer.from(VEC.keys.alice.sign.privHex, 'hex'), pub: Buffer.from(VEC.keys.alice.sign.pubHex, 'hex') } };
const sealFromCarol = (meta, media, file) => fs.writeFileSync(file,
  REF.seal({ senderSign: carol.sign, recipientAgreePub: REF.decodeIdentity(idB).agreePub, meta, media }));
/** How a media element is shown: data-rot, the turn of its computed transform, its on-screen box and its container's. */
const shown = (v, sel, container) => v.page.$eval(sel, (el, container) => {
  const m = new DOMMatrix(getComputedStyle(el).transform);
  const r = el.getBoundingClientRect(), c = el.closest(container).getBoundingClientRect();
  return { rot: el.dataset.rot || null, deg: Math.round(Math.atan2(m.b, m.a) * 180 / Math.PI + 360) % 360,
    w: r.width, h: r.height, inside: r.left >= c.left - 1 && r.top >= c.top - 1 && r.right <= c.right + 1 && r.bottom <= c.bottom + 1,
    cw: c.width, ch: c.height };
}, container);

let server, serverHits = 0, serverUrl;
test.before(async () => {
  server = http.createServer((_q, s) => { serverHits++; s.end('reached'); });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  serverUrl = `http://127.0.0.1:${server.address().port}/`;
});
test.after(async () => {
  for (const v of Object.values(V)) if (v.app) await v.app.close().catch(() => {});
  if (server) server.close();
  fs.rmSync(work, { recursive: true, force: true });
});

// ---------- tests ----------
let idA, idB, pkgPath;

test('two vaults: B is created and names itself; A starts with a fake camera that shows B\'s QR code', async () => {
  const B = await launch('B');
  await createVault(B);
  await openSharing(B);
  await B.page.fill('#my-name', nameB);
  await B.page.click('#my-name-save');
  await B.page.waitForFunction(n => document.querySelector('#my-name').value === n, nameB);
  idB = await myCode(B);
  assert.equal(REF.decodeIdentity(idB).name, nameB);
  // the QR on screen is drawn on a canvas, not an <img> (no data: URLs under the CSP)
  assert.ok((await B.page.$eval('#my-qr', c => c.width)) > 100);
  const y4m = path.join(work, 'qr-of-B.y4m');
  qrY4m(idB, y4m);
  const A = await launch('A', [`--use-file-for-fake-video-capture=${y4m}`]);
  await createVault(A);
  await openSharing(A);
  await A.page.fill('#my-name', nameA);
  await A.page.click('#my-name-save');
  await A.page.waitForFunction(n => document.querySelector('#my-name').value === n, nameA);
  idA = await myCode(A);
  assert.equal(REF.decodeIdentity(idA).name, nameA);
  assert.notEqual(idA, idB);
});

test('my vault code: QR drawn by the vendored encoder decodes with the vendored decoder; .pvid save; no clipboard', async () => {
  const { page } = V.A;
  const decoded = await page.evaluate(() => {
    const c = document.querySelector('#my-qr');
    const d = c.getContext('2d').getImageData(0, 0, c.width, c.height);
    const r = window.jsQR(d.data, d.width, d.height);
    return r && r.data;
  });
  assert.equal(decoded, idA);
  // F4: the save dialog is the only way out; nothing is offered for the clipboard
  assert.equal(await page.$('#my-copy'), null);
  assert.equal(await page.evaluate(() => typeof window.pv.copyIdentity), 'undefined');
  const pvid = path.join(outDir, 'anna');
  await stubSave(V.A, pvid);
  await page.click('#my-save');
  await page.waitForFunction(() => /Vault code saved/.test(document.querySelector('#share-msg').textContent));
  assert.equal(fs.readFileSync(pvid + '.pvid', 'utf8').trim(), idA, 'saved with the .pvid extension added');
});

let codeOnA, codeOnB;
test('A adds B by scanning B\'s QR code with the webcam; B checks A\'s .pvid file; safety codes match', async () => {
  const A = V.A, B = V.B;
  await A.page.click('#add-scan');
  await A.page.waitForSelector('#add-confirm:not([hidden])', { timeout: 30000 });
  assert.equal(await A.page.isHidden('#camera'), true, 'camera closes after a successful scan');
  assert.equal(await A.page.inputValue('#add-text'), idB);
  assert.equal(await A.page.textContent('#add-name'), nameB);
  codeOnA = await A.page.textContent('#add-code');
  assert.deepEqual(await main(A, () => globalThis.__pvTest.camera()), { open: false, audio: false, recording: false, vaultRecordings: 0 });

  await stubOpen(B, path.join(outDir, 'anna.pvid'));
  await B.page.click('#add-file');
  await B.page.waitForSelector('#add-confirm:not([hidden])');
  codeOnB = await B.page.textContent('#add-code');
  assert.equal(await B.page.textContent('#add-name'), nameA);
  assert.match(codeOnA, /^(\d{5} ){5}\d{5}$/);
  assert.equal(codeOnA, codeOnB, 'both screens show the same safety code');
  const ida = REF.decodeIdentity(idA), idb = REF.decodeIdentity(idB);
  assert.equal(codeOnA, REF.safetyCode(Buffer.concat([ida.agreePub, ida.signPub]), Buffer.concat([idb.agreePub, idb.signPub])));
  // B does not confirm yet
  await B.page.click('#add-no');
  assert.equal(await B.page.isHidden('#add-confirm'), true);
  // A confirms: password (first sharing action of this unlock), then a native dialog that shows the safety code
  await stubAsk(A, 1);
  await A.page.click('#add-yes');
  await passwordIfAsked(A, 'body[data-contacts="1"]');
  const q = await asked(A);
  assert.equal(q.length, 1);
  assert.match(q[0].message, new RegExp(`Add "${nameB}"`));
  assert.ok(q[0].detail.includes(codeOnA), 'the native dialog shows the safety code computed in the main process');
  assert.match(await A.page.textContent('#contacts'), new RegExp(nameB));
  assert.match(await A.page.textContent('#contacts'), new RegExp(codeOnA));
  // a code cannot be added twice, and your own code is refused
  await A.page.fill('#add-text', idB);
  await A.page.click('#add-check');
  await A.page.waitForFunction(() => /already one of your contacts/.test(document.querySelector('#add-error').textContent));
  await A.page.fill('#add-text', idA);
  await A.page.click('#add-check');
  await A.page.waitForFunction(() => /your own vault code/.test(document.querySelector('#add-error').textContent));
  await A.page.fill('#add-text', idB.slice(0, -2));
  await A.page.click('#add-check');
  await A.page.waitForFunction(() => /not a valid vault code/.test(document.querySelector('#add-error').textContent));
  await A.page.click('#share-close');
  await B.page.click('#share-close');
});

test('A sends an item to B: ciphertext only, through the save dialog', async () => {
  const A = V.A;
  await main(A, ({ dialog }, p) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [p] }); }, pngPath);
  await A.page.click('#btn-import');
  await waitCount(A, 1);
  await A.page.click(`.tile[title="${pngName}"]`);
  await A.page.waitForSelector('#viewer-media');
  pkgPath = path.join(outDir, 'for-ben');
  // the native confirmation can say no: nothing is written and the save dialog is never shown
  await main(A, ({ dialog }) => { globalThis.__saveShown = 0; dialog.showSaveDialog = async () => { globalThis.__saveShown++; return { canceled: true }; }; });
  await stubAsk(A, 0);
  await A.page.click('#viewer-send');
  await A.page.click('#picker-list button');
  await passwordIfAsked(A, 'body[data-sent]');
  assert.equal(await A.page.getAttribute('body', 'data-sent'), 'CANCELLED');
  assert.equal(await main(A, () => globalThis.__saveShown), 0);
  await A.page.evaluate(() => { delete document.body.dataset.sent; });
  await stubSave(A, pkgPath);
  await stubAsk(A, 1);
  await A.page.click('#viewer-send');
  await A.page.waitForSelector('#picker:not([hidden])');
  assert.match(await A.page.textContent('#picker-list'), new RegExp(nameB));
  assert.match(await A.page.textContent('#picker-list'), new RegExp(`safety code ${codeOnA.split(' ')[0]}`));
  await A.page.click('#picker-list button');
  await passwordIfAsked(A, 'body[data-sent]');
  const q = await asked(A);
  assert.match(q[0].message, new RegExp(`Send "${pngName.replace('.', '\\.')}" to ${nameB}`));
  assert.ok(q[0].detail.includes(codeOnA));
  assert.equal(await A.page.getAttribute('body', 'data-sent'), 'ok', await A.page.textContent('#status'));
  pkgPath += '.pvshare';
  assert.match(await A.page.textContent('#status'), /Only that vault can open it/);
  const pkg = fs.readFileSync(pkgPath);
  assert.equal(pkg.subarray(0, 4).toString(), 'PVS1');
  for (const [label, needle] of markers) assert.ok(!pkg.includes(needle), `package contains ${label}`);
  assert.deepEqual(fs.readdirSync(outDir).filter(f => f.endsWith('.part')), []);
  await A.page.click('#viewer-close');
});

test('B refuses the package while A is not a confirmed contact, and nothing is left behind', async () => {
  const B = V.B;
  await openSharing(B);
  const before = fs.readdirSync(B.items);
  const msg = await receive(B, pkgPath);
  assert.match(msg, /^Not received: The sender is not one of your confirmed contacts/);
  assert.deepEqual(fs.readdirSync(B.items), before);
  assert.deepEqual(noLeftovers(B.items), []);
  // a package from a stranger who knows B's public code is refused the same way
  const stranger = { priv: crypto.randomBytes(32) };
  const e = crypto.createECDH('prime256v1'); e.setPrivateKey(stranger.priv); stranger.pub = e.getPublicKey();
  const strangerPkg = path.join(outDir, 'stranger.pvshare');
  fs.writeFileSync(strangerPkg, REF.seal({ senderSign: stranger, recipientAgreePub: REF.decodeIdentity(idB).agreePub,
    meta: { mime: 'image/png', name: 'x.png', added: 1 }, media: pngBytes }));
  assert.match(await receive(B, strangerPkg), /^Not received: The sender is not one of your confirmed contacts/);
  assert.deepEqual(fs.readdirSync(B.items), before);
});

test('after B confirms A (paste route), the item arrives identical and viewable', async () => {
  const B = V.B;
  await B.page.fill('#add-text', idA);
  await B.page.click('#add-check');
  await B.page.waitForSelector('#add-confirm:not([hidden])');
  assert.equal(await B.page.textContent('#add-code'), codeOnA);
  assert.equal(await B.page.inputValue('#add-label'), nameA, 'the label is pre-filled with the name in the code');
  await stubAsk(B, 1);
  await B.page.click('#add-yes');
  await passwordIfAsked(B, 'body[data-contacts="1"]');
  const msg = await receive(B, pkgPath);
  assert.equal(msg, `Received "${pngName}" from ${nameA}. It is now in your vault.`);
  await waitCount(B, 1);
  const list = await B.page.evaluate(() => window.pv.list());
  assert.equal(list.items.length, 1);
  const it = list.items[0];
  assert.deepEqual([it.name, it.mime, it.size, it.thumb], [pngName, 'image/png', pngBytes.length, 'ok']);
  const got = await vaultFetch(B, `/media/${it.id}`);
  assert.equal(got.status, 200);
  assert.ok(Buffer.from(got.body, 'base64').equals(pngBytes), 'received bytes are identical');
  await B.page.click('#share-close');
  await B.page.click(`.tile[title="${pngName}"]`);
  await B.page.waitForFunction(() => { const i = document.querySelector('img#viewer-media'); return i && i.complete && i.naturalWidth === 80; });
  await B.page.click('#viewer-close');
});

test('a tampered package is rejected and leaves nothing behind', async () => {
  const B = V.B;
  await openSharing(B);
  const good = fs.readFileSync(pkgPath);
  const before = fs.readdirSync(B.items).sort();
  for (const [label, off] of [['body', good.length - 40], ['header', 150], ['signature', 200]]) {
    const bad = Buffer.from(good); bad[off] ^= 0x20;
    const f = path.join(outDir, `tampered-${label}.pvshare`);
    fs.writeFileSync(f, bad);
    const msg = await receive(B, f);
    assert.match(msg, /^Not received: (The package is damaged|The package signature is not valid|This package was made for a different vault)/, label);
    assert.deepEqual(fs.readdirSync(B.items).sort(), before, label);
    assert.deepEqual(noLeftovers(B.items), [], label);
  }
  fs.writeFileSync(path.join(outDir, 'trunc.pvshare'), good.subarray(0, good.length - 3));
  assert.match(await receive(B, path.join(outDir, 'trunc.pvshare')), /^Not received: The package is damaged/);
  assert.deepEqual(fs.readdirSync(B.items).sort(), before);
  await B.page.click('#share-close');
});

test('rot: a received rotated photo shows turned (grid and viewer, fitted); invalid rot is 0; re-share carries rot', async () => {
  const B = V.B, A = V.A;
  await openSharing(B);
  await B.page.fill('#add-text', REF.encodeIdentity(carol.agreePub, carol.sign.pub, 'Carol'));
  await B.page.click('#add-check');
  await B.page.waitForSelector('#add-confirm:not([hidden])');
  await stubAsk(B, 1);
  await B.page.click('#add-yes');
  await passwordIfAsked(B, 'body[data-contacts="2"]');
  const n0 = (await B.page.evaluate(() => window.pv.list())).items.length;
  // a wide photo: turned 90 degrees it only fits the window if its box is fitted with width and height swapped
  const wideMarker = `PVMARK-ROT-${crypto.randomBytes(16).toString('hex')}`;
  const wide = makePng(1600, 400, wideMarker);
  markers.push(['rotated png marker', Buffer.from(wideMarker)]);
  const cases = [['rot90.png', 90, 90, wide], ['rot45.png', 45, 0, pngBytes], ['rotstr.png', '90', 0, pngBytes]];
  for (const [name, rot, , media] of cases) {
    const f = path.join(outDir, name + '.pvshare');
    sealFromCarol({ mime: 'image/png', name, added: 1765000000000, rot }, media, f);
    assert.equal(await receive(B, f), `Received "${name}" from Carol. It is now in your vault.`);
  }
  await B.page.click('#share-close');
  await waitCount(B, n0 + 3);
  const items = (await B.page.evaluate(() => window.pv.list())).items;
  for (const [name, , want] of cases) assert.equal(items.find(i => i.name === name).rot, want, name);
  // grid: the turned thumbnail covers its tile exactly; the others are not turned
  const t90 = await shown(B, '.tile[title="rot90.png"] img', '.tile');
  assert.equal(t90.rot, '90');
  assert.equal(t90.deg, 90);
  assert.ok(Math.abs(t90.w - t90.cw) <= 3 && Math.abs(t90.h - t90.ch) <= 3, JSON.stringify(t90)); // content box of the bordered tile
  for (const name of ['rot45.png', 'rotstr.png']) {
    const t = await shown(B, `.tile[title="${name}"] img`, '.tile');
    assert.deepEqual([t.rot, t.deg], [null, 0], name);
  }
  // viewer: turned, taller than wide (the photo is 4:1 wide), and inside the stage
  await B.page.click('.tile[title="rot90.png"]');
  await B.page.waitForFunction(() => { const i = document.querySelector('img#viewer-media'); return i && i.complete && i.naturalWidth === 1600; });
  const v90 = await shown(B, '#viewer-media', '#viewer-stage');
  assert.equal(v90.rot, '90');
  assert.equal(v90.deg, 90);
  assert.ok(v90.h > 3.5 * v90.w && v90.inside, JSON.stringify(v90));
  assert.ok(v90.h > 0.8 * v90.ch || v90.h >= 1599, 'uses the stage height: ' + JSON.stringify(v90));
  // re-share B -> A: the package carries rot, A stores and shows it turned
  const out = path.join(outDir, 'reshare-rot90');
  await stubSave(B, out);
  await stubAsk(B, 1);
  await B.page.evaluate(() => { delete document.body.dataset.sent; });
  await B.page.click('#viewer-send');
  await B.page.waitForSelector('#picker:not([hidden])');
  await B.page.click(`#picker-list button:has-text("${nameA}")`);
  await passwordIfAsked(B, 'body[data-sent]');
  assert.equal(await B.page.getAttribute('body', 'data-sent'), 'ok', await B.page.textContent('#status'));
  await B.page.click('#viewer-close');
  const nA = (await A.page.evaluate(() => window.pv.list())).items.length;
  await openSharing(A);
  assert.equal(await receive(A, out + '.pvshare'), `Received "rot90.png" from ${nameB}. It is now in your vault.`);
  await A.page.click('#share-close');
  await waitCount(A, nA + 1);
  assert.equal((await A.page.evaluate(() => window.pv.list())).items.find(i => i.name === 'rot90.png').rot, 90);
  await A.page.click('.tile[title="rot90.png"]');
  await A.page.waitForFunction(() => { const i = document.querySelector('img#viewer-media'); return i && i.complete && i.naturalWidth === 1600; });
  const a90 = await shown(A, '#viewer-media', '#viewer-stage');
  assert.deepEqual([a90.rot, a90.deg, a90.inside], ['90', 90, true], JSON.stringify(a90));
  await A.page.click('#viewer-close');
});

test('F1/F2: only the code whose safety code was shown can be added, and only by someone who knows the password', async () => {
  const B = V.B;
  await openSharing(B);
  const mk = name => { const a = REF.newKeyPair(), s = REF.newKeyPair(); return REF.encodeIdentity(a.pub, s.pub, name); };
  const X = mk('Xavier'), Y = mk('Yolanda');
  const ids = () => B.page.evaluate(async () => (await window.pv.contacts()).contacts.map(c => c.name).sort());
  const before = await ids();
  // UI: check X, then replace the text with Y: the confirmation for X disappears
  await B.page.fill('#add-text', X);
  await B.page.click('#add-check');
  await B.page.waitForSelector('#add-confirm:not([hidden])');
  await B.page.fill('#add-text', Y);
  assert.equal(await B.page.isHidden('#add-confirm'), true, 'changing the text hides the confirmation');
  // API: an old or invented token is refused; a token is single use; Cancel in the native dialog stores nothing
  await stubAsk(B, 1);
  const r = await B.page.evaluate(async ([X, Y]) => {
    const pv = window.pv;
    const px = await pv.previewContact(X);
    const py = await pv.previewContact(Y); // previewing Y invalidates X's token
    return {
      stale: await pv.addContact(px.token, 'X', null),
      invented: await pv.addContact('00000000-0000-4000-8000-000000000000', 'X', null),
      tokenY: py.token,
    };
  }, [X, Y]);
  assert.equal(r.stale.code, 'NO_PREVIEW');
  assert.equal(r.invented.code, 'NO_PREVIEW');
  await stubAsk(B, 0);
  const c1 = await B.page.evaluate(t => window.pv.addContact(t, 'Yolanda', null), r.tokenY);
  assert.equal(c1.code, 'CANCELLED');
  assert.equal((await B.page.evaluate(t => window.pv.addContact(t, 'Yolanda', null), r.tokenY)).code, 'NO_PREVIEW', 'single use');
  assert.deepEqual(await ids(), before);
  // after a lock, adding and sending need the password again (someone at an unlocked PC does not know it)
  await B.page.click('#share-close');
  await B.page.click('#btn-lock');
  await unlock(B);
  await stubAsk(B, 1);
  await main(B, ({ dialog }) => { globalThis.__saveShown = 0; dialog.showSaveDialog = async () => { globalThis.__saveShown++; return { canceled: true }; }; });
  const r2 = await B.page.evaluate(async X => {
    const pv = window.pv;
    const t = (await pv.previewContact(X)).token;
    const item = (await pv.list()).items[0].id;
    const c = (await pv.contacts()).contacts[0].id;
    return { add: await pv.addContact(t, 'X', null), send: await pv.send(item, c, null), wrong: await pv.addContact(t, 'X', 'not the password 123'), token: t };
  }, X);
  assert.equal(r2.add.code, 'NEED_PASSWORD');
  assert.equal(r2.send.code, 'NEED_PASSWORD');
  assert.equal(r2.wrong.code, 'WRONG_PASSWORD');
  assert.equal((await asked(B)).length, 0, 'no confirmation is shown without the password');
  assert.equal(await main(B, () => globalThis.__saveShown), 0, 'no save dialog without the password');
  assert.deepEqual(await ids(), before);
  await sleep(1100); // the wrong password started the usual 1 s delay
  const ok = await B.page.evaluate(([t, pw]) => window.pv.addContact(t, 'Xavier', pw), [r2.token, PASSWORD]);
  assert.equal(ok.ok, true, JSON.stringify(ok));
  const q = await asked(B);
  assert.equal(q.length, 1);
  assert.ok(q[0].detail.includes(ok.contact.safetyCode));
  assert.deepEqual(await ids(), [...before, 'Xavier'].sort());
  await B.page.evaluate(id => window.pv.removeContact(id), ok.contact.id);
});

test('camera permission: only "media" with video, only while the camera screen is open; everything else denied', async () => {
  const { page } = V.B;
  const gum = c => page.evaluate(async c => {
    try { const s = await navigator.mediaDevices.getUserMedia(c); const k = s.getTracks().map(t => t.kind).sort().join(); s.getTracks().forEach(t => t.stop()); return k; } catch (e) { return e.name; }
  }, c);
  await main(V.B, () => { globalThis.__pvTest.stats.permissions.length = 0; });
  assert.equal(await gum({ video: true }), 'NotAllowedError', 'camera screen closed');
  assert.equal((await page.evaluate(() => window.pv.cameraOpen())).ok, true);
  assert.equal(await gum({ video: true }), 'video');
  assert.equal(await gum({ audio: true }), 'NotAllowedError', 'no microphone outside a recording with sound');
  assert.equal(await gum({ video: true, audio: true }), 'NotAllowedError');
  await page.evaluate(() => window.pv.cameraClose());
  assert.equal(await gum({ video: true }), 'NotAllowedError', 'closed again');
  const other = await page.evaluate(async () => {
    const out = {};
    out.notification = await Notification.requestPermission();
    out.geo = await new Promise(r => navigator.geolocation.getCurrentPosition(() => r('granted'), e => r('denied:' + e.code), { timeout: 3000 }));
    try { await navigator.mediaDevices.getDisplayMedia({ video: true }); out.display = 'granted'; } catch { out.display = 'denied'; }
    try { await navigator.clipboard.readText(); out.clipRead = 'granted'; } catch { out.clipRead = 'denied'; }
    try { await navigator.requestMIDIAccess({ sysex: true }); out.midi = 'granted'; } catch { out.midi = 'denied'; }
    try { out.camQuery = (await navigator.permissions.query({ name: 'camera' })).state; } catch { out.camQuery = 'error'; }
    out.devices = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.label).length;
    return out;
  });
  assert.deepEqual({ ...other, camQuery: undefined }, { notification: 'denied', geo: 'denied:1', display: 'denied', clipRead: 'denied', midi: 'denied', devices: 0, camQuery: undefined });
  assert.notEqual(other.camQuery, 'granted');
  const log = await main(V.B, () => globalThis.__pvTest.stats.permissions);
  assert.ok(log.length >= 5, JSON.stringify(log));
  for (const e of log) {
    const expected = e.perm === 'media' && e.types.length === 1 && e.types[0] === 'video' && e.ok;
    if (e.ok) assert.ok(expected, `only video media may be granted: ${JSON.stringify(e)}`);
  }
  assert.equal(log.filter(e => e.ok).length, 1, JSON.stringify(log));
  assert.ok(log.some(e => e.perm !== 'media' && !e.ok), 'other permission requests reached the handler and were denied');
});

test('network is still blocked while the camera is open (fetch, WebSocket, WebRTC UDP/TCP)', async () => {
  const { page } = V.B;
  await page.click('#btn-camera');
  await page.waitForSelector('body[data-camera="live"]');
  const sock = dgram.createSocket('udp4');
  let udp = 0, tcp = 0;
  sock.on('message', () => { udp++; });
  await new Promise(r => sock.bind(0, '0.0.0.0', r));
  const srv = net.createServer(c => { tcp++; c.on('error', () => {}); c.destroy(); });
  await new Promise(r => srv.listen(0, '0.0.0.0', r));
  const ips = Object.values(os.networkInterfaces()).flat().filter(i => i.family === 'IPv4').map(i => i.address);
  try {
    assert.equal(await main(V.B, ({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].webContents.getWebRTCIPHandlingPolicy()), 'disable_non_proxied_udp');
    const r = await page.evaluate(async ({ url, ips, port, tport }) => {
      const out = {};
      try { await fetch(url); out.fetch = 'ok'; } catch { out.fetch = 'failed'; }
      try { const ws = new WebSocket(url.replace('http', 'ws')); out.ws = await new Promise(res => { ws.onopen = () => res('ok'); ws.onerror = () => res('failed'); }); } catch { out.ws = 'failed'; }
      out.img = await new Promise(res => { const i = new Image(); i.onload = () => res('ok'); i.onerror = () => res('failed'); i.src = url + 'x.png'; });
      // WebRTC with the live camera track attached (camera permission granted makes Chromium less strict about local IPs)
      const stream = document.querySelector('#cam-video').srcObject;
      const pc = new RTCPeerConnection({ iceServers: [{ urls: `turn:${ips[ips.length - 1]}:${tport}?transport=tcp`, username: 'u', credential: 'p' }] });
      for (const t of stream.getTracks()) pc.addTrack(t, stream);
      pc.createDataChannel('x');
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      const mids = [...offer.sdp.matchAll(/a=mid:(\S+)/g)].map(m => m[1]);
      let n = 1;
      const cands = ips.map(ip => `a=candidate:${n++} 1 udp 2122260223 ${ip} ${port} typ host\r\na=candidate:${n++} 1 tcp 1518280447 ${ip} ${tport} typ host tcptype passive\r\n`).join('');
      const fp = 'a=fingerprint:sha-256 ' + Array(32).fill('AB').join(':') + '\r\n';
      const sections = offer.sdp.split(/(?=m=)/).slice(1).map((sec, i) => {
        const kind = sec.startsWith('m=video') ? 'video' : sec.startsWith('m=audio') ? 'audio' : 'application';
        if (kind === 'application') return `m=application 9 UDP/DTLS/SCTP webrtc-datachannel\r\nc=IN IP4 0.0.0.0\r\na=ice-ufrag:abcd\r\na=ice-pwd:abcdefghijklmnopqrstuvwx\r\n${fp}a=setup:passive\r\na=mid:${mids[i]}\r\na=sctp-port:5000\r\n${cands}`;
        const pts = (/m=\w+ \d+ [\w/]+ ([\d ]+)/.exec(sec) || [])[1] || '96';
        const pt = pts.split(' ')[0];
        const rtpmap = (new RegExp(`a=rtpmap:${pt} [^\\r\\n]+`).exec(sec) || [`a=rtpmap:${pt} VP8/90000`])[0];
        return `m=${kind} 9 UDP/TLS/RTP/SAVPF ${pt}\r\nc=IN IP4 0.0.0.0\r\na=ice-ufrag:abcd\r\na=ice-pwd:abcdefghijklmnopqrstuvwx\r\n${fp}a=setup:passive\r\na=mid:${mids[i]}\r\na=recvonly\r\na=rtcp-mux\r\n${rtpmap}\r\n${cands}`;
      });
      const sdp = 'v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\na=group:BUNDLE ' + mids.join(' ') + '\r\n' + sections.join('');
      try { await pc.setRemoteDescription({ type: 'answer', sdp }); out.remote = 'set'; } catch (e) { out.remote = 'rejected: ' + e.message; }
      await new Promise(r => setTimeout(r, 4000));
      out.ice = pc.iceConnectionState;
      out.local = (pc.localDescription.sdp.match(/a=candidate.*/g) || []).length;
      pc.close();
      return out;
    }, { url: serverUrl, ips, port: sock.address().port, tport: srv.address().port });
    console.log(`NOTE: with the camera open: ${JSON.stringify(r)}, UDP packets=${udp}, TCP connections=${tcp}, HTTP hits=${serverHits}`);
    assert.equal(r.fetch, 'failed');
    assert.equal(r.ws, 'failed');
    assert.equal(r.img, 'failed');
    assert.equal(r.remote, 'set', 'the WebRTC check must actually run');
    assert.equal(r.local, 0, 'no local ICE candidates');
    assert.notEqual(r.ice, 'connected');
    assert.equal(udp, 0, 'no UDP may leave the app');
    assert.equal(tcp, 0, 'no TCP may leave the app');
    assert.equal(serverHits, 0);
  } finally {
    sock.close();
    srv.close();
  }
});

test('camera: take a photo and record videos (with and without sound) straight into the vault', async () => {
  const B = V.B, { page } = B;
  const n0 = (await page.evaluate(() => window.pv.list())).items.length;
  const support = await page.evaluate(() => Object.fromEntries(['video/mp4;codecs=avc1.42E01F,mp4a.40.2', 'video/mp4;codecs=avc1,mp4a',
    'video/mp4;codecs=avc1,opus', 'video/mp4'].map(t => [t, MediaRecorder.isTypeSupported(t)])));
  console.log(`NOTE: MediaRecorder.isTypeSupported here: ${JSON.stringify(support)}`);
  const mp4 = Object.entries(support).some(([t, ok]) => ok && t.includes('avc1'));
  await main(B, () => { globalThis.__pvTest.stats.permissions.length = 0; });
  assert.equal(await page.isVisible('#camera'), true);
  await page.click('#cam-photo');
  await page.waitForSelector('body[data-photos="1"]');
  assert.match(await page.textContent('#cam-status'), /Photo saved/);
  // video without sound
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-rec="on"]');
  assert.deepEqual(await main(B, () => globalThis.__pvTest.camera()), { open: true, audio: false, recording: true, vaultRecordings: 1 });
  assert.equal(fs.readdirSync(B.items).filter(f => f.endsWith('.meta')).length, n0 + 1, 'a recording is not an item until it is finished');
  await sleep(2600);
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-videos="1"]', { timeout: 30000 });
  // video with sound: the microphone is granted only now
  await page.check('#cam-sound');
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-rec="on"]');
  assert.equal((await main(B, () => globalThis.__pvTest.camera())).audio, true);
  await sleep(2000);
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-videos="2"]', { timeout: 30000 });
  assert.equal((await main(B, () => globalThis.__pvTest.camera())).audio, false, 'microphone permission ends with the recording');
  await page.uncheck('#cam-sound');
  // the WebM fallback (a Chromium without an H.264 MediaRecorder): hide MP4 from the page's type check
  await page.evaluate(() => {
    const orig = MediaRecorder.isTypeSupported.bind(MediaRecorder);
    MediaRecorder.isTypeSupported = t => !String(t).startsWith('video/mp4') && orig(t);
    window.__restoreRecTypes = () => { MediaRecorder.isTypeSupported = orig; };
  });
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-rec="on"]');
  await sleep(2600);
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-videos="3"]', { timeout: 30000 });
  await page.evaluate(() => window.__restoreRecTypes());
  const log = await main(B, () => globalThis.__pvTest.stats.permissions);
  assert.ok(log.some(e => e.perm === 'media' && e.types.includes('audio') && e.ok), JSON.stringify(log));
  await page.click('#cam-close');
  await waitCount(B, n0 + 4);
  assert.deepEqual(await main(B, () => globalThis.__pvTest.camera()), { open: false, audio: false, recording: false, vaultRecordings: 0 });
  const items = (await page.evaluate(() => window.pv.list())).items;
  const photo = items.find(i => /^Photo .*\.jpg$/.test(i.name));
  const videos = items.filter(i => /^Video .*\.(mp4|webm)$/.test(i.name)).sort((a, b) => a.added - b.added);
  assert.ok(photo, JSON.stringify(items));
  assert.equal(videos.length, 3);
  assert.equal(photo.mime, 'image/jpeg');
  assert.deepEqual([photo.rot, ...videos.map(v => v.rot)], [0, 0, 0, 0], 'webcam media is stored upright (no rotation)');
  assert.equal(photo.thumb, 'ok');
  const want = mp4 ? ['video/mp4', 'video/mp4', 'video/webm'] : ['video/webm', 'video/webm', 'video/webm'];
  assert.deepEqual(videos.map(v => v.mime), want, 'MP4 (H.264) when this Chromium can record it, else WebM');
  for (const v of videos) {
    assert.ok(v.name.endsWith(v.mime === 'video/mp4' ? '.mp4' : '.webm'), v.name);
    assert.equal(v.thumb, 'ok', `thumbnail for ${v.name}`);
  }
  // photo plaintext and video plaintext become markers for the disk scans
  const pj = Buffer.from((await vaultFetch(B, `/media/${photo.id}`)).body, 'base64');
  assert.deepEqual([...pj.subarray(0, 3)], [0xff, 0xd8, 0xff]);
  markers.push(['camera photo bytes', pj.subarray(pj.length >> 1, (pj.length >> 1) + 48)]);
  for (const v of videos) {
    const vb = Buffer.from((await vaultFetch(B, `/media/${v.id}`)).body, 'base64');
    if (v.mime === 'video/webm') assert.equal(vb.readUInt32BE(0), 0x1a45dfa3, 'WebM');
    else {
      assert.equal(vb.toString('latin1', 4, 8), 'ftyp', 'MP4');
      // Chromium's moov durations cover only the first fragment; the vault stores them zeroed (src/mp4.js)
      const moovAt = vb.readUInt32BE(0), moovEnd = moovAt + vb.readUInt32BE(moovAt);
      assert.equal(vb.toString('latin1', moovAt + 4, moovAt + 8), 'moov');
      const copy = Buffer.from(vb.subarray(0, moovEnd));
      assert.ok(zeroDurations(copy, moovAt + 8, moovEnd), 'moov parses');
      assert.ok(copy.equals(vb.subarray(0, moovEnd)), 'mvhd/tkhd/mdhd durations are 0');
    }
    markers.push([`video bytes ${v.name}`, vb.subarray(vb.length >> 1, (vb.length >> 1) + 48)]);
    // PV_SAMPLE_OUT (optional): where to put a copy of the MP4 with sound for checks against the phone apps.
    // Only the test writes it there; the app never writes plaintext.
    if (v === videos[1] && v.mime === 'video/mp4' && process.env.PV_SAMPLE_OUT) {
      fs.writeFileSync(process.env.PV_SAMPLE_OUT, vb);
      let probe = '';
      try { probe = execSync(`ffprobe -v error -show_entries format=duration:stream=codec_name,profile,width,height -of compact ${JSON.stringify(process.env.PV_SAMPLE_OUT)}`, { encoding: 'utf8' }); } catch { probe = '(ffprobe not available)'; }
      console.log(`NOTE: MP4 sample written to ${process.env.PV_SAMPLE_OUT}\n${probe}`);
      if (probe.startsWith('stream')) {
        assert.match(probe, /codec_name=h264/);
        const d = Number(/format\|duration=([\d.]+)/.exec(probe)[1]);
        assert.ok(d > 1.2 && d < 4, `ffprobe duration ${d}`);
      }
    }
  }
  // the photo is viewable
  await page.click(`.tile[data-id="${photo.id}"]`);
  await page.waitForFunction(() => { const i = document.querySelector('img#viewer-media'); return i && i.complete && i.naturalWidth > 0; });
  await page.click('#viewer-close');
});

test('recorded MP4 and WebM play in the vault:// player with a real duration and can seek', async () => {
  const { page } = V.B;
  const items = (await page.evaluate(() => window.pv.list())).items.filter(i => /^Video /.test(i.name));
  for (const v of items) {
    await page.click(`.tile[data-id="${v.id}"]`);
    await page.waitForFunction(() => { const e = document.querySelector('video#viewer-media'); return e && e.readyState >= 2; }, null, { timeout: 30000 });
    const r = await page.$eval('#viewer-media', async el => {
      el.muted = true;
      const d = el.duration, seekEnd = el.seekable.length ? el.seekable.end(0) : 0;
      await el.play();
      await new Promise(res => { el.addEventListener('seeked', res, { once: true }); el.currentTime = 1.2; });
      const t1 = el.currentTime;
      await new Promise(res => { el.addEventListener('seeked', res, { once: true }); el.currentTime = 0.3; });
      const t2 = el.currentTime;
      await new Promise(res => setTimeout(res, 400));
      return { d, seekEnd, t1, t2, t3: el.currentTime, w: el.videoWidth, err: el.error && el.error.message };
    });
    console.log(`NOTE: ${v.name}: ${JSON.stringify(r)}`);
    assert.ok(Number.isFinite(r.d) && r.d > 1.5 && r.d < 5, `finite duration ${r.d}`);
    assert.ok(Math.abs(r.seekEnd - r.d) < 0.1, 'seekable over the whole video');
    assert.ok(Math.abs(r.t1 - 1.2) < 0.2 && Math.abs(r.t2 - 0.3) < 0.2, `seek ${r.t1} ${r.t2}`);
    assert.ok(r.t3 > r.t2, 'keeps playing after a seek');
    assert.ok(r.w > 0);
    assert.equal(r.err, null);
    await page.click('#viewer-close');
  }
});

test('rot: a received portrait video (rot 90) plays turned and fitted in the viewer', async () => {
  const B = V.B, { page } = B;
  const src = (await page.evaluate(() => window.pv.list())).items.find(i => /^Video .*\.webm$/.test(i.name));
  const webm = Buffer.from((await vaultFetch(B, `/media/${src.id}`)).body, 'base64');
  const n0 = (await page.evaluate(() => window.pv.list())).items.length;
  const f = path.join(outDir, 'portrait.pvshare');
  sealFromCarol({ mime: 'video/webm', name: 'Portrait.webm', added: 1765000000000, rot: 90 }, webm, f);
  await openSharing(B);
  assert.equal(await receive(B, f), 'Received "Portrait.webm" from Carol. It is now in your vault.');
  await page.click('#share-close');
  await waitCount(B, n0 + 1);
  const it = (await page.evaluate(() => window.pv.list())).items.find(i => i.name === 'Portrait.webm');
  assert.deepEqual([it.rot, it.video, it.thumb], [90, true, 'ok']);
  const t = await shown(B, `.tile[data-id="${it.id}"] img`, '.tile');
  assert.deepEqual([t.rot, t.deg], ['90', 90]);
  await page.click(`.tile[data-id="${it.id}"]`);
  await page.waitForFunction(() => { const e = document.querySelector('video#viewer-media'); return e && e.readyState >= 2; }, null, { timeout: 30000 });
  const v = await shown(B, '#viewer-media', '#viewer-stage');
  const dims = await page.$eval('#viewer-media', e => [e.videoWidth, e.videoHeight]);
  assert.ok(dims[0] > dims[1], 'the stored frames are landscape');
  assert.deepEqual([v.rot, v.deg, v.inside], ['90', 90, true], JSON.stringify(v));
  assert.ok(v.h > v.w, 'shown upright (portrait): ' + JSON.stringify(v));
  // its native controls would turn with it, so they are off and an upright bar (not turned, inside the stage) drives it
  assert.equal(await page.$eval('#viewer-media', e => e.controls), false);
  const bar = await shown(B, '#viewer-controls', '#viewer-stage');
  assert.deepEqual([bar.deg, bar.inside], [0, true], JSON.stringify(bar));
  assert.ok(bar.w > bar.h, 'the bar is horizontal: ' + JSON.stringify(bar));
  const paused = () => page.$eval('#viewer-media', e => e.paused);
  if (!(await paused())) await page.click('#vc-play');
  assert.equal(await paused(), true);
  await page.waitForFunction(() => document.querySelector('#vc-play').textContent === 'Play', null, { timeout: 5000 }); // set by the 'pause' event
  await page.click('#vc-play');
  await page.waitForFunction(() => !document.querySelector('#viewer-media').paused);
  await page.waitForFunction(() => document.querySelector('#vc-play').textContent === 'Pause', null, { timeout: 5000 }); // set by the 'play' event
  await page.click('#vc-mute');
  assert.equal(await page.$eval('#viewer-media', e => e.muted), true);
  await page.click('#viewer-close');
  // an unrotated video keeps the native controls and gets no bar
  await page.click(`.tile[data-id="${src.id}"]`);
  await page.waitForSelector('video#viewer-media');
  assert.deepEqual(await page.$eval('#viewer-stage', s => [s.querySelector('video').controls, !!s.querySelector('#viewer-controls')]), [true, false]);
  await page.click('#viewer-close');
});

test('a received video this PC cannot play (MPEG-TS from an older Android vault) says so instead of a blank player', async () => {
  const B = V.B, { page } = B;
  const n0 = (await page.evaluate(() => window.pv.list())).items.length;
  const ts = Buffer.alloc(188 * 40);
  for (let o = 0; o < ts.length; o += 188) { ts[o] = 0x47; crypto.randomFillSync(ts, o + 1, 187); }
  const f = path.join(outDir, 'android-ts.pvshare');
  sealFromCarol({ mime: 'video/mp2t', name: 'VID_old.ts', added: 1765000000001 }, ts, f);
  await openSharing(B);
  assert.equal(await receive(B, f), 'Received "VID_old.ts" from Carol. It is now in your vault.');
  await page.click('#share-close');
  await waitCount(B, n0 + 1);
  const it = (await page.evaluate(() => window.pv.list())).items.find(i => i.name === 'VID_old.ts');
  assert.deepEqual([it.video, it.type, it.mime, it.thumb], [true, 'video/mp2t', 'application/octet-stream', 'none']);
  await page.click(`.tile[data-id="${it.id}"]`);
  await page.waitForSelector('#viewer-unsupported');
  assert.match(await page.textContent('#viewer-unsupported'), /This video \(VID_old\.ts, type video\/mp2t\) cannot be played on this PC/);
  assert.equal(await page.$('#viewer-stage video'), null, 'no blank player');
  await page.click('#viewer-close');
});

test('an MP4 recorded by the Android vault (its fMP4 writer, from a committed fixture) plays, has a real duration and seeks', async () => {
  // test/fixtures/android-fmp4.mp4 is the Android app's own output: Mp4Test.recordingBecomesFragmentedMp4 (TsToMp4 + Fmp4Writer)
  const B = V.B, { page } = B;
  const mp4 = fs.readFileSync(path.join(__dirname, 'fixtures', 'android-fmp4.mp4'));
  const n0 = (await page.evaluate(() => window.pv.list())).items.length;
  const f = path.join(outDir, 'android-mp4.pvshare');
  sealFromCarol({ mime: 'video/mp4', name: 'VID_android.mp4', added: 1765000000002, rot: 0 }, mp4, f);
  await openSharing(B);
  assert.equal(await receive(B, f), 'Received "VID_android.mp4" from Carol. It is now in your vault.');
  await page.click('#share-close');
  await waitCount(B, n0 + 1);
  const it = (await page.evaluate(() => window.pv.list())).items.find(i => i.name === 'VID_android.mp4');
  assert.deepEqual([it.video, it.mime, it.rot, it.thumb], [true, 'video/mp4', 0, 'ok']);
  assert.ok(Buffer.from((await vaultFetch(B, `/media/${it.id}`)).body, 'base64').equals(mp4), 'stored unchanged');
  await page.click(`.tile[data-id="${it.id}"]`);
  await page.waitForFunction(() => { const e = document.querySelector('video#viewer-media'); return e && e.readyState >= 2; }, null, { timeout: 30000 });
  const r = await page.$eval('#viewer-media', async el => {
    el.muted = true;
    const d = el.duration, seekEnd = el.seekable.length ? el.seekable.end(0) : 0;
    await el.play();
    await new Promise(res => { el.addEventListener('seeked', res, { once: true }); el.currentTime = 2.0; });
    const t1 = el.currentTime;
    await new Promise(res => { el.addEventListener('seeked', res, { once: true }); el.currentTime = 0.5; });
    const t2 = el.currentTime;
    await new Promise(res => setTimeout(res, 400));
    return { d, seekEnd, t1, t2, t3: el.currentTime, w: el.videoWidth, h: el.videoHeight, err: el.error && el.error.message };
  });
  console.log(`NOTE: Android fMP4 in the PC viewer: ${JSON.stringify(r)}`);
  assert.ok(Number.isFinite(r.d) && r.d > 2.8 && r.d < 3.4, `finite duration ${r.d}`);
  assert.ok(Math.abs(r.seekEnd - r.d) < 0.15, 'seekable over the whole video');
  assert.ok(Math.abs(r.t1 - 2.0) < 0.2 && Math.abs(r.t2 - 0.5) < 0.2, `seek ${r.t1} ${r.t2}`);
  assert.ok(r.t3 > r.t2, 'keeps playing after a seek');
  assert.deepEqual([r.w, r.h, r.err], [200, 120, null]);
  await page.click('#viewer-close');
});

test('the idle lock does not cut off a recording; minimize during a recording discards it cleanly', async () => {
  const B = V.B, { page } = B;
  const n0 = (await page.evaluate(() => window.pv.list())).items.length;
  await page.click('#btn-camera');
  await page.waitForSelector('body[data-camera="live"]');
  // MP4 pieces come per fragment (about 1 s, but a loaded software encoder can hold one back for over 2 s)
  await main(B, () => globalThis.__pvTest.setIdleMs(4000));
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-rec="on"]');
  await sleep(9000); // well past the idle timeout, no mouse or keyboard input
  assert.equal((await state(B)).unlocked, true, 'recording counts as activity');
  const vids = Number(await page.getAttribute('body', 'data-videos') || 0);
  await page.click('#cam-rec');
  await page.waitForSelector(`body[data-videos="${vids + 1}"]`, { timeout: 30000 });
  await main(B, () => globalThis.__pvTest.setIdleMs(180000));
  const n1 = fs.readdirSync(B.items).filter(f => f.endsWith('.meta')).length;
  assert.equal(n1, n0 + 1);

  // now minimize in the middle of a recording
  await page.click('#cam-rec');
  await page.waitForSelector('body[data-rec="on"]');
  await sleep(2500);
  await main(B, ({ BrowserWindow }) => { BrowserWindow.getAllWindows()[0].emit('minimize'); });
  await screen(B, 'unlock');
  for (let i = 0; i < 50 && (await main(B, () => globalThis.__pvTest.camera())).vaultRecordings; i++) await sleep(100);
  assert.deepEqual(await main(B, () => globalThis.__pvTest.camera()), { open: false, audio: false, recording: false, vaultRecordings: 0 });
  assert.equal(fs.readdirSync(B.items).filter(f => f.endsWith('.meta')).length, n1, 'no item from the interrupted recording');
  assert.deepEqual(orphanBins(B.items), [], 'no half item');
  assert.deepEqual(noLeftovers(B.items), []);
  assert.equal(await page.$('video'), null, 'camera gone with the reload');
  // after the lock the camera cannot be used until the camera screen is opened again
  await unlock(B);
  await waitCount(B, n1);
  assert.equal(await page.evaluate(async () => { try { await navigator.mediaDevices.getUserMedia({ video: true }); return 'granted'; } catch (e) { return e.name; } }), 'NotAllowedError');
});

test('F3: recording pieces sent without waiting are refused and the recording is discarded (no unbounded queue)', async () => {
  const B = V.B;
  const before = fs.readdirSync(B.items).sort();
  const r = await B.page.evaluate(async () => {
    const pv = window.pv;
    await pv.cameraOpen();
    let badType;
    try { await pv.recStart(false, 'video/mp2t'); badType = 'sent'; } catch (e) { badType = e.name; }
    const { rid } = await pv.recStart(false, 'video/mp4');
    let big;
    try { pv.recChunk(rid, 0, new Uint8Array(16 * 1024 * 1024 + 1)); big = 'sent'; } catch (e) { big = e.name; }
    // 8 MiB pieces: the encryptor's queue (8 MiB) is full after the first one, so later pieces must wait
    const piece = new Uint8Array(8 << 20);
    const res = await Promise.all([...Array(12).keys()].map(i => pv.recChunk(rid, i, piece)));
    const after = await pv.recChunk(rid, 12, piece);
    await pv.cameraClose();
    return { badType, big, codes: res.map(x => (x.ok ? 'ok' : x.code)), after: after.code };
  });
  assert.notEqual(r.badType, 'sent', 'only MP4 or WebM recordings');
  assert.notEqual(r.big, 'sent', 'pieces over 16 MiB are refused by the bridge');
  assert.ok(r.codes.includes('ORDER'), JSON.stringify(r.codes));
  assert.equal(r.after, 'NO_RECORDING', 'the recording was discarded');
  await main(B, async () => { while (globalThis.__pvTest.camera().vaultRecordings) await new Promise(r => setTimeout(r, 20)); });
  assert.deepEqual(await main(B, () => globalThis.__pvTest.camera()), { open: false, audio: false, recording: false, vaultRecordings: 0 });
  assert.deepEqual(fs.readdirSync(B.items).sort(), before);
  assert.deepEqual(orphanBins(B.items), []);
});

test('no plaintext in either data dir; sharing keys and contacts stored only encrypted', async () => {
  for (const v of [V.A, V.B]) {
    const s = scan(v.userData);
    assert.ok(s.count > 5);
    assert.deepEqual(s.hits, []);
    const share = fs.readFileSync(path.join(v.userData, 'vault', 'share.pvd'));
    assert.equal(share.subarray(0, 4).toString(), 'PVD1');
    for (const id of [idA, idB]) {
      const d = REF.decodeIdentity(id);
      assert.ok(!share.includes(d.agreePub) && !share.includes(d.signPub), 'keys only encrypted');
    }
    assert.deepEqual(noLeftovers(v.items), []);
    assert.deepEqual(orphanBins(v.items), []);
  }
  console.log(`NOTE: scanned ${scan(V.A.userData).count} + ${scan(V.B.userData).count} files, ${markers.length} markers, no hits`);
});

test('wipe destroys the sharing keys and contacts; quitting leaves nothing readable', async () => {
  const A = V.A;
  await main(A, ({ dialog }) => { dialog.showMessageBox = async () => ({ response: 1 }); });
  await A.page.click('#btn-wipe');
  await A.page.fill('#modal-input', 'WIPE');
  await A.page.click('#modal-ok');
  await screen(A, 'setup');
  assert.ok(!fs.existsSync(path.join(A.userData, 'vault', 'share.pvd')));
  await createVault(A);
  await openSharing(A);
  assert.notEqual(await myCode(A), idA, 'a new vault has a new identity');
  assert.equal(await A.page.getAttribute('body', 'data-contacts'), '0');
  for (const k of ['A', 'B']) { await V[k].app.close(); V[k].app = null; }
  for (const k of ['A', 'B']) assert.deepEqual(scan(V[k].userData).hits, []);
  assert.equal(serverHits, 0);
});
