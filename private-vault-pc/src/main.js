'use strict';
const { app, BrowserWindow, Menu, ipcMain, powerMonitor, protocol, safeStorage, session } = require('electron');
const electron = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { Vault, IMAGE_EXTS, VIDEO_EXTS, importFailReason } = require('./vault');
const { backupLocalState, restoreLocalState } = require('./osstate');
const { VaultError, UUID_RE, CHUNK } = require('./vaultcrypto');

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
    'proxy-server', 'proxy-pac-url', 'host-resolver-rules', 'host-rules', 'force-webrtc-ip-handling-policy'];
  const hit = banned.find(sw => app.commandLine.hasSwitch(sw));
  if (hit) {
    try { process.stderr.write(`Private Vault: refusing to start with --${hit}\n`); } catch { /* no console */ }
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
let ses = null;
let dialogOpen = false;
let dialogGen = -1;      // vault.gen when the import picker was opened
let confirming = false;  // native wipe confirmation is showing
let importing = false;
let idleMs = 3 * 60 * 1000;
let idleTimer = null;
const readers = new Set();
const stats = { range206: 0, full200: 0, locks: 0 };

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

function lockVault() {
  clearTimeout(idleTimer);
  idleTimer = null;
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

function hardenSession(s, allowApp) {
  s.webRequest.onBeforeRequest((details, cb) => {
    cb({ cancel: !(allowApp && details.url.startsWith(ORIGIN + '/')) }); // only the app's own scheme, nothing else, ever
  });
  s.setPermissionRequestHandler((_wc, _perm, cb) => cb(false));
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
    vault.lock(); // stops readers and a running import at their next chunk
    await Promise.all([...readers].map(r => r.close()));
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
    };
  }

  registerIpc();
  createWindow();
});
