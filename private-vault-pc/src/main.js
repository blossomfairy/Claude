'use strict';
const { app, BrowserWindow, Menu, ipcMain, powerMonitor, protocol, safeStorage, session } = require('electron');
const electron = require('electron');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { Vault, IMAGE_EXTS, VIDEO_EXTS, importFailReason } = require('./vault');
const { backupLocalState, restoreLocalState } = require('./osstate');
const { isInside } = require('./pathguard');
const { VaultError, UUID_RE, CHUNK } = require('./vaultcrypto');
const { ShareStore } = require('./contacts');

const SCHEME = 'vault';
const DEAD_PROXY = 'http://127.0.0.1:1';
const ORIGIN = `${SCHEME}://app`;
const INDEX_URL = `${ORIGIN}/ui/index.html`;
const UI_DIR = path.join(__dirname, '..', 'renderer');
const UI_FILES = {
  'index.html': 'text/html; charset=utf-8',
  'app.js': 'text/javascript; charset=utf-8',
  'style.css': 'text/css; charset=utf-8',
};
// Vendored QR libraries (see vendor/VENDORED.md), served from the app's own origin like the UI files.
const VENDOR_DIR = path.join(__dirname, '..', 'vendor');
const VENDOR_FILES = { 'qrcode.js': ['qrcode-generator', 'qrcode.js'], 'jsQR.js': ['jsqr', 'jsQR.js'] };
const CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; media-src 'self'; " +
  "base-uri 'none'; form-action 'none'; frame-ancestors 'none'";
// Development/test mode exists only when started as "electron <path>" (process.defaultApp). The shipped exe
// can never be started that way (onlyLoadAppFromAsar fuse), and renaming it to electron.exe does not set
// defaultApp either, so app.isPackaged (which only looks at the executable name) is not what decides this.
const DEV = process.defaultApp === true && !app.isPackaged;
const TEST = DEV; // test hooks and the data-dir override

// ---------- process-level hardening (before ready) ----------

// Outside development mode the app refuses to start with switches that open a debugging or code-injection door.
if (!DEV) {
  const banned = ['remote-debugging-port', 'remote-debugging-pipe', 'remote-debugging-address', 'remote-allow-origins',
    'inspect', 'inspect-brk', 'inspect-port', 'inspect-wait', 'load-extension', 'disable-web-security', 'js-flags', 'no-sandbox',
    'renderer-cmd-prefix', 'utility-cmd-prefix', 'gpu-launcher', 'enable-logging', 'log-net-log', 'user-data-dir', 'disk-cache-dir',
    'proxy-server', 'proxy-pac-url', 'host-resolver-rules', 'host-rules', 'force-webrtc-ip-handling-policy',
    // Fake capture switches: the first one even skips Electron's permission handler (camera/microphone without asking).
    'use-fake-ui-for-media-stream', 'use-fake-device-for-media-stream', 'use-file-for-fake-video-capture', 'use-file-for-fake-audio-capture'];
  const hits = banned.filter(sw => app.commandLine.hasSwitch(sw));
  if (hits.length) {
    try { process.stderr.write(`Private Vault: refusing to start with ${hits.map(h => '--' + h).join(' ')}\n`); } catch { /* no console */ }
    app.exit(1);
  }
} else if (process.env.PRIVATE_VAULT_USER_DATA) {
  app.setPath('userData', path.resolve(process.env.PRIVATE_VAULT_USER_DATA));
}

const VAULT_ROOT = path.join(app.getPath('userData'), 'vault');

if (!app.requestSingleInstanceLock()) {
  app.exit(0);
} else {
  // Windows: put back Chromium's "Local State" (holds the DPAPI-wrapped key behind safeStorage) if it was
  // deleted or reset since the last successful unlock. Must happen before Electron loads that file.
  restoreLocalState(app.getPath('userData'), VAULT_ROOT);
}

// Full OS sandbox for every renderer. (--no-sandbox is refused outside development mode; it is only honoured
// there, e.g. the test suite running as root on Linux. The window keeps sandbox: true either way.)
if (!app.commandLine.hasSwitch('no-sandbox')) app.enableSandbox();
for (const [k, v] of [
  ['disable-http-cache'], ['disable-gpu-shader-disk-cache'], ['disable-background-networking'],
  ['disable-component-update'], ['disable-domain-reliability'], ['disable-breakpad'], ['no-pings'],
  ['disable-sync'], ['disable-client-side-phishing-detection'], ['disable-default-apps'],
  ['host-resolver-rules', 'MAP * ~NOTFOUND'],           // no DNS: nothing can be resolved even if a request slipped through
  // WebRTC is not covered by webRequest/CSP: without this, ICE would send STUN/DTLS over UDP to any IP literal.
  ['force-webrtc-ip-handling-policy', 'disable_non_proxied_udp'],
  // ...and whatever insists on a proxy (WebRTC TCP/TURN fallback, anything else) gets one that does not exist.
  ['proxy-server', DEAD_PROXY], ['proxy-bypass-list', '<-loopback>'],
  ['disable-features', 'MediaRouter,Translate,AutofillServerCommunication,OptimizationHints,InterestFeedContentSuggestions,CalculateNativeWinOcclusion'],
]) app.commandLine.appendSwitch(k, v);

protocol.registerSchemesAsPrivileged([
  { scheme: SCHEME, privileges: { standard: true, secure: true, stream: true, supportFetchAPI: false, corsEnabled: false } },
]);

// ---------- state ----------

let win = null;
let vault = null;
let share = null;
let ses = null;
let dialogOpen = false;
let dialogGen = -1;      // vault.gen when the import picker was opened
let confirming = false;  // native wipe confirmation is showing
let importing = false;
let idleMs = 3 * 60 * 1000;
let idleTimer = null;
const readers = new Set();
const stats = { range206: 0, full200: 0, locks: 0, permissions: [] };
// The camera may be used only while the camera (or QR scan) screen is open and the vault is unlocked; the
// microphone only while a recording with sound is running.
const camera = { open: false, audio: false };
let recording = null; // { rid, seq, rec, inFlight }
// Sharing decisions belong to the main process, not the page: a contact can be added only from the code that was
// last previewed (one-time token, the safety code computed here), and adding a contact or sending an item needs
// the vault password once per unlock plus a native confirmation that names the contact and its safety code.
let pendingContact = null; // { token, idString, name, safetyCode, gen }
let shareAuthGen = -1;     // vault.gen in which the password was re-entered for sharing
const MAX_REC_PIECE = 16 * 1024 * 1024;

function osLayer() {
  try {
    if (!safeStorage.isEncryptionAvailable()) return null;
    if (process.platform === 'linux') {
      const b = safeStorage.getSelectedStorageBackend();
      if (b === 'basic_text' || b === 'unknown') return null; // not a real OS store: hard-coded key
    }
    return {
      encrypt: buf => safeStorage.encryptString(buf.toString('base64')),
      decrypt: buf => Buffer.from(safeStorage.decryptString(Buffer.from(buf)), 'base64'),
    };
  } catch {
    return null;
  }
}

function resetIdle() {
  clearTimeout(idleTimer);
  idleTimer = null;
  if (vault && vault.unlocked) idleTimer = setTimeout(() => lockVault('idle'), idleMs);
}

function saveOsState() {
  try { if (vault && vault.unlocked && vault.osLayerActive()) backupLocalState(app.getPath('userData'), VAULT_ROOT); } catch { /* best effort */ }
}

function closeCamera() {
  camera.open = false;
  camera.audio = false;
  recording = null; // vault.lock() / rec.abort() discard what was written
}

function lockVault() {
  clearTimeout(idleTimer);
  idleTimer = null;
  closeCamera();
  pendingContact = null;
  shareAuthGen = -1;
  if (!vault) return;
  const wasUnlocked = vault.unlocked;
  const pending = vault.busyKdf;      // an unlock/create is deriving the key right now
  if (wasUnlocked) saveOsState();
  vault.lock(); // always: zeroes the key and bumps gen, so readers, imports AND an unlock in flight are dropped
  if (!wasUnlocked && !pending) return;
  stats.locks++;
  for (const r of readers) r.close();
  readers.clear();
  if (ses) ses.clearCache().catch(() => {});
  // Reloading the page drops every decoded image, video buffer and piece of UI state in the renderer.
  if (win && !win.isDestroyed()) win.webContents.reload();
}

/** After a successful unlock/create: stay unlocked only if the window is actually in front of the user. */
function settleUnlocked() {
  if (!win || win.isDestroyed() || win.isMinimized() || !win.isVisible()) { lockVault(); return false; }
  resetIdle();
  saveOsState();
  setTimeout(saveOsState, 20000).unref(); // Chromium may not have written Local State yet on a first run
  return true;
}

// ---------- vault:// protocol (UI + decrypt-on-the-fly media with Range support) ----------

const NO_STORE = { 'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0', Pragma: 'no-cache', 'X-Content-Type-Options': 'nosniff' };
const plain = (status, text = '') => new Response(text, { status, headers: { ...NO_STORE, 'Content-Type': 'text/plain' } });

function parseRange(header, size) {
  const m = /^bytes=(\d*)-(\d*)$/.exec(header.trim());
  if (!m || (m[1] === '' && m[2] === '')) return null;
  let start, end;
  if (m[1] === '') {                 // suffix: last N bytes
    const n = Number(m[2]);
    if (!Number.isSafeInteger(n) || n === 0) return null;
    start = Math.max(0, size - n);
    end = size - 1;
  } else {
    start = Number(m[1]);
    end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1);
  }
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start > end || start >= size) return null;
  return { start, end };
}

function mediaBody(reader, start, end) {
  let pos = start;
  const done = async () => { readers.delete(reader); await reader.close(); };
  return new ReadableStream({
    async pull(ctrl) {
      try {
        if (pos > end) { await done(); ctrl.close(); return; }
        const n = Math.min(CHUNK - (pos % CHUNK), end - pos + 1); // one encrypted chunk at a time
        const buf = await reader.read(pos, n);
        if (buf.length !== n) throw new VaultError('CORRUPT', 'short read');
        pos += n;
        ctrl.enqueue(new Uint8Array(buf.buffer, buf.byteOffset, buf.length));
        if (pos > end) { await done(); ctrl.close(); }
      } catch (e) {
        await done();
        ctrl.error(e);
      }
    },
    cancel: done,
  });
}

async function serve(request) {
  let url;
  try { url = new URL(request.url); } catch { return plain(400); }
  if (url.protocol !== `${SCHEME}:` || url.host !== 'app' || request.method !== 'GET') return plain(403);
  const parts = url.pathname.split('/'); // ['', area, name]
  if (parts.length !== 3) return plain(404);
  const [, area, name] = parts;

  if (area === 'ui') {
    if (!Object.hasOwn(UI_FILES, name)) return plain(404);
    const body = await fs.promises.readFile(path.join(UI_DIR, name));
    return new Response(body, {
      status: 200,
      headers: { ...NO_STORE, 'Content-Type': UI_FILES[name], 'Content-Security-Policy': CSP, 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY' },
    });
  }

  if (area === 'vendor') {
    if (!Object.hasOwn(VENDOR_FILES, name)) return plain(404);
    const body = await fs.promises.readFile(path.join(VENDOR_DIR, ...VENDOR_FILES[name]));
    return new Response(body, { status: 200, headers: { ...NO_STORE, 'Content-Type': 'text/javascript; charset=utf-8' } });
  }

  if (area !== 'media' && area !== 'thumb') return plain(404);
  if (!UUID_RE.test(name)) return plain(400);
  if (!vault.unlocked) return plain(403);
  try {
    if (area === 'thumb') {
      const jpg = await vault.thumb(name);
      if (jpg.length === 0) return plain(404);
      return new Response(jpg, { status: 200, headers: { ...NO_STORE, 'Content-Type': 'image/jpeg', 'Content-Length': String(jpg.length) } });
    }
    const { mime } = await vault.meta(name);
    const reader = await vault.openMedia(name);
    readers.add(reader);
    const size = reader.size;
    const base = { ...NO_STORE, 'Content-Type': mime, 'Accept-Ranges': 'bytes', 'Content-Disposition': 'inline' };
    const rangeHeader = request.headers.get('range');
    if (rangeHeader === null) {
      stats.full200++;
      return new Response(size ? mediaBody(reader, 0, size - 1) : (readers.delete(reader), await reader.close(), null),
        { status: 200, headers: { ...base, 'Content-Length': String(size) } });
    }
    const r = parseRange(rangeHeader, size);
    if (!r) {
      readers.delete(reader);
      await reader.close();
      return new Response(null, { status: 416, headers: { ...NO_STORE, 'Content-Range': `bytes */${size}` } });
    }
    stats.range206++;
    return new Response(mediaBody(reader, r.start, r.end), {
      status: 206,
      headers: { ...base, 'Content-Range': `bytes ${r.start}-${r.end}/${size}`, 'Content-Length': String(r.end - r.start + 1) },
    });
  } catch (e) {
    if (e && e.code === 'ENOENT') return plain(404);
    if (e instanceof VaultError && e.code === 'LOCKED') return plain(403);
    return plain(500);
  }
}

// ---------- session + window hardening ----------

/** The only permission ever granted: camera (and microphone while recording with sound) for the app's own page. */
function mediaAllowed(wc, perm, details) {
  if (perm !== 'media' || !details || details.isMainFrame !== true) return false;
  if (!win || win.isDestroyed() || wc !== win.webContents || wc.getURL() !== INDEX_URL) return false;
  if (details.requestingUrl !== INDEX_URL) return false;
  if (!vault || !vault.unlocked || !camera.open || !win.isVisible() || win.isMinimized()) return false;
  const types = Array.isArray(details.mediaTypes) ? details.mediaTypes : [];
  return types.length > 0 && types.every(t => t === 'video' || (t === 'audio' && camera.audio));
}

function hardenSession(s, allowApp) {
  s.webRequest.onBeforeRequest((details, cb) => {
    cb({ cancel: !(allowApp && details.url.startsWith(ORIGIN + '/')) }); // only the app's own scheme, nothing else, ever
  });
  s.setPermissionRequestHandler((wc, perm, cb, details) => {
    const ok = allowApp && mediaAllowed(wc, perm, details);
    if (TEST && stats.permissions.length < 200) {
      stats.permissions.push({ perm, types: (details && details.mediaTypes) || [], ok });
    }
    cb(ok);
  });
  s.setPermissionCheckHandler(() => false);
  s.setDevicePermissionHandler(() => false);
  s.setDisplayMediaRequestHandler((_req, cb) => cb(null));
  s.on('will-download', (e, item) => { e.preventDefault(); try { item.cancel(); } catch { /* already gone */ } });
  s.setSpellCheckerEnabled(false);
  s.setProxy({ mode: 'fixed_servers', proxyRules: DEAD_PROXY, proxyBypassRules: '<-loopback>' }).catch(() => {});
  try { s.setSpellCheckerDictionaryDownloadURL('https://invalid.invalid/'); } catch { /* not on macOS */ }
}

app.on('web-contents-created', (_e, wc) => {
  wc.setWindowOpenHandler(() => ({ action: 'deny' }));
  wc.setWebRTCIPHandlingPolicy('disable_non_proxied_udp');
  wc.on('will-navigate', e => e.preventDefault());
  wc.on('did-start-loading', closeCamera); // a reload (every lock does one) ends camera access
  wc.on('will-frame-navigate', e => e.preventDefault());
  wc.on('will-redirect', e => e.preventDefault());
  wc.on('will-attach-webview', e => e.preventDefault());
  wc.on('context-menu', e => e.preventDefault());
  wc.on('devtools-opened', () => wc.closeDevTools());
  wc.on('before-input-event', (e, input) => {
    const k = String(input.key || '').toLowerCase();
    const mod = input.control || input.meta;
    const devtools = k === 'f12' || (mod && input.shift && ['i', 'j', 'c'].includes(k)) || (input.meta && input.alt && ['i', 'j', 'c'].includes(k));
    if (devtools || (mod && ['p', 's', 'u'].includes(k))) e.preventDefault(); // DevTools, print, save page, view source
  });
});

function createWindow() {
  win = new BrowserWindow({
    width: 1100, height: 760, minWidth: 640, minHeight: 480,
    backgroundColor: '#14161a', title: 'Private Vault', autoHideMenuBar: true, show: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      session: ses,
      sandbox: true, contextIsolation: true, nodeIntegration: false, nodeIntegrationInWorker: false,
      nodeIntegrationInSubFrames: false, webSecurity: true, allowRunningInsecureContent: false,
      webviewTag: false, devTools: false, spellcheck: false, navigateOnDragDrop: false,
      plugins: false, enableWebSQL: false, experimentalFeatures: false, safeDialogs: true,
    },
  });
  win.removeMenu();
  win.setContentProtection(true); // Windows: WDA_EXCLUDEFROMCAPTURE; macOS: NSWindowSharingNone; Linux: no effect
  // The native import picker can make the window report minimize/hide; that alone must not lock. Once the
  // vault has been locked for another reason while the picker is up (gen moved on), the exemption is over.
  const leave = () => { if (!(dialogOpen && vault && vault.gen === dialogGen)) lockVault(); };
  win.on('minimize', leave);
  win.on('hide', leave);
  win.on('closed', () => { lockVault(); win = null; });
  win.loadURL(INDEX_URL);
}

// ---------- IPC (every handler: sender check + argument validation) ----------

function handle(channel, fn) {
  ipcMain.handle(channel, async (e, ...args) => {
    const f = e.senderFrame;
    if (!win || win.isDestroyed() || e.sender !== win.webContents || !f || f !== win.webContents.mainFrame || f.url !== INDEX_URL) {
      throw new Error('forbidden');
    }
    try {
      return await fn(...args);
    } catch (err) {
      if (err instanceof VaultError) return { ok: false, code: err.code, message: err.message };
      return { ok: false, code: 'ERROR', message: 'Something went wrong.' }; // never leak paths or stacks to the page
    }
  });
}
const isPassword = p => typeof p === 'string' && p.length > 0 && p.length <= 4096;
const noArgs = a => { if (a.length !== 0) throw new VaultError('BAD_ARGS', 'bad arguments'); };

function registerIpc() {
  handle('pv:state', (...a) => {
    noArgs(a);
    return { ok: true, exists: vault.exists, unlocked: vault.unlocked, osLayer: vault.osLayerActive(), waitMs: vault.exists ? vault.waitMs() : 0, minPassword: 10 };
  });
  handle('pv:create', async (...a) => {
    if (a.length !== 1 || !isPassword(a[0])) throw new VaultError('BAD_ARGS', 'bad arguments');
    await vault.create(a[0]);
    if (!settleUnlocked()) throw new VaultError('LOCKED', 'vault was locked');
    return { ok: true };
  });
  handle('pv:unlock', async (...a) => {
    if (a.length !== 1 || !isPassword(a[0])) throw new VaultError('BAD_ARGS', 'bad arguments');
    const r = await vault.unlock(a[0]);
    if (r.ok && !settleUnlocked()) return { ok: false, code: 'LOCKED', waitMs: 0 };
    return r;
  });
  handle('pv:lock', (...a) => { noArgs(a); lockVault(); return { ok: true }; });
  handle('pv:activity', (...a) => { noArgs(a); resetIdle(); return { ok: true }; });
  handle('pv:list', async (...a) => { noArgs(a); return { ok: true, items: await vault.list() }; });
  handle('pv:setThumb', async (...a) => {
    if (a.length !== 2 || typeof a[0] !== 'string' || !UUID_RE.test(a[0]) || !(a[1] === null || a[1] instanceof Uint8Array)) {
      throw new VaultError('BAD_ARGS', 'bad arguments');
    }
    await vault.setThumb(a[0], a[1]);
    return { ok: true };
  });
  handle('pv:remove', async (...a) => {
    if (a.length !== 1 || typeof a[0] !== 'string' || !UUID_RE.test(a[0])) throw new VaultError('BAD_ARGS', 'bad arguments');
    await vault.remove(a[0]);
    return { ok: true };
  });
  handle('pv:wipe', async (...a) => {
    noArgs(a);
    if (confirming) throw new VaultError('BUSY', 'already asking');
    // The confirmation is a native dialog owned by the main process: script in the page cannot answer it.
    confirming = true;
    let answer;
    try {
      answer = await electron.dialog.showMessageBox(win, {
        type: 'warning', title: 'Wipe vault', message: 'Wipe the vault?',
        detail: 'Every photo and video in it is destroyed permanently. This cannot be undone.',
        buttons: ['Cancel', 'Wipe everything'], defaultId: 0, cancelId: 0, noLink: true,
      });
    } finally {
      confirming = false;
    }
    if (!answer || answer.response !== 1) throw new VaultError('CANCELLED', 'wipe cancelled');
    clearTimeout(idleTimer);
    vault.lock(); // stops readers, a running import and a recording at their next chunk
    closeCamera();
    await Promise.all([...readers].map(r => r.close()));
    await vault.settle();
    readers.clear();
    for (let i = 0; importing && i < 100; i++) await new Promise(r => setTimeout(r, 50));
    try {
      await vault.wipe();
    } finally {
      if (ses) await ses.clearCache().catch(() => {});
    }
    return { ok: true };
  });
  handle('pv:import', async (...a) => {
    if (a.length !== 1 || typeof a[0] !== 'boolean') throw new VaultError('BAD_ARGS', 'bad arguments');
    const removeOriginals = a[0];
    vault.requireKey();
    if (importing || dialogOpen) throw new VaultError('BUSY', 'an import is already running');
    let picked;
    // While the native picker is open, minimize/hide events do not lock (the picker can cause them). The idle
    // timer keeps running: an abandoned picker ends with a locked vault behind it, and its result is discarded.
    dialogOpen = true;
    dialogGen = vault.gen;
    resetIdle();
    try {
      picked = await electron.dialog.showOpenDialog(win, {
        title: 'Add photos and videos to the vault',
        properties: ['openFile', 'multiSelections', 'dontAddToRecent'],
        filters: [
          { name: 'Photos and videos', extensions: [...IMAGE_EXTS, ...VIDEO_EXTS] },
          { name: 'Photos', extensions: IMAGE_EXTS },
          { name: 'Videos', extensions: VIDEO_EXTS },
        ],
      });
    } finally {
      dialogOpen = false;
    }
    // Locked (even if unlocked again since) while the picker was open: this request is dead.
    if (vault.gen !== dialogGen || !vault.unlocked) throw new VaultError('LOCKED', 'vault was locked');
    resetIdle();
    const out = { ok: true, imported: 0, removed: 0, failed: [], removeFailed: [] };
    if (!picked || picked.canceled || !Array.isArray(picked.filePaths)) return out;
    const files = picked.filePaths.filter(p => typeof p === 'string').slice(0, 5000);
    importing = true;
    try {
      let last = 0;
      for (let i = 0; i < files.length; i++) {
        const name = path.basename(files[i]).slice(0, 255);
        // Called per chunk in every phase (encrypt, verify, remove original): a long import counts as activity
        // in all of them, so the idle lock cannot cut it off half-way.
        const progress = (done, total, phase) => {
          const now = Date.now();
          if (now - last < 150) return;
          last = now;
          resetIdle();
          if (win && !win.isDestroyed()) win.webContents.send('pv:import-progress', { index: i, count: files.length, done, total, phase });
        };
        try {
          const r = await vault.importFile(files[i], removeOriginals, progress);
          out.imported++;
          if (r.removed === true) out.removed++;
          else if (r.removed === false) out.removeFailed.push(name);
        } catch (err) {
          if (err instanceof VaultError && err.code === 'LOCKED') throw err;
          out.failed.push({ name, reason: importFailReason(err) });
          if (err && (err.code === 'ENOSPC' || err.code === 'EDQUOT')) { // the rest would fail the same way
            const rest = files.length - i - 1;
            if (rest > 0) out.failed.push({ name: `${rest} more`, reason: 'skipped, not enough disk space' });
            break;
          }
        }
      }
    } finally {
      importing = false;
      resetIdle();
    }
    return out;
  });

  // ---------- sharing ----------
  const str = (v, max) => { if (typeof v !== 'string' || v.length > max) throw new VaultError('BAD_ARGS', 'bad arguments'); return v; };
  const contactArg = v => { if (typeof v !== 'string' || !/^[0-9a-f]{32}$/.test(v)) throw new VaultError('BAD_ARGS', 'bad arguments'); return v; };
  const one = (a, check) => { if (a.length !== 1) throw new VaultError('BAD_ARGS', 'bad arguments'); return check(a[0]); };

  handle('pv:identity', async (...a) => {
    noArgs(a);
    const r = await share.identity();
    return { ok: true, string: r.string, name: r.name, isDefaultName: r.isDefaultName, changed: r.changed, warning: r.warning };
  });
  handle('pv:setName', async (...a) => { await share.setName(one(a, v => str(v, 256))); return { ok: true }; });
  handle('pv:saveIdentity', async (...a) => {
    noArgs(a);
    const { string } = await share.identity();
    const r = await picker(() => electron.dialog.showSaveDialog(win, {
      title: 'Save my vault code', defaultPath: 'my-vault-code.pvid', filters: [{ name: 'Vault code', extensions: ['pvid'] }],
      properties: ['dontAddToRecent', 'showOverwriteConfirmation'],
    }));
    if (!r || r.canceled || typeof r.filePath !== 'string' || !r.filePath) return { ok: false, code: 'CANCELLED' };
    const file = withExt(r.filePath, '.pvid');
    await fs.promises.writeFile(file, string + '\n', { mode: 0o644 });
    return { ok: true };
  });
  handle('pv:openIdentity', async (...a) => {
    noArgs(a);
    vault.requireKey();
    const r = await picker(() => electron.dialog.showOpenDialog(win, {
      title: 'Open a vault code', properties: ['openFile', 'dontAddToRecent'], filters: [{ name: 'Vault code', extensions: ['pvid', 'txt'] }],
    }));
    if (!r || r.canceled || !Array.isArray(r.filePaths) || typeof r.filePaths[0] !== 'string') return { ok: false, code: 'CANCELLED' };
    const fh = await fs.promises.open(r.filePaths[0], 'r');
    try {
      const buf = Buffer.alloc(1024);
      const { bytesRead } = await fh.read(buf, 0, buf.length, 0);
      return { ok: true, string: buf.subarray(0, bytesRead).toString('utf8').trim().slice(0, 400) };
    } finally {
      await fh.close();
    }
  });
  handle('pv:previewContact', async (...a) => {
    const idString = one(a, v => str(v, 4096)).trim();
    pendingContact = null;
    const r = await share.preview(idString);
    if (r.known) return { ok: true, name: r.name, safetyCode: r.safetyCode, known: true };
    pendingContact = { token: crypto.randomUUID(), idString, name: r.name, safetyCode: r.safetyCode, gen: vault.gen };
    return { ok: true, name: r.name, safetyCode: r.safetyCode, known: false, token: pendingContact.token };
  });
  handle('pv:addContact', async (...a) => {
    if (a.length !== 3) throw new VaultError('BAD_ARGS', 'bad arguments');
    const token = str(a[0], 64), labelIn = str(a[1], 256), password = pwArg(a[2]);
    const p = pendingContact;
    if (!p || p.token !== token || p.gen !== vault.gen) throw new VaultError('NO_PREVIEW', 'Check the vault code again first.');
    await requireShareAuth(password);
    const label = await share.labelFor(labelIn, p.name);
    if (pendingContact !== p) throw new VaultError('NO_PREVIEW', 'Check the vault code again first.');
    pendingContact = null; // single use, whatever the answer
    const yes = await nativeConfirm({
      title: 'Add contact', message: `Add "${label}" as a trusted contact?`,
      detail: `Name in their vault code: ${p.name || '(none)'}\n\nSafety code:\n${p.safetyCode}\n\n` +
        'Add only if the other person\'s screen shows exactly this safety code, compared in person or on a voice call you trust. ' +
        'Packages from this vault will then be accepted, and you can send items to it.',
      buttons: ['Cancel', 'Add contact'],
    });
    if (!yes) return { ok: false, code: 'CANCELLED', message: 'The contact was not added.' };
    return { ok: true, contact: await share.addContact(p.idString, label, p.safetyCode) };
  });
  handle('pv:contacts', async (...a) => { noArgs(a); return { ok: true, contacts: await share.contacts() }; });
  handle('pv:removeContact', async (...a) => { await share.removeContact(one(a, contactArg)); return { ok: true }; });
  handle('pv:send', async (...a) => {
    if (a.length !== 3 || typeof a[0] !== 'string' || !UUID_RE.test(a[0])) throw new VaultError('BAD_ARGS', 'bad arguments');
    const itemId = a[0];
    const contact = await share.findContact(contactArg(a[1]));
    const password = pwArg(a[2]);
    const meta = await vault.itemMeta(itemId);
    await requireShareAuth(password);
    const code = await share.safetyCodeFor(contact);
    const yes = await nativeConfirm({
      title: 'Send to contact', message: `Send "${String(meta.name).slice(0, 120)}" to ${contact.name}?`,
      detail: `Contact: ${contact.name}${contact.codeName && contact.codeName !== contact.name ? ` (name in their code: ${contact.codeName})` : ''}\n` +
        `Safety code: ${code}\n\n` +
        'Next you choose where to save an encrypted package that only this contact\'s vault can open. ' +
        'Once it has been sent you cannot take it back, and the recipient can keep or photograph it.',
      buttons: ['Cancel', 'Continue'],
    });
    if (!yes) return { ok: false, code: 'CANCELLED' };
    const r = await picker(() => electron.dialog.showSaveDialog(win, {
      title: `Save the encrypted package for ${contact.name}`, defaultPath: 'vault-item.pvshare',
      filters: [{ name: 'Private Vault package', extensions: ['pvshare'] }], properties: ['dontAddToRecent', 'showOverwriteConfirmation'],
    }));
    if (!r || r.canceled || typeof r.filePath !== 'string' || !r.filePath) return { ok: false, code: 'CANCELLED' };
    const file = withExt(r.filePath, '.pvshare');
    return busy(async () => {
      const out = await share.send(itemId, contact, file, progressTo('pv:share-progress', 'seal'));
      return { ok: true, size: out.size, to: contact.name };
    });
  });
  handle('pv:receive', async (...a) => {
    noArgs(a);
    vault.requireKey();
    const r = await picker(() => electron.dialog.showOpenDialog(win, {
      title: 'Receive a Private Vault package', properties: ['openFile', 'dontAddToRecent'],
      filters: [{ name: 'Private Vault package', extensions: ['pvshare'] }],
    }));
    if (!r || r.canceled || !Array.isArray(r.filePaths) || typeof r.filePaths[0] !== 'string') return { ok: false, code: 'CANCELLED' };
    return busy(async () => {
      const out = await share.receive(r.filePaths[0], progressTo('pv:share-progress', 'open'));
      return { ok: true, id: out.id, name: out.name.slice(0, 255), from: out.from };
    });
  });

  // ---------- camera ----------
  handle('pv:cameraOpen', (...a) => { noArgs(a); vault.requireKey(); camera.open = true; camera.audio = false; resetIdle(); return { ok: true }; });
  handle('pv:cameraClose', (...a) => {
    noArgs(a);
    if (recording) recording.rec.abort();
    closeCamera();
    return { ok: true };
  });
  handle('pv:photo', async (...a) => {
    const bytes = one(a, v => v);
    if (!(bytes instanceof Uint8Array) || bytes.length < 4 || bytes.length > MAX_PHOTO || bytes[0] !== 0xff || bytes[1] !== 0xd8 || bytes[2] !== 0xff) {
      throw new VaultError('BAD_ARGS', 'bad photo');
    }
    vault.requireKey();
    if (!camera.open) throw new VaultError('CAMERA_CLOSED', 'the camera is not open');
    const buf = Buffer.from(bytes);
    try {
      const id = await vault.storeStream([buf], () => ({ mime: 'image/jpeg', name: `Photo ${stamp()}.jpg`, added: Date.now() }));
      resetIdle();
      return { ok: true, id };
    } finally {
      buf.fill(0);
    }
  });
  handle('pv:recStart', (...a) => {
    // a[1]: the container the page's MediaRecorder writes (MP4 preferred, WebM where MP4 is not available)
    if (a.length !== 2 || typeof a[0] !== 'boolean' || typeof a[1] !== 'string' || !REC_EXT[a[1]]) throw new VaultError('BAD_ARGS', 'bad arguments');
    const [withAudio, mime] = a;
    vault.requireKey();
    if (!camera.open) throw new VaultError('CAMERA_CLOSED', 'the camera is not open');
    if (recording) throw new VaultError('BUSY', 'already recording');
    const rec = vault.beginRecording({ mime, name: `Video ${stamp()}.${REC_EXT[mime]}` });
    recording = { rid: crypto.randomUUID(), seq: 0, rec };
    camera.audio = withAudio;
    resetIdle();
    return { ok: true, rid: recording.rid };
  });
  const recArg = rid => {
    if (!recording || typeof rid !== 'string' || rid !== recording.rid) throw new VaultError('NO_RECORDING', 'no such recording');
    return recording;
  };
  handle('pv:recChunk', async (...a) => {
    if (a.length !== 3 || !Number.isSafeInteger(a[1]) || !(a[2] instanceof Uint8Array)) throw new VaultError('BAD_ARGS', 'bad arguments');
    const r = recArg(a[0]);
    // One piece at a time: a page that fires pieces without waiting would otherwise queue them all in memory.
    if (a[1] !== r.seq || r.inFlight || a[2].length > MAX_REC_PIECE) {
      r.rec.abort();
      recording = null;
      throw new VaultError('ORDER', 'recording data arrived out of order');
    }
    r.seq++;
    r.inFlight = true;
    resetIdle(); // a running recording is activity: the idle lock must not cut it off
    try {
      await r.rec.push(a[2]);
    } finally {
      r.inFlight = false;
    }
    return { ok: true };
  });
  handle('pv:recStop', async (...a) => {
    if (a.length !== 2 || typeof a[1] !== 'number' || !Number.isFinite(a[1]) || a[1] < 0) throw new VaultError('BAD_ARGS', 'bad arguments');
    const r = recArg(a[0]);
    recording = null;
    camera.audio = false;
    const out = await r.rec.finish(a[1]);
    resetIdle();
    return { ok: true, id: out.id, durationKnown: out.durationKnown };
  });
  handle('pv:recAbort', async (...a) => {
    const r = one(a, recArg);
    recording = null;
    camera.audio = false;
    await r.rec.abort();
    return { ok: true };
  });
}

const MAX_PHOTO = 64 * 1024 * 1024;
const REC_EXT = { __proto__: null, 'video/mp4': 'mp4', 'video/webm': 'webm' };
const pwArg = v => { if (v === null) return null; if (!isPassword(v)) throw new VaultError('BAD_ARGS', 'bad arguments'); return v; };
/** Sharing needs the vault password once per unlock: someone at an unlocked PC cannot add a contact or send. */
async function requireShareAuth(password) {
  vault.requireKey();
  if (shareAuthGen === vault.gen) return;
  if (password === null) throw new VaultError('NEED_PASSWORD', 'Enter your vault password to allow sharing until the vault locks.');
  const gen = vault.gen;
  const r = await vault.verifyPassword(password);
  if (!r.ok) {
    if (r.code === 'LOCKED') throw new VaultError('LOCKED', 'vault was locked');
    throw new VaultError('WRONG_PASSWORD', `Wrong password.${r.waitMs > 0 ? ` Try again in ${Math.ceil(r.waitMs / 1000)} s.` : ''}`);
  }
  if (vault.gen !== gen) throw new VaultError('LOCKED', 'vault was locked');
  shareAuthGen = gen;
  resetIdle();
}
/** A yes/no question asked in a native dialog owned by this process: script in the page cannot answer it. */
async function nativeConfirm(opts) {
  if (confirming) throw new VaultError('BUSY', 'already asking');
  confirming = true;
  const gen = vault.gen;
  let answer;
  try {
    answer = await electron.dialog.showMessageBox(win, { type: 'question', defaultId: 0, cancelId: 0, noLink: true, ...opts });
  } finally {
    confirming = false;
  }
  if (vault.gen !== gen || !vault.unlocked) throw new VaultError('LOCKED', 'vault was locked');
  resetIdle();
  return !!answer && answer.response === 1;
}
const pad2 = x => String(x).padStart(2, '0');
function stamp(d = new Date()) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}.${pad2(d.getMinutes())}.${pad2(d.getSeconds())}`;
}
function withExt(p, ext) {
  const file = p.toLowerCase().endsWith(ext) ? p : p + ext;
  if (isInside(app.getPath('userData'), file) || isInside(VAULT_ROOT, file)) throw new VaultError('BAD_FILE', 'Choose a folder outside the app data folder.');
  return file;
}
/**
 * Runs a native file dialog. While it is open, minimize/hide do not lock (the dialog can cause them), but the
 * idle timer keeps running; if the vault was locked in the meantime the result is discarded.
 */
async function picker(show) {
  vault.requireKey();
  if (importing || dialogOpen) throw new VaultError('BUSY', 'another operation is running');
  dialogOpen = true;
  dialogGen = vault.gen;
  resetIdle();
  let r;
  try {
    r = await show();
  } finally {
    dialogOpen = false;
  }
  if (vault.gen !== dialogGen || !vault.unlocked) throw new VaultError('LOCKED', 'vault was locked');
  resetIdle();
  return r;
}
async function busy(fn) {
  if (importing) throw new VaultError('BUSY', 'another operation is running');
  importing = true;
  try { return await fn(); } finally { importing = false; resetIdle(); }
}
function progressTo(channel, phase) {
  let last = 0;
  return (done, total) => {
    const now = Date.now();
    if (now - last < 150) return;
    last = now;
    resetIdle();
    if (win && !win.isDestroyed()) win.webContents.send(channel, { done, total, phase });
  };
}

// ---------- start ----------

app.on('second-instance', () => {
  if (win && !win.isDestroyed()) { if (win.isMinimized()) win.restore(); win.focus(); }
});
app.on('window-all-closed', () => app.quit());
app.on('before-quit', () => { if (vault) vault.lock(); });

app.whenReady().then(() => {
  Menu.setApplicationMenu(null);
  vault = new Vault(VAULT_ROOT, osLayer);
  vault.init();
  share = new ShareStore(vault);

  hardenSession(session.defaultSession, false);          // nothing uses it; block it completely
  ses = session.fromPartition('vault', { cache: false }); // no "persist:" prefix => in-memory only
  hardenSession(ses, true);
  ses.protocol.handle(SCHEME, serve);

  powerMonitor.on('lock-screen', () => lockVault());
  powerMonitor.on('suspend', () => lockVault());

  if (TEST) {
    globalThis.__pvTest = {
      stats,
      dev: DEV,
      busyKdf: () => vault.busyKdf,
      setIdleMs: ms => { idleMs = ms; resetIdle(); },
      keyRef: () => vault.key,
      state: () => ({ unlocked: vault.unlocked, keyIsNull: vault.key === null, readers: readers.size, dialogOpen }),
      camera: () => ({ ...camera, recording: !!recording, vaultRecordings: vault.recordings.size }),
    };
  }

  registerIpc();
  createWindow();
});
