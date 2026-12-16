'use strict';
// Crypto + on-disk format. Pure Node (no Electron) so it can be unit-tested on its own.
//
// Media file:  "PVD1" | record*            record = nonce(12) | ciphertext(<= 1 MiB) | tag(16)
// Every record is AES-256-GCM with AAD = "PVD1" | id | 0 | kind | 0 | chunkIndex(u64 BE) | lastFlag,
// so chunks cannot be swapped, reordered, truncated, extended or moved between items/kinds.
const crypto = require('node:crypto');
const fs = require('node:fs');
const fsp = fs.promises;
const path = require('node:path');

const CHUNK = 1 << 20;
const IV = 12;
const TAG = 16;
const REC = IV + CHUNK + TAG;
const MAGIC = Buffer.from('PVD1');
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const KINDS = new Set(['bin', 'thm', 'meta', 'idk']); // idk: sharing identity keys + contacts
const SCRYPT = { N: 1 << 17, r: 8, p: 1 };
const MIN_PASSWORD = 10;
const MAX_PASSWORD = 1024;

class VaultError extends Error {
  constructor(code, message) { super(message || code); this.code = code; }
}

// key may be a Buffer or a function returning the live key. The function form is called
// synchronously right before each cipher is created, so a key zeroed by lock() is never used.
function liveKey(key) {
  const k = typeof key === 'function' ? key() : key;
  if (!Buffer.isBuffer(k) || k.length !== 32) throw new VaultError('LOCKED', 'vault is locked');
  return k;
}

function aad(id, kind, index, last) {
  if (!UUID_RE.test(id)) throw new VaultError('BAD_ID', 'invalid item id');
  if (!KINDS.has(kind)) throw new VaultError('BAD_KIND', 'invalid kind');
  const head = Buffer.from(`PVD1${id}\0${kind}\0`, 'latin1');
  const tail = Buffer.alloc(9);
  tail.writeBigUInt64BE(BigInt(index), 0);
  tail[8] = last ? 1 : 0;
  return Buffer.concat([head, tail]);
}

function sealChunk(key, id, kind, index, last, plain) {
  const nonce = crypto.randomBytes(IV);
  const c = crypto.createCipheriv('aes-256-gcm', liveKey(key), nonce);
  c.setAAD(aad(id, kind, index, last));
  return Buffer.concat([nonce, c.update(plain), c.final(), c.getAuthTag()]);
}

function openChunk(key, id, kind, index, last, rec) {
  if (rec.length < IV + TAG || rec.length > REC) throw new VaultError('CORRUPT', 'bad record size');
  const d = crypto.createDecipheriv('aes-256-gcm', liveKey(key), rec.subarray(0, IV));
  d.setAAD(aad(id, kind, index, last));
  d.setAuthTag(rec.subarray(rec.length - TAG));
  try {
    return Buffer.concat([d.update(rec.subarray(IV, rec.length - TAG)), d.final()]);
  } catch {
    throw new VaultError('CORRUPT', 'authentication failed');
  }
}

async function writeAll(fh, buf) {
  let off = 0;
  while (off < buf.length) off += (await fh.write(buf, off, buf.length - off)).bytesWritten;
}

/**
 * Streams `source` (async iterable of Buffers) into `outPath`, encrypted.
 * Written to a temp name, fsynced, then renamed. Returns plaintext { size, sha256 }.
 */
async function encryptStream(key, id, kind, source, outPath) {
  aad(id, kind, 0, true); // validate id/kind before touching disk
  const tmp = outPath + '.tmp';
  const hash = crypto.createHash('sha256');
  let size = 0;
  let index = 0;
  let pending = Buffer.alloc(0);
  const fh = await fsp.open(tmp, 'wx', 0o600);
  try {
    await writeAll(fh, MAGIC);
    for await (const part of source) {
      const b = Buffer.isBuffer(part) ? part : Buffer.from(part);
      hash.update(b);
      size += b.length;
      pending = pending.length ? Buffer.concat([pending, b]) : b;
      // Keep at least one byte back: the final chunk must carry the last flag.
      while (pending.length > CHUNK) {
        await writeAll(fh, sealChunk(key, id, kind, index++, false, pending.subarray(0, CHUNK)));
        pending = pending.subarray(CHUNK);
      }
    }
    await writeAll(fh, sealChunk(key, id, kind, index, true, pending));
    await fh.sync();
  } catch (e) {
    await fh.close().catch(() => {});
    await fsp.rm(tmp, { force: true });
    throw e;
  }
  await fh.close();
  await fsp.rename(tmp, outPath);
  return { size, sha256: hash.digest('hex') };
}

function encryptBytes(key, id, kind, data, outPath) {
  return encryptStream(key, id, kind, [Buffer.from(data)], outPath);
}

/** Works out plaintext size and chunk count from an encrypted file length; rejects impossible lengths. */
function layout(fileLen) {
  const body = fileLen - MAGIC.length;
  if (!Number.isSafeInteger(body) || body < IV + TAG) throw new VaultError('CORRUPT', 'file too short');
  const chunkCount = Math.ceil(body / REC);
  const lastRec = body - (chunkCount - 1) * REC;
  if (lastRec < IV + TAG) throw new VaultError('CORRUPT', 'bad length');
  // Only a completely empty file may end in an empty chunk.
  if (chunkCount > 1 && lastRec === IV + TAG) throw new VaultError('CORRUPT', 'bad length');
  return { chunkCount, size: (chunkCount - 1) * CHUNK + (lastRec - IV - TAG) };
}

/** Random-access decrypting reader (used for Range requests / video seeking). */
class Reader {
  static async open(key, id, kind, filePath) {
    aad(id, kind, 0, true);
    const fh = await fsp.open(filePath, 'r');
    try {
      const st = await fh.stat();
      const m = Buffer.alloc(MAGIC.length);
      const { bytesRead } = await fh.read(m, 0, m.length, 0);
      if (bytesRead !== m.length || !m.equals(MAGIC)) throw new VaultError('CORRUPT', 'not a vault file');
      const r = new Reader();
      Object.assign(r, layout(st.size), { key, id, kind, fh, fileLen: st.size, cacheIndex: -1, cache: null });
      return r;
    } catch (e) {
      await fh.close().catch(() => {});
      throw e;
    }
  }

  async chunk(i) {
    if (!Number.isInteger(i) || i < 0 || i >= this.chunkCount) throw new VaultError('RANGE', 'chunk out of range');
    if (i === this.cacheIndex) return this.cache;
    const off = MAGIC.length + i * REC;
    const len = Math.min(REC, this.fileLen - off);
    const rec = Buffer.alloc(len);
    let got = 0;
    while (got < len) {
      const { bytesRead } = await this.fh.read(rec, got, len - got, off + got);
      if (bytesRead === 0) throw new VaultError('CORRUPT', 'file truncated');
      got += bytesRead;
    }
    const plain = openChunk(this.key, this.id, this.kind, i, i === this.chunkCount - 1, rec);
    const want = i === this.chunkCount - 1 ? this.size - i * CHUNK : CHUNK;
    if (plain.length !== want) throw new VaultError('CORRUPT', 'bad chunk size');
    if (this.cache) this.cache.fill(0);
    this.cache = plain;
    this.cacheIndex = i;
    return plain;
  }

  /** Returns up to `len` plaintext bytes starting at `pos` (fewer only at end of file). */
  async read(pos, len) {
    if (!Number.isSafeInteger(pos) || !Number.isSafeInteger(len) || pos < 0 || len < 0) {
      throw new VaultError('RANGE', 'bad range');
    }
    const end = Math.min(this.size, pos + len);
    if (pos >= end) return Buffer.alloc(0);
    const out = Buffer.alloc(end - pos);
    let p = pos;
    while (p < end) {
      const data = await this.chunk(Math.floor(p / CHUNK));
      const within = p % CHUNK;
      const n = Math.min(end - p, data.length - within);
      data.copy(out, p - pos, within, within + n);
      p += n;
    }
    return out;
  }

  async close() {
    if (this.cache) this.cache.fill(0);
    this.cache = null;
    this.cacheIndex = -1;
    const fh = this.fh;
    this.fh = null;
    if (fh) await fh.close().catch(() => {});
  }
}

async function decryptAll(key, id, kind, filePath, maxSize = 64 * CHUNK) {
  const r = await Reader.open(key, id, kind, filePath);
  try {
    if (r.size > maxSize) throw new VaultError('TOO_BIG', 'too large to load in memory');
    return await r.read(0, r.size);
  } finally {
    await r.close();
  }
}

/** Re-reads and authenticates every chunk; returns plaintext { size, sha256 }. onProgress(doneBytes, totalBytes). */
async function verifyFile(key, id, kind, filePath, onProgress = () => {}) {
  const r = await Reader.open(key, id, kind, filePath);
  try {
    const hash = crypto.createHash('sha256');
    let done = 0;
    for (let i = 0; i < r.chunkCount; i++) {
      const c = await r.chunk(i);
      hash.update(c);
      done += c.length;
      onProgress(done, r.size);
    }
    return { size: r.size, sha256: hash.digest('hex') };
  } finally {
    await r.close();
  }
}

/**
 * Rewrites bytes inside one plaintext chunk of an encrypted file in place: decrypt, change, re-seal under a
 * fresh nonce (same length), write back, flush. Used to fill in a recorded video's duration once it is known.
 */
async function patchChunk(key, id, kind, filePath, index, offset, bytes) {
  aad(id, kind, 0, true);
  const fh = await fsp.open(filePath, 'r+');
  try {
    const { chunkCount, size } = layout((await fh.stat()).size);
    if (!Number.isInteger(index) || index < 0 || index >= chunkCount) throw new VaultError('RANGE', 'chunk out of range');
    const plainLen = index === chunkCount - 1 ? size - index * CHUNK : CHUNK;
    if (!Number.isInteger(offset) || offset < 0 || offset + bytes.length > plainLen) throw new VaultError('RANGE', 'patch out of range');
    const pos = MAGIC.length + index * REC;
    const rec = Buffer.alloc(IV + plainLen + TAG);
    const { bytesRead } = await fh.read(rec, 0, rec.length, pos);
    if (bytesRead !== rec.length) throw new VaultError('CORRUPT', 'file truncated');
    const last = index === chunkCount - 1;
    const plain = openChunk(key, id, kind, index, last, rec);
    try {
      Buffer.from(bytes).copy(plain, offset);
      await writeAllAt(fh, sealChunk(key, id, kind, index, last, plain), pos);
    } finally {
      plain.fill(0);
    }
    await fh.sync();
  } finally {
    await fh.close();
  }
}

async function writeAllAt(fh, buf, pos) {
  let off = 0;
  while (off < buf.length) off += (await fh.write(buf, off, buf.length - off, pos + off)).bytesWritten;
}

// ---------- key file ----------

function checkPassword(password) {
  if (typeof password !== 'string') throw new VaultError('BAD_PASSWORD', 'password must be text');
  const n = [...password].length;
  if (n < MIN_PASSWORD) throw new VaultError('WEAK_PASSWORD', `password must be at least ${MIN_PASSWORD} characters`);
  if (n > MAX_PASSWORD) throw new VaultError('BAD_PASSWORD', 'password too long');
}

function deriveKek(password, salt, p) {
  const pw = Buffer.from(password.normalize('NFC'), 'utf8');
  return new Promise((resolve, reject) => {
    crypto.scrypt(pw, salt, 32, { N: p.N, r: p.r, p: p.p, maxmem: 256 * p.N * p.r + (1 << 20) }, (err, k) => {
      pw.fill(0);
      err ? reject(err) : resolve(k);
    });
  });
}

function wrapAad(kdf, layers) {
  return Buffer.from(`PVK1|scrypt|${kdf.N}|${kdf.r}|${kdf.p}|${kdf.salt}|${layers.join('+')}`, 'utf8');
}

/**
 * Creates a new random data key and its key-file object.
 * osLayer (optional): { encrypt(Buffer)->Buffer, decrypt(Buffer)->Buffer } backed by the OS user
 * account (DPAPI / Keychain / libsecret). When given, the password-wrapped key is wrapped again.
 */
async function createKeyFile(password, osLayer, params = SCRYPT) {
  checkPassword(password);
  const salt = crypto.randomBytes(32);
  const kdf = { N: params.N, r: params.r, p: params.p, salt: salt.toString('base64') };
  const layers = osLayer ? ['password', 'os'] : ['password'];
  const kek = await deriveKek(password, salt, kdf);
  const dataKey = crypto.randomBytes(32);
  try {
    const nonce = crypto.randomBytes(IV);
    const c = crypto.createCipheriv('aes-256-gcm', kek, nonce);
    c.setAAD(wrapAad(kdf, layers));
    let blob = Buffer.concat([nonce, c.update(dataKey), c.final(), c.getAuthTag()]);
    if (osLayer) blob = Buffer.from(osLayer.encrypt(blob));
    return { dataKey, keyFile: { v: 1, kdf: { name: 'scrypt', ...kdf }, layers, wrapped: blob.toString('base64') } };
  } finally {
    kek.fill(0);
  }
}

function parseKeyFile(obj) {
  const bad = () => new VaultError('BAD_KEYFILE', 'key file is damaged');
  if (!obj || typeof obj !== 'object' || obj.v !== 1) throw bad();
  const k = obj.kdf;
  if (!k || k.name !== 'scrypt' || typeof k.salt !== 'string' || typeof obj.wrapped !== 'string') throw bad();
  if (!Number.isInteger(k.N) || k.N < (1 << 15) || k.N > (1 << 20) || (k.N & (k.N - 1)) !== 0) throw bad();
  if (k.r !== 8 || k.p !== 1) throw bad();
  if (!Array.isArray(obj.layers)) throw bad();
  const layers = obj.layers.join('+');
  if (layers !== 'password' && layers !== 'password+os') throw bad();
  const salt = Buffer.from(k.salt, 'base64');
  if (salt.length !== 32) throw bad();
  return { kdf: { N: k.N, r: k.r, p: k.p, salt: k.salt }, salt, layers: obj.layers.slice(), wrapped: Buffer.from(obj.wrapped, 'base64') };
}

const OS_LAYER_MSG = 'The operating-system key layer could not be opened. This vault was created under another computer or ' +
  'user account, or the app data folder next to the vault (the "Local State" file on Windows) was deleted, reset or not restored.';

/** Returns the data key, or throws WRONG_PASSWORD / OS_LAYER / BAD_KEYFILE. */
async function openKeyFile(obj, password, osLayer) {
  const f = parseKeyFile(obj);
  if (typeof password !== 'string' || [...password].length > MAX_PASSWORD) throw new VaultError('WRONG_PASSWORD');
  let blob = f.wrapped;
  if (f.layers.includes('os')) {
    if (!osLayer) throw new VaultError('OS_LAYER', OS_LAYER_MSG);
    try {
      blob = Buffer.from(osLayer.decrypt(blob));
    } catch {
      throw new VaultError('OS_LAYER', OS_LAYER_MSG);
    }
  }
  if (blob.length !== IV + 32 + TAG) throw new VaultError('BAD_KEYFILE', 'key file is damaged');
  const kek = await deriveKek(password, f.salt, f.kdf);
  try {
    const d = crypto.createDecipheriv('aes-256-gcm', kek, blob.subarray(0, IV));
    d.setAAD(wrapAad(f.kdf, f.layers));
    d.setAuthTag(blob.subarray(blob.length - TAG));
    return Buffer.concat([d.update(blob.subarray(IV, blob.length - TAG)), d.final()]);
  } catch {
    throw new VaultError('WRONG_PASSWORD');
  } finally {
    kek.fill(0);
  }
}

/** temp + fsync + rename (+ best-effort directory fsync). */
async function writeFileAtomic(filePath, data) {
  const tmp = filePath + '.tmp';
  const fh = await fsp.open(tmp, 'w', 0o600);
  try {
    await writeAll(fh, Buffer.from(data));
    await fh.sync();
  } finally {
    await fh.close();
  }
  await fsp.rename(tmp, filePath);
  await syncDir(path.dirname(filePath));
}

/** Best effort: flush a directory entry change (rename/create) to disk. Not supported on Windows. */
async function syncDir(dir) {
  try {
    const dh = await fsp.open(dir, 'r');
    try { await dh.sync(); } finally { await dh.close(); }
  } catch { /* Windows cannot open a directory this way */ }
}

/**
 * Makes already-renamed files durable: re-open + fsync each one (FlushFileBuffers on Windows), then fsync
 * their directory. Used before an original is destroyed, so a power cut cannot lose both copies.
 * Throws if a file cannot be flushed.
 */
async function makeDurable(files) {
  const dirs = new Set();
  for (const f of files) {
    const fh = await fsp.open(f, 'r+');
    try { await fh.sync(); } finally { await fh.close(); }
    dirs.add(path.dirname(f));
  }
  for (const d of dirs) await syncDir(d);
}

module.exports = {
  CHUNK, IV, TAG, REC, MAGIC, UUID_RE, SCRYPT, MIN_PASSWORD, VaultError,
  encryptStream, encryptBytes, decryptAll, verifyFile, Reader, layout, patchChunk,
  checkPassword, createKeyFile, openKeyFile, parseKeyFile, writeFileAtomic, syncDir, makeDurable,
};
