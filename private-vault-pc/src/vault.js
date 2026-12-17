'use strict';
// Encrypted store. No Electron imports: the OS key layer is injected by main.js.
const crypto = require('node:crypto');
const fs = require('node:fs');
const fsp = fs.promises;
const path = require('node:path');
const vc = require('./vaultcrypto');
const { WebmFixer } = require('./webm');
const { Mp4Fixer } = require('./mp4');
const { displayRotation } = require('./pvshare');
const { VaultError, UUID_RE, CHUNK } = vc;

// ext -> [mime, isVideo]. Formats Chromium cannot decode still import; they get a placeholder tile.
const TYPES = {
  jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', gif: 'image/gif', webp: 'image/webp',
  bmp: 'image/bmp', avif: 'image/avif', heic: 'image/heic', heif: 'image/heif', tif: 'image/tiff', tiff: 'image/tiff',
  mp4: 'video/mp4', m4v: 'video/mp4', mov: 'video/mp4', webm: 'video/webm', mkv: 'video/x-matroska',
  avi: 'video/x-msvideo', '3gp': 'video/3gpp', wmv: 'video/x-ms-wmv', mpg: 'video/mpeg', mpeg: 'video/mpeg',
};
const IMAGE_EXTS = Object.keys(TYPES).filter(e => TYPES[e].startsWith('image/'));
const VIDEO_EXTS = Object.keys(TYPES).filter(e => TYPES[e].startsWith('video/'));
const MIMES = new Set([...Object.values(TYPES), 'video/quicktime']); // quicktime: may arrive from an iPhone vault
const MAX_RECORD_PIECE = 16 * 1024 * 1024; // one MediaRecorder timeslice (1 s) is far smaller
const MAX_THUMB = 400 * 1024;
const MAX_META = 64 * 1024;
const MAX_DELAY_MS = 5 * 60 * 1000;

function checkId(id) {
  if (typeof id !== 'string' || !UUID_RE.test(id)) throw new VaultError('BAD_ID', 'invalid item id');
  return id;
}

class Vault {
  /** getOsLayer: () => { encrypt, decrypt } | null, evaluated lazily (safeStorage needs app ready). */
  constructor(root, getOsLayer = () => null) {
    this.root = root;
    this.items = path.join(root, 'items');
    this.keyPath = path.join(root, 'key.json');
    this.attemptsPath = path.join(root, 'attempts.json');
    this.getOsLayer = getOsLayer;
    this.key = null;
    this.gen = 0;          // bumped on every lock; long operations compare it to detect a lock
    this.busyKdf = false;
    this.getKey = () => this.requireKey();
    this.lockHooks = [];          // called synchronously by lock() (e.g. the sharing store zeroes its keys)
    this.recordings = new Set();  // camera recordings being written; a lock aborts and discards them
  }

  init() {
    fs.mkdirSync(this.items, { recursive: true, mode: 0o700 });
    // Leftovers from an interrupted import: temp files and items without metadata.
    for (const dir of [this.root, this.items]) {
      for (const f of fs.readdirSync(dir)) if (f.endsWith('.tmp')) fs.rmSync(path.join(dir, f), { force: true });
    }
    // No key file = nothing here can ever be decrypted (never created, or a wipe that could not finish,
    // e.g. a file was held open by antivirus). Finish the job so no orphaned ciphertext stays behind.
    if (!this.exists) {
      for (const f of fs.readdirSync(this.items)) {
        try { fs.rmSync(path.join(this.items, f), { recursive: true, force: true }); } catch { /* retried on the next start */ }
      }
      try { fs.rmSync(this.attemptsPath, { force: true }); } catch { /* same */ }
      try { fs.rmSync(path.join(this.root, 'share.pvd'), { force: true }); } catch { /* same */ }
      try { fs.rmSync(path.join(this.root, 'share.ver'), { force: true }); } catch { /* same */ }
    }
    const names = new Set(fs.readdirSync(this.items));
    for (const f of names) {
      const m = /^(.+)\.(bin|thm)$/.exec(f);
      if (m && !names.has(m[1] + '.meta')) fs.rmSync(path.join(this.items, f), { force: true });
    }
  }

  file(id, kind) { return path.join(this.items, `${checkId(id)}.${kind}`); }
  get exists() { return fs.existsSync(this.keyPath); }
  get unlocked() { return this.key !== null; }
  requireKey() {
    if (!this.key) throw new VaultError('LOCKED', 'vault is locked');
    return this.key;
  }
  osLayerActive() { return !!this.getOsLayer(); }

  lock() {
    if (this.key) this.key.fill(0);
    this.key = null;
    this.gen++;
    for (const h of this.lockHooks) { try { h(); } catch { /* a hook must never stop the lock */ } }
    for (const r of this.recordings) r.abort();
  }

  /** Resolves once every recording that was running has been finished or discarded. */
  async settle() {
    await Promise.allSettled([...this.recordings].map(r => r.settled));
  }

  // ---------- password ----------

  readAttempts() {
    try {
      const a = JSON.parse(fs.readFileSync(this.attemptsPath, 'utf8'));
      if (Number.isInteger(a.fails) && a.fails >= 0 && Number.isFinite(a.notBefore)) return a;
    } catch { /* none */ }
    return { fails: 0, notBefore: 0 };
  }
  waitMs() {
    const a = this.readAttempts();
    // A clock set backwards must not turn the delay into a lock-out longer than the maximum.
    return Math.max(0, Math.min(a.notBefore - Date.now(), MAX_DELAY_MS));
  }

  async create(password) {
    if (this.exists) throw new VaultError('EXISTS', 'a vault already exists');
    if (this.busyKdf) throw new VaultError('BUSY', 'busy');
    this.busyKdf = true;
    const gen = this.gen;
    try {
      const { dataKey, keyFile } = await vc.createKeyFile(password, this.getOsLayer());
      if (this.exists) { dataKey.fill(0); throw new VaultError('EXISTS', 'a vault already exists'); }
      fs.mkdirSync(this.items, { recursive: true, mode: 0o700 });
      await vc.writeFileAtomic(this.keyPath, JSON.stringify(keyFile));
      // A lock request (screen lock, sleep, minimize) that arrived while the key was being derived wins:
      // the vault exists now, but stays locked.
      if (this.gen !== gen) { dataKey.fill(0); throw new VaultError('LOCKED', 'vault was locked'); }
      this.lock();
      this.key = dataKey;
    } finally {
      this.busyKdf = false;
    }
  }

  /** Returns { ok: true } or { ok: false, code: WAIT | WRONG_PASSWORD | LOCKED, waitMs }. Failed attempts get an increasing delay. */
  async unlock(password) {
    if (!this.exists) throw new VaultError('NO_VAULT', 'no vault');
    if (this.busyKdf) throw new VaultError('BUSY', 'busy');
    const wait = this.waitMs();
    if (wait > 0) return { ok: false, code: 'WAIT', waitMs: wait };
    this.busyKdf = true;
    const gen = this.gen;
    try {
      const keyFile = JSON.parse(await fsp.readFile(this.keyPath, 'utf8'));
      const dataKey = await vc.openKeyFile(keyFile, password, this.getOsLayer());
      await fsp.rm(this.attemptsPath, { force: true });
      // Lock requests during the key derivation are not lost: the key is dropped instead of installed.
      if (this.gen !== gen) { dataKey.fill(0); return { ok: false, code: 'LOCKED', waitMs: 0 }; }
      this.lock();
      this.key = dataKey;
      return { ok: true };
    } catch (e) {
      return this.failedAttempt(e);
    } finally {
      this.busyKdf = false;
    }
  }

  async failedAttempt(e) {
    if (e instanceof SyntaxError) throw new VaultError('BAD_KEYFILE', 'key file is damaged');
    if (!(e instanceof VaultError) || e.code !== 'WRONG_PASSWORD') throw e;
    const fails = this.readAttempts().fails + 1;
    const delay = Math.min(1000 * 2 ** Math.min(fails - 1, 20), MAX_DELAY_MS);
    await vc.writeFileAtomic(this.attemptsPath, JSON.stringify({ fails, notBefore: Date.now() + delay }));
    return { ok: false, code: 'WRONG_PASSWORD', waitMs: delay };
  }

  /**
   * Re-checks the password while the vault is open (before sharing is allowed). Same delay after wrong attempts
   * as unlock(), so it is no faster way to guess. Returns { ok: true } or { ok: false, code, waitMs }.
   */
  async verifyPassword(password) {
    this.requireKey();
    if (this.busyKdf) throw new VaultError('BUSY', 'busy');
    const wait = this.waitMs();
    if (wait > 0) return { ok: false, code: 'WAIT', waitMs: wait };
    this.busyKdf = true;
    const gen = this.gen;
    try {
      const keyFile = JSON.parse(await fsp.readFile(this.keyPath, 'utf8'));
      const k = await vc.openKeyFile(keyFile, password, this.getOsLayer());
      const same = this.gen === gen && !!this.key && k.length === this.key.length && crypto.timingSafeEqual(k, this.key);
      k.fill(0);
      if (this.gen !== gen || !this.key) return { ok: false, code: 'LOCKED', waitMs: 0 };
      if (!same) throw new VaultError('WRONG_PASSWORD');
      await fsp.rm(this.attemptsPath, { force: true });
      return { ok: true };
    } catch (e) {
      return this.failedAttempt(e);
    } finally {
      this.busyKdf = false;
    }
  }

  // ---------- items ----------

  async list() {
    this.requireKey();
    const names = await fsp.readdir(this.items);
    const have = new Set(names);
    const out = [];
    for (const f of names) {
      if (!f.endsWith('.meta')) continue;
      const id = f.slice(0, -5);
      if (!UUID_RE.test(id)) continue;
      try {
        const m = JSON.parse((await vc.decryptAll(this.getKey, id, 'meta', this.file(id, 'meta'), MAX_META)).toString('utf8'));
        const mime = MIMES.has(m.mime) ? m.mime : 'application/octet-stream';
        // `type`: the stored type even if this PC cannot show it (e.g. video/mp2t from an older Android vault), so
        // the page can say "cannot be played here" instead of trying. Only `mime` is ever served as Content-Type.
        const type = typeof m.mime === 'string' && /^(image|video)\/[a-z0-9][a-z0-9.+-]{0,62}$/.test(m.mime) ? m.mime : mime;
        let thumb = 'pending';
        if (have.has(id + '.thm')) {
          thumb = (await fsp.stat(this.file(id, 'thm'))).size > vc.MAGIC.length + vc.IV + vc.TAG ? 'ok' : 'none';
        }
        out.push({
          id, mime, type, thumb, video: type.startsWith('video/'),
          name: String(m.name || '').slice(0, 255), size: Number(m.size) || 0, added: Number(m.added) || 0,
          rot: displayRotation(m),
        });
      } catch (e) {
        if (e instanceof VaultError && e.code === 'LOCKED') throw e;
        // damaged entry: skip it rather than break the whole vault
      }
    }
    return out.sort((a, b) => b.added - a.added || (a.id < b.id ? -1 : 1));
  }

  async meta(id) {
    const m = JSON.parse((await vc.decryptAll(this.getKey, checkId(id), 'meta', this.file(id, 'meta'), MAX_META)).toString('utf8'));
    return { mime: MIMES.has(m.mime) ? m.mime : 'application/octet-stream' };
  }

  /**
   * Imports one file. Plaintext is only ever streamed through memory.
   * The source is opened once; that handle is used for reading and for every later check.
   * With removeOriginal, the source is destroyed only after the encrypted copy was re-read from disk,
   * authenticated chunk by chunk, found identical (size + SHA-256) to what was read and flushed to disk,
   * AND the source is still the same, unchanged file (see destroyOriginal).
   * onProgress(doneBytes, totalBytes, phase) with phase 'encrypt' | 'verify' | 'remove'.
   * Returns { id, removed: true|false|null, removeError? }.
   */
  async importFile(srcPath, removeOriginal, onProgress = () => {}) {
    this.requireKey();
    const gen = this.gen;
    const alive = () => { if (this.gen !== gen || !this.key) throw new VaultError('LOCKED', 'vault was locked during import'); };
    if (typeof srcPath !== 'string' || !path.isAbsolute(srcPath)) throw new VaultError('BAD_FILE', 'bad path');
    const ext = path.extname(srcPath).slice(1).toLowerCase();
    const mime = TYPES[ext];
    if (!mime) throw new VaultError('BAD_TYPE', 'not a supported photo or video file');
    const real = await fsp.realpath(srcPath);
    if (real.startsWith(path.resolve(this.root) + path.sep)) throw new VaultError('BAD_FILE', 'file is inside the vault');

    const src = await fsp.open(real, 'r');
    try {
      const st = await src.stat({ bigint: true });
      if (!st.isFile()) throw new VaultError('BAD_FILE', 'not a regular file');
      const total = Number(st.size);
      const id = crypto.randomUUID();
      const bin = this.file(id, 'bin');
      const metaFile = this.file(id, 'meta');
      let enc;
      try {
        const counted = (async function* () {
          let pos = 0;
          for (;;) {
            const b = Buffer.allocUnsafe(CHUNK);
            const { bytesRead } = await src.read(b, 0, CHUNK, pos);
            if (bytesRead === 0) return;
            pos += bytesRead;
            onProgress(pos, total, 'encrypt');
            yield b.subarray(0, bytesRead);
          }
        })();
        enc = await vc.encryptStream(this.getKey, id, 'bin', counted, bin);
        alive();
        const check = await vc.verifyFile(this.getKey, id, 'bin', bin, (d, t) => { alive(); onProgress(d, t, 'verify'); });
        if (check.size !== enc.size || check.sha256 !== enc.sha256) throw new VaultError('VERIFY', 'verification failed');
        alive();
        const meta = { name: path.basename(srcPath).slice(0, 255), mime, size: enc.size, added: Date.now() };
        // Metadata is written last: an item only exists once it is completely stored and verified.
        await vc.encryptBytes(this.getKey, id, 'meta', Buffer.from(JSON.stringify(meta), 'utf8'), metaFile);
        alive();
      } catch (e) {
        for (const k of ['meta', 'bin', 'thm']) await fsp.rm(this.file(id, k), { force: true }).catch(() => {});
        await fsp.rm(bin + '.tmp', { force: true }).catch(() => {});
        throw e;
      }

      if (!removeOriginal) return { id, removed: null };
      try {
        await vc.makeDurable([bin, metaFile]); // the vault copy must survive a power cut before the original goes
        await destroyOriginal(src, real, st, enc, (d, t) => onProgress(d, t, 'remove'));
        return { id, removed: true };
      } catch (e) {
        return { id, removed: false, removeError: e.code || 'ERROR' };
      }
    } finally {
      await src.close().catch(() => {});
    }
  }

  async itemMeta(id) {
    const m = JSON.parse((await vc.decryptAll(this.getKey, checkId(id), 'meta', this.file(id, 'meta'), MAX_META)).toString('utf8'));
    return { name: String(m.name || ''), mime: String(m.mime || 'application/octet-stream'), added: Number(m.added) || 0, size: Number(m.size) || 0, rot: displayRotation(m) };
  }

  /**
   * Stores a new item from an async iterable of plaintext Buffers (camera photo, received package).
   * Same guarantees as importFile: encrypted while streaming, re-read and authenticated, metadata written last,
   * and on any failure (including a lock) nothing of the item is left. getMeta() is called only after the
   * source has been fully consumed and verified, so a source may decide its metadata (or fail) at its end.
   * getMeta() may return `rot` (display rotation, SHARE_FORMAT.md section 4): only the received-package path
   * (ShareStore.receive, from the authenticated package) passes one; the renderer never reaches this method.
   * Stored only when non-zero, so items without it (all older items) read as 0.
   */
  async storeStream(source, getMeta, onProgress = () => {}) {
    this.requireKey();
    const gen = this.gen;
    const alive = () => { if (this.gen !== gen || !this.key) throw new VaultError('LOCKED', 'vault was locked'); };
    const id = crypto.randomUUID();
    const bin = this.file(id, 'bin');
    const metaFile = this.file(id, 'meta');
    try {
      const enc = await vc.encryptStream(this.getKey, id, 'bin', source, bin);
      alive();
      const check = await vc.verifyFile(this.getKey, id, 'bin', bin, (d, t) => { alive(); onProgress(d, t); });
      if (check.size !== enc.size || check.sha256 !== enc.sha256) throw new VaultError('VERIFY', 'verification failed');
      alive();
      const m = getMeta();
      const meta = { name: String(m.name || '').slice(0, 255), mime: String(m.mime), size: enc.size, added: Number.isFinite(m.added) ? m.added : Date.now() };
      const rot = displayRotation(m);
      if (rot) meta.rot = rot;
      await vc.encryptBytes(this.getKey, id, 'meta', Buffer.from(JSON.stringify(meta), 'utf8'), metaFile);
      alive();
      return id;
    } catch (e) {
      await this.discard(id);
      throw e;
    }
  }

  async discard(id) {
    for (const k of ['meta', 'bin', 'thm']) await fsp.rm(this.file(id, k), { force: true }).catch(() => {});
    await fsp.rm(this.file(id, 'bin') + '.tmp', { force: true }).catch(() => {});
  }

  /**
   * Starts a camera recording that is encrypted as it arrives. Returns { id, push(buf), finish(fallbackMs), abort(), settled }.
   * Pieces must be pushed in order. The item becomes visible only when finish() completes; abort(), a lock, a wipe
   * or any error discards everything written so far. A WebM's duration is filled in at the end (see webm.js); an
   * MP4 (MediaRecorder writes fragmented MP4: ftyp, moov, then moof+mdat pairs that each carry their own timing)
   * is stored as it arrives except that the moov's partial durations are zeroed (see mp4.js).
   */
  beginRecording({ mime, name }) {
    this.requireKey();
    if (mime !== 'video/webm' && mime !== 'video/mp4') throw new VaultError('BAD_TYPE', 'unsupported recording type');
    const gen = this.gen;
    const alive = () => { if (this.gen !== gen || !this.key) throw new VaultError('LOCKED', 'vault was locked'); };
    const id = crypto.randomUUID();
    const bin = this.file(id, 'bin');
    const pipe = new Pipe();
    const webm = mime === 'video/webm';
    const fixer = webm ? new WebmFixer() : new Mp4Fixer();
    const started = Date.now();
    let state = 'open';
    let finishing = null;
    let resolveSettled;
    const writing = vc.encryptStream(this.getKey, id, 'bin', pipe, bin);
    writing.catch(e => pipe.fail(e)); // e.g. disk full: later pushes fail instead of waiting for space forever
    const rec = {
      id,
      settled: new Promise(r => { resolveSettled = r; }),
      push: async buf => {
        if (state !== 'open') throw new VaultError('CLOSED', 'recording is not running');
        alive();
        if (!(buf instanceof Uint8Array) || buf.length > MAX_RECORD_PIECE) throw new VaultError('BAD_ARGS', 'bad recording data');
        const out = fixer.push(Buffer.from(buf));
        if (out.length) await pipe.push(out);
      },
      finish: fallbackMs => {
        if (state !== 'open') return Promise.reject(new VaultError('CLOSED', 'recording is not running'));
        state = 'finishing';
        finishing = (async () => {
          try {
            const rest = fixer.end();
            if (rest.length) pipe.push(rest).catch(() => {});
            pipe.end();
            const enc = await writing;
            alive();
            const off = webm ? fixer.durationOffset : null;
            const ms = Number.isFinite(fallbackMs) ? fallbackMs : Date.now() - started;
            const d = off !== null && off + 8 <= Math.min(enc.size, CHUNK) ? fixer.duration(ms) : null;
            if (d) {
              const b = Buffer.alloc(8);
              b.writeDoubleBE(d);
              await vc.patchChunk(this.getKey, id, 'bin', bin, 0, off, b);
              alive();
            }
            const check = await vc.verifyFile(this.getKey, id, 'bin', bin, () => alive());
            if (check.size !== enc.size || (!d && check.sha256 !== enc.sha256)) throw new VaultError('VERIFY', 'verification failed');
            alive();
            const meta = { name: String(name).slice(0, 255), mime, size: enc.size, added: Date.now() };
            await vc.encryptBytes(this.getKey, id, 'meta', Buffer.from(JSON.stringify(meta), 'utf8'), this.file(id, 'meta'));
            alive();
            return { id, size: enc.size, durationKnown: webm ? !!d : true };
          } catch (e) {
            await this.discard(id);
            throw e;
          } finally {
            state = 'done';
            this.recordings.delete(rec);
            resolveSettled();
          }
        })();
        return finishing;
      },
      abort: async () => {
        if (state === 'done') return;
        if (state === 'finishing') { pipe.fail(new VaultError('CANCELLED', 'recording discarded')); await finishing.catch(() => {}); return; }
        state = 'aborting';
        pipe.fail(new VaultError('CANCELLED', 'recording discarded'));
        await writing.catch(() => {});
        await this.discard(id);
        state = 'done';
        this.recordings.delete(rec);
        resolveSettled();
      },
    };
    this.recordings.add(rec);
    return rec;
  }

  /** bytes: JPEG thumbnail made by the renderer, or null = "this item cannot be previewed". */
  async setThumb(id, bytes) {
    this.requireKey();
    checkId(id);
    if (!fs.existsSync(this.file(id, 'meta'))) throw new VaultError('NOT_FOUND', 'no such item');
    let data = Buffer.alloc(0);
    if (bytes !== null) {
      if (!(bytes instanceof Uint8Array) || bytes.length < 4 || bytes.length > MAX_THUMB) throw new VaultError('BAD_THUMB', 'bad thumbnail');
      data = Buffer.from(bytes);
      if (data[0] !== 0xff || data[1] !== 0xd8 || data[2] !== 0xff) throw new VaultError('BAD_THUMB', 'bad thumbnail');
    }
    const gen = this.gen;
    await vc.encryptBytes(this.getKey, id, 'thm', data, this.file(id, 'thm'));
    if (this.gen !== gen) throw new VaultError('LOCKED', 'vault is locked');
  }

  thumb(id) { return vc.decryptAll(this.getKey, checkId(id), 'thm', this.file(id, 'thm'), MAX_THUMB); }
  openMedia(id) { return vc.Reader.open(this.getKey, checkId(id), 'bin', this.file(id, 'bin')); }

  async remove(id) {
    this.requireKey();
    checkId(id);
    // meta first: the item disappears from the list even if the rest fails.
    for (const k of ['meta', 'bin', 'thm']) await fsp.rm(this.file(id, k), { force: true });
  }

  /**
   * Panic wipe: destroy the key file first (everything else becomes unreadable), then all files.
   * Throws WIPE_INCOMPLETE if something could not be deleted (the key file is gone regardless whenever
   * it could be removed; leftovers are removed by init() on the next start).
   */
  async wipe() {
    this.lock();
    try {
      const st = await fsp.stat(this.keyPath);
      await destroyFile(this.keyPath, st);
    } catch {
      await fsp.rm(this.keyPath, { force: true }).catch(() => {});
    }
    let clean = true;
    try {
      await fsp.rm(this.root, { recursive: true, force: true, maxRetries: 3 });
    } catch {
      clean = await sweep(this.root); // one stubborn file must not keep all the others on disk
    }
    fs.mkdirSync(this.items, { recursive: true, mode: 0o700 });
    if (!clean || this.exists) {
      throw new VaultError('WIPE_INCOMPLETE', this.exists
        ? 'The key file could not be deleted. Close other programs, restart the app and wipe again.'
        : 'The key was destroyed, but some encrypted files could not be deleted. Restart the app to finish removing them.');
    }
  }
}

/** In-order byte queue between an IPC producer and encryptStream, with back-pressure. */
class Pipe {
  constructor(limit = 8 * CHUNK) {
    this.q = [];
    this.bytes = 0;
    this.limit = limit;
    this.ended = false;
    this.err = null;
    this.wake = null;
    this.space = [];
  }
  push(b) {
    if (this.err) return Promise.reject(this.err);
    this.q.push(b);
    this.bytes += b.length;
    this.signal();
    if (this.bytes <= this.limit) return Promise.resolve();
    return new Promise(r => this.space.push(r));
  }
  end() { this.ended = true; this.signal(); }
  fail(e) {
    if (!this.err) this.err = e;
    for (const b of this.q) b.fill(0);
    this.q = [];
    this.bytes = 0;
    this.signal();
    for (const r of this.space.splice(0)) r();
  }
  signal() { const w = this.wake; this.wake = null; if (w) w(); }
  async *[Symbol.asyncIterator]() {
    for (;;) {
      if (this.err) throw this.err;
      if (this.q.length) {
        const b = this.q.shift();
        this.bytes -= b.length;
        if (this.bytes <= this.limit) for (const r of this.space.splice(0)) r();
        yield b;
        continue;
      }
      if (this.ended) return;
      await new Promise(r => { this.wake = r; });
    }
  }
}

/** Deletes every file under dir one by one; returns true when nothing is left. */
async function sweep(dir) {
  let clean = true;
  let entries = [];
  try { entries = await fsp.readdir(dir, { withFileTypes: true }); } catch (e) { return e.code === 'ENOENT'; }
  for (const e of entries) {
    const p = path.join(dir, e.name);
    try {
      if (e.isDirectory()) { if (!(await sweep(p))) clean = false; else await fsp.rmdir(p).catch(() => {}); }
      else await fsp.unlink(p);
    } catch (err) {
      if (err.code !== 'ENOENT') clean = false;
    }
  }
  return clean;
}

async function overwrite(fh, size, onProgress = () => {}) {
  const block = Buffer.alloc(Math.min(CHUNK, Math.max(1, size)));
  for (let off = 0; off < size; off += block.length) {
    crypto.randomFillSync(block);
    const n = Math.min(block.length, size - off);
    let w = 0;
    while (w < n) w += (await fh.write(block, w, n - w, off + w)).bytesWritten;
    onProgress(off + n, size);
  }
  await fh.sync();
}

/**
 * Best effort: overwrite in place with random bytes, flush, then unlink (never the Recycle Bin).
 * SSD wear-levelling, journaling/copy-on-write file systems, shadow copies and cloud-sync clients
 * can still hold older copies; nothing an application does can rule that out.
 */
async function destroyFile(p, st) {
  const fh = await fsp.open(p, 'r+');
  try {
    await overwrite(fh, Number(st.size));
  } finally {
    await fh.close();
  }
  await fsp.unlink(p);
}

/**
 * Destroys an imported original, but only if it is provably the file whose complete content is in the vault:
 *  - `src` is the handle the import read from, `st` its stat taken before reading, `enc` what was encrypted;
 *  - size and modification time must be unchanged and equal to what was encrypted (a file still being
 *    written, downloaded or synced fails here and is kept);
 *  - the path must still point at that very file (device + file id), not at a link or a swapped-in file;
 *  - the content is re-read through the same handle and must hash to what was encrypted.
 * Any doubt => throws with code CHANGED and the original stays untouched.
 */
async function destroyOriginal(src, real, st, enc, onProgress = () => {}) {
  const changed = () => Object.assign(new Error('source changed during import'), { code: 'CHANGED' });
  const sameFile = (a, b) => a.dev === b.dev && a.ino === b.ino;
  const unchanged = s => s.isFile() && sameFile(s, st) && s.size === st.size && s.mtimeNs === st.mtimeNs;
  const big = { bigint: true };
  if (st.size !== BigInt(enc.size)) throw changed();
  if (!unchanged(await src.stat(big)) || !unchanged(await fsp.lstat(real, big))) throw changed();

  const hash = crypto.createHash('sha256');
  const buf = Buffer.allocUnsafe(CHUNK);
  let pos = 0;
  for (;;) {
    const { bytesRead } = await src.read(buf, 0, CHUNK, pos);
    if (bytesRead === 0) break;
    hash.update(buf.subarray(0, bytesRead));
    pos += bytesRead;
    if (pos > enc.size) throw changed();
  }
  buf.fill(0);
  if (pos !== enc.size || hash.digest('hex') !== enc.sha256) throw changed();
  if (!unchanged(await src.stat(big))) throw changed();

  // Write access is requested only now: a read-only original fails removal, never the import.
  const w = await fsp.open(real, 'r+');
  try {
    if (!unchanged(await w.stat(big))) throw changed(); // the path was not swapped before this open
    await overwrite(w, enc.size, onProgress);
  } finally {
    await w.close();
  }
  await src.close();
  if (!sameFile(await fsp.lstat(real, big), st)) throw changed();
  await fsp.unlink(real);
}

/** Short, honest reason for a failed import (never a path). */
function importFailReason(err) {
  if (err instanceof VaultError) return err.message;
  switch (err && err.code) {
    case 'ENOSPC': case 'EDQUOT': return 'not enough disk space for the vault';
    case 'ENOENT': return 'file not found';
    case 'EACCES': case 'EPERM': case 'EBUSY': case 'ETXTBSY': return 'file is in use or access was denied';
    case 'EISDIR': return 'not a regular file';
    default: return 'could not be read or stored';
  }
}

module.exports = { Vault, Pipe, TYPES, IMAGE_EXTS, VIDEO_EXTS, checkId, destroyFile, destroyOriginal, importFailReason };
