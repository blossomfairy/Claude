'use strict';
// Vault-to-vault sharing format PVS1 / PVID1 (../private-vault-spec/SHARE_FORMAT.md), streaming.
// No Electron imports. Seal and open both work chunk by chunk: a package of any size is never held in
// memory, and opened media is handed to the caller (the vault's own encrypting writer), never to disk.
const crypto = require('node:crypto');
const { VaultError } = require('./vaultcrypto');

const CHUNK = 1 << 20;
const REC = 12 + CHUNK + 16;
const MAGIC = Buffer.from('PVS1');
const HEADER_LEN = 4 + 65 + 65 + 32 + 32;
const MAX_META = 65536;
const MAX_NAME = 64;
const ID_PREFIX = 'PVID1:';
// PKCS#8 DER for a raw P-256 key pair: prefix || d(32) || PUB_TAG || pub(65). Built from Buffers so private keys never
// become JWK strings (which could not be zeroed). The public key must be included: Electron's BoringSSL requires it.
const PKCS8_P256 = Buffer.from('308187020100301306072a8648ce3d020106082a8648ce3d030107046d306b0201010420', 'hex');
const PKCS8_PUB_TAG = Buffer.from('a144034200', 'hex');

const fail = (code, msg) => new VaultError(code, msg);
/** Section 4 step 6: only the JSON integers 0, 90, 180, 270 count; anything else is 0, never an error. */
const displayRotation = meta => { const r = meta && meta.rot; return r === 0 || r === 90 || r === 180 || r === 270 ? r : 0; };
const sha256 = (...parts) => { const h = crypto.createHash('sha256'); for (const p of parts) h.update(p); return h.digest(); };

/** Validates an uncompressed P-256 point (throws BAD_KEY) and returns a public KeyObject. */
function pubToKeyObject(pub65) {
  if (!Buffer.isBuffer(pub65) || pub65.length !== 65 || pub65[0] !== 4) throw fail('BAD_KEY', 'bad public key');
  try {
    return crypto.createPublicKey({
      key: { kty: 'EC', crv: 'P-256', x: pub65.subarray(1, 33).toString('base64url'), y: pub65.subarray(33).toString('base64url') },
      format: 'jwk',
    });
  } catch {
    throw fail('BAD_KEY', 'bad public key');
  }
}
function privToKeyObject(d32, pub65) {
  const der = Buffer.concat([PKCS8_P256, d32, PKCS8_PUB_TAG, pub65]);
  try { return crypto.createPrivateKey({ key: der, format: 'der', type: 'pkcs8' }); } finally { der.fill(0); }
}
const pad32 = b => (b.length === 32 ? b : Buffer.concat([Buffer.alloc(32 - b.length), b]));
function newKeyPair() {
  const e = crypto.createECDH('prime256v1');
  e.generateKeys();
  return { priv: pad32(e.getPrivateKey()), pub: e.getPublicKey() };
}
function ecdh(d32, peerPub65) {
  pubToKeyObject(peerPub65); // point must be on the curve
  const e = crypto.createECDH('prime256v1');
  e.setPrivateKey(d32);
  return pad32(e.computeSecret(peerPub65));
}

// ---------- identity (section 1) ----------

function encodeIdentity(agreePub, signPub, name) {
  const n = Buffer.from(String(name), 'utf8');
  if (n.length > MAX_NAME) throw fail('BAD_NAME', 'name too long');
  pubToKeyObject(agreePub); pubToKeyObject(signPub);
  return ID_PREFIX + Buffer.concat([agreePub, signPub, Buffer.from([n.length]), n]).toString('base64url');
}
function decodeIdentity(s) {
  const bad = () => fail('BAD_IDENTITY', 'not a valid vault code');
  if (typeof s !== 'string' || s.length > 400 || !s.startsWith(ID_PREFIX) || !/^[A-Za-z0-9_-]+$/.test(s.slice(ID_PREFIX.length))) throw bad();
  const b = Buffer.from(s.slice(ID_PREFIX.length), 'base64url');
  if (b.length < 131 || b[130] > MAX_NAME || b.length !== 131 + b[130]) throw bad();
  // Canonical encoding only: base64url text that does not round-trip (stray low bits) is not accepted.
  if (b.toString('base64url') !== s.slice(ID_PREFIX.length)) throw bad();
  const agreePub = Buffer.from(b.subarray(0, 65)), signPub = Buffer.from(b.subarray(65, 130));
  try { pubToKeyObject(agreePub); pubToKeyObject(signPub); } catch { throw bad(); }
  return { agreePub, signPub, name: b.subarray(131).toString('utf8') };
}

// ---------- safety code (section 2) ----------

function safetyCode(idA, idB) {
  const [lo, hi] = Buffer.compare(idA, idB) <= 0 ? [idA, idB] : [idB, idA];
  const d = sha256(Buffer.from('PVSAFETY1'), lo, hi);
  const g = [];
  for (let i = 0; i < 6; i++) g.push(String(d.readUInt32BE(4 * i) % 100000).padStart(5, '0'));
  return g.join(' ');
}

// ---------- package (section 3) ----------

function aad(i, last) {
  const b = Buffer.alloc(13);
  MAGIC.copy(b);
  b.writeBigUInt64BE(BigInt(i), 4);
  b[12] = last ? 1 : 0;
  return b;
}
function deriveKey(shared, salt, ephPub, recipAgreePub, senderSignPub) {
  const info = Buffer.concat([Buffer.from('PVS1-KEY'), ephPub, recipAgreePub, senderSignPub]);
  return Buffer.from(crypto.hkdfSync('sha256', shared, salt, info, 32));
}

/**
 * Seals one media item for one recipient, streaming.
 * senderSign {priv, pub}; recipientAgreePub 65 bytes; meta {mime, name, added, rot?} (rot only when non-zero);
 * source: async iterable of Buffers (the media bytes); write: async (Buffer) => void (ciphertext only).
 * opts.eph / opts.salt / opts.nonce(i) exist only to reproduce the spec's test vectors.
 */
async function sealStream({ senderSign, recipientAgreePub, meta, source, write, opts = {} }) {
  pubToKeyObject(recipientAgreePub);
  const mj = Buffer.from(JSON.stringify(meta), 'utf8');
  if (mj.length > MAX_META) throw fail('BAD_META', 'meta too long');
  const eph = opts.eph || newKeyPair();
  const salt = opts.salt || crypto.randomBytes(32);
  const recipFp = sha256(recipientAgreePub);
  const header = Buffer.concat([MAGIC, eph.pub, senderSign.pub, recipFp, salt]);
  let key = null;
  try {
    const sig = crypto.sign('sha256', Buffer.concat([Buffer.from('PVS1-SIG'), header]), privToKeyObject(senderSign.priv, senderSign.pub));
    const shared = ecdh(eph.priv, recipientAgreePub);
    key = deriveKey(shared, salt, eph.pub, recipientAgreePub, senderSign.pub);
    shared.fill(0);
    if (!opts.eph) eph.priv.fill(0); // the ephemeral private key is discarded before any body is written
    const sl = Buffer.alloc(2);
    sl.writeUInt16BE(sig.length);
    await write(Buffer.concat([header, sl, sig]));
    let index = 0;
    const emit = async (chunk, last) => {
      const nonce = opts.nonce ? opts.nonce(index) : crypto.randomBytes(12);
      const c = crypto.createCipheriv('aes-256-gcm', key, nonce);
      c.setAAD(aad(index, last));
      const out = Buffer.concat([nonce, c.update(chunk), c.final(), c.getAuthTag()]);
      index++;
      await write(out);
    };
    const ml = Buffer.alloc(4);
    ml.writeUInt32BE(mj.length);
    let pending = Buffer.concat([ml, mj]);
    for await (const part of source) {
      const b = Buffer.isBuffer(part) ? part : Buffer.from(part);
      pending = pending.length ? Buffer.concat([pending, b]) : b;
      // Keep data back until more arrives or the source ends: the final chunk (possibly full) carries the flag.
      while (pending.length > CHUNK) {
        await emit(pending.subarray(0, CHUNK), false);
        pending = pending.subarray(CHUNK);
      }
    }
    await emit(pending, true);
    return { chunks: index };
  } finally {
    if (!opts.eph) eph.priv.fill(0);
    if (key) key.fill(0);
  }
}

// ---------- readers (random access over a file handle or a buffer) ----------

function bufferReader(buf) {
  return { size: buf.length, read: async (pos, len) => buf.subarray(pos, Math.min(buf.length, pos + len)) };
}
function fileReader(fh, size) {
  return {
    size,
    async read(pos, len) {
      const out = Buffer.alloc(Math.max(0, Math.min(len, size - pos)));
      let got = 0;
      while (got < out.length) {
        const { bytesRead } = await fh.read(out, got, out.length - got, pos + got);
        if (bytesRead === 0) throw fail('CORRUPT', 'package file changed while reading');
        got += bytesRead;
      }
      return out;
    },
  };
}

// ---------- open (section 4) ----------

/**
 * Checks 1-4 of section 4, in order: structure, recipient, trusted sender, signature.
 * recipientAgree {priv, pub}; isTrustedSender(signPub65) -> boolean (confirmed contacts only).
 * Returns what openBody needs; nothing has been decrypted or stored yet.
 */
async function openHeader(reader, { recipientAgree, isTrustedSender }) {
  // 1. magic, length, sigLen
  if (reader.size < HEADER_LEN + 2) throw fail('NOT_PACKAGE', 'This is not a Private Vault share package.');
  const head = await reader.read(0, HEADER_LEN + 2);
  if (!head.subarray(0, 4).equals(MAGIC)) throw fail('NOT_PACKAGE', 'This is not a Private Vault share package.');
  const header = Buffer.from(head.subarray(0, HEADER_LEN));
  const ephPub = header.subarray(4, 69), senderSignPub = Buffer.from(header.subarray(69, 134));
  const recipFp = header.subarray(134, 166), salt = header.subarray(166, 198);
  const sigLen = head.readUInt16BE(HEADER_LEN);
  if (sigLen < 8 || sigLen > 80 || reader.size < HEADER_LEN + 2 + sigLen + 28) throw fail('CORRUPT', 'The package is damaged (malformed).');
  // 2. for this vault?
  if (!crypto.timingSafeEqual(sha256(recipientAgree.pub), recipFp)) throw fail('NOT_FOR_US', 'This package was made for a different vault.');
  // 3. sender must be a confirmed contact; never trusted automatically
  if (!isTrustedSender(senderSignPub)) throw fail('UNKNOWN_SENDER', 'The sender is not one of your confirmed contacts. Add them and compare the safety code first.');
  // 4. signature
  const sig = await reader.read(HEADER_LEN + 2, sigLen);
  let ok = false;
  try { ok = crypto.verify('sha256', Buffer.concat([Buffer.from('PVS1-SIG'), header]), pubToKeyObject(senderSignPub), sig); } catch { ok = false; }
  if (!ok) throw fail('BAD_SIGNATURE', 'The package signature is not valid: it was altered or not made by this contact.');
  const shared = ecdh(recipientAgree.priv, Buffer.from(ephPub));
  const key = deriveKey(shared, salt, ephPub, recipientAgree.pub, senderSignPub);
  shared.fill(0);
  const bodyStart = HEADER_LEN + 2 + sigLen;
  return { key, senderSignPub, bodyStart, bodyLen: reader.size - bodyStart };
}

/**
 * Checks 5-6: yields the media bytes chunk by chunk while every record is authenticated.
 * The meta (and with it the type check) is only judged after the last record authenticated, so the checks
 * fail in the spec's order. `out.meta` is set only when everything passed; a consumer must treat what it got
 * as void unless the generator finished without throwing. hdr.key is zeroed when the generator ends.
 */
async function* openBody(reader, hdr, out = {}) {
  const { key, bodyStart, bodyLen } = hdr;
  try {
    const n = Math.ceil(bodyLen / REC);
    const lastLen = bodyLen - (n - 1) * REC;
    if (n < 1 || lastLen < 28) throw fail('CORRUPT', 'The package is damaged (truncated).');
    let pre = Buffer.alloc(0);  // u32 metaLen || meta, collected from the first chunk(s)
    let metaLen = -1;
    let malformed = false;
    for (let i = 0; i < n; i++) {
      const last = i === n - 1;
      const rec = await reader.read(bodyStart + i * REC, last ? lastLen : REC);
      const d = crypto.createDecipheriv('aes-256-gcm', key, rec.subarray(0, 12));
      d.setAAD(aad(i, last));
      d.setAuthTag(rec.subarray(rec.length - 16));
      let pt;
      try {
        pt = Buffer.concat([d.update(rec.subarray(12, rec.length - 16)), d.final()]);
      } catch {
        throw fail('CORRUPT', 'The package is damaged or was tampered with.');
      }
      if (malformed) continue; // keep authenticating: a damaged record must still be reported first
      if (metaLen < 0 || pre.length < 4 + metaLen) {
        const need = metaLen < 0 ? 4 : 4 + metaLen;
        const take = Math.min(pt.length, need - pre.length);
        pre = Buffer.concat([pre, pt.subarray(0, take)]);
        pt = pt.subarray(take);
        if (metaLen < 0 && pre.length === 4) {
          metaLen = pre.readUInt32BE(0);
          if (metaLen > MAX_META) { malformed = true; continue; }
          const more = Math.min(pt.length, metaLen);
          pre = Buffer.concat([pre, pt.subarray(0, more)]);
          pt = pt.subarray(more);
        }
      }
      if (pt.length) yield pt;
    }
    if (malformed || metaLen < 0 || pre.length < 4 + metaLen) throw fail('CORRUPT', 'The package is damaged (malformed).');
    let meta;
    try { meta = JSON.parse(pre.subarray(4).toString('utf8')); } catch { meta = null; }
    if (!meta || typeof meta !== 'object' || Array.isArray(meta)) throw fail('CORRUPT', 'The package is damaged (malformed).');
    // 6. only photos and videos; the name is display-only
    if (typeof meta.mime !== 'string' || !/^(image|video)\//.test(meta.mime) || meta.mime.length > 100) {
      throw fail('UNSUPPORTED', 'The package does not contain a photo or video.');
    }
    out.meta = {
      mime: meta.mime,
      name: typeof meta.name === 'string' ? meta.name : '',
      added: Number.isFinite(meta.added) ? meta.added : 0,
      rot: displayRotation(meta),
    };
  } finally {
    key.fill(0);
  }
}

/** Whole-buffer convenience (tests / small data): returns { meta, media, senderSignPub }. */
async function openBuffer(file, opts) {
  const r = bufferReader(file);
  const hdr = await openHeader(r, opts);
  const out = {};
  const parts = [];
  for await (const p of openBody(r, hdr, out)) parts.push(p);
  return { meta: out.meta, media: Buffer.concat(parts), senderSignPub: hdr.senderSignPub };
}
async function sealBuffer({ media, ...rest }) {
  const parts = [];
  await sealStream({ ...rest, source: [media], write: async b => { parts.push(b); } });
  return Buffer.concat(parts);
}

module.exports = {
  CHUNK, REC, HEADER_LEN, MAX_NAME, displayRotation, pubToKeyObject, privToKeyObject, newKeyPair, ecdh, deriveKey,
  encodeIdentity, decodeIdentity, safetyCode, sealStream, openHeader, openBody, bufferReader, fileReader,
  openBuffer, sealBuffer,
};
