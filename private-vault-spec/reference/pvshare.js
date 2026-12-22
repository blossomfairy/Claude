'use strict'
// Reference implementation of SHARE_FORMAT.md (PVS1 / PVID1). Node >= 18, no dependencies.
const crypto = require('crypto')

const CHUNK = 1 << 20
const MAGIC = Buffer.from('PVS1')
const HEADER_LEN = 4 + 65 + 65 + 32 + 32

function pubToKeyObject(pub65) {
  if (!Buffer.isBuffer(pub65) || pub65.length !== 65 || pub65[0] !== 4) throw new Error('bad public key')
  return crypto.createPublicKey({
    key: { kty: 'EC', crv: 'P-256', x: pub65.subarray(1, 33).toString('base64url'), y: pub65.subarray(33).toString('base64url') },
    format: 'jwk',
  })
}
function privToKeyObject(d32, pub65) {
  return crypto.createPrivateKey({
    key: { kty: 'EC', crv: 'P-256', d: d32.toString('base64url'), x: pub65.subarray(1, 33).toString('base64url'), y: pub65.subarray(33).toString('base64url') },
    format: 'jwk',
  })
}
function newKeyPair() {
  const e = crypto.createECDH('prime256v1'); e.generateKeys()
  return { priv: e.getPrivateKey().length === 32 ? e.getPrivateKey() : Buffer.concat([Buffer.alloc(32 - e.getPrivateKey().length), e.getPrivateKey()]), pub: e.getPublicKey() }
}
function ecdh(d32, peerPub65) {
  pubToKeyObject(peerPub65) // validates the point is on the curve
  const e = crypto.createECDH('prime256v1'); e.setPrivateKey(d32)
  const s = e.computeSecret(peerPub65)
  return s.length === 32 ? s : Buffer.concat([Buffer.alloc(32 - s.length), s])
}

function encodeIdentity(agreePub, signPub, name) {
  const n = Buffer.from(name, 'utf8')
  if (n.length > 64) throw new Error('name too long')
  return 'PVID1:' + Buffer.concat([agreePub, signPub, Buffer.from([n.length]), n]).toString('base64url')
}
function decodeIdentity(s) {
  if (typeof s !== 'string' || !s.startsWith('PVID1:') || !/^[A-Za-z0-9_-]+$/.test(s.slice(6))) throw new Error('bad identity')
  const b = Buffer.from(s.slice(6), 'base64url')
  if (b.length < 131 || b[130] > 64 || b.length !== 131 + b[130]) throw new Error('bad identity')
  const agreePub = b.subarray(0, 65), signPub = b.subarray(65, 130)
  pubToKeyObject(agreePub); pubToKeyObject(signPub)
  return { agreePub, signPub, name: b.subarray(131).toString('utf8') }
}
function safetyCode(idA, idB) {
  const [lo, hi] = Buffer.compare(idA, idB) <= 0 ? [idA, idB] : [idB, idA]
  const d = crypto.createHash('sha256').update('PVSAFETY1').update(lo).update(hi).digest()
  const g = []
  for (let i = 0; i < 6; i++) g.push(String(d.readUInt32BE(4 * i) % 100000).padStart(5, '0'))
  return g.join(' ')
}

function aad(i, last) {
  const b = Buffer.alloc(13); MAGIC.copy(b); b.writeBigUInt64BE(BigInt(i), 4); b[12] = last ? 1 : 0
  return b
}
function deriveKey(shared, salt, ephPub, recipAgreePub, senderSignPub) {
  const info = Buffer.concat([Buffer.from('PVS1-KEY'), ephPub, recipAgreePub, senderSignPub])
  return Buffer.from(crypto.hkdfSync('sha256', shared, salt, info, 32))
}

// opts.eph / opts.salt / opts.nonce(i) exist only so test vectors can be reproduced.
function displayRotation(meta) {
  const r = meta && meta.rot
  return r === 0 || r === 90 || r === 180 || r === 270 ? r : 0
}

function seal({ senderSign, recipientAgreePub, meta, media, opts = {} }) {
  const eph = opts.eph || newKeyPair()
  const salt = opts.salt || crypto.randomBytes(32)
  const recipFp = crypto.createHash('sha256').update(recipientAgreePub).digest()
  const header = Buffer.concat([MAGIC, eph.pub, senderSign.pub, recipFp, salt])
  const sig = crypto.sign('sha256', Buffer.concat([Buffer.from('PVS1-SIG'), header]), privToKeyObject(senderSign.priv, senderSign.pub))
  const key = deriveKey(ecdh(eph.priv, recipientAgreePub), salt, eph.pub, recipientAgreePub, senderSign.pub)
  const mj = Buffer.from(JSON.stringify(meta), 'utf8')
  if (mj.length > 65536) throw new Error('meta too long')
  const ml = Buffer.alloc(4); ml.writeUInt32BE(mj.length)
  const pt = Buffer.concat([ml, mj, media])
  const sl = Buffer.alloc(2); sl.writeUInt16BE(sig.length)
  const out = [header, sl, sig]
  const n = Math.max(1, Math.ceil(pt.length / CHUNK))
  for (let i = 0; i < n; i++) {
    const nonce = opts.nonce ? opts.nonce(i) : crypto.randomBytes(12)
    const c = crypto.createCipheriv('aes-256-gcm', key, nonce)
    c.setAAD(aad(i, i === n - 1))
    out.push(nonce, c.update(pt.subarray(i * CHUNK, (i + 1) * CHUNK)), c.final(), c.getAuthTag())
  }
  return Buffer.concat(out)
}

// isTrustedSender(signPub65) -> boolean : the caller's confirmed-contact lookup.
function open({ file, recipientAgree, isTrustedSender }) {
  if (file.length < HEADER_LEN + 2 || !file.subarray(0, 4).equals(MAGIC)) throw new Error('not a PVS1 package')
  const header = file.subarray(0, HEADER_LEN)
  const ephPub = header.subarray(4, 69), senderSignPub = header.subarray(69, 134)
  const recipFp = header.subarray(134, 166), salt = header.subarray(166, 198)
  const sigLen = file.readUInt16BE(HEADER_LEN)
  if (sigLen < 8 || sigLen > 80 || file.length < HEADER_LEN + 2 + sigLen + 28) throw new Error('malformed package')
  if (!crypto.createHash('sha256').update(recipientAgree.pub).digest().equals(recipFp)) throw new Error('not for this vault')
  if (!isTrustedSender(Buffer.from(senderSignPub))) throw new Error('unknown sender')
  const sig = file.subarray(HEADER_LEN + 2, HEADER_LEN + 2 + sigLen)
  if (!crypto.verify('sha256', Buffer.concat([Buffer.from('PVS1-SIG'), header]), pubToKeyObject(senderSignPub), sig)) throw new Error('bad signature')
  const key = deriveKey(ecdh(recipientAgree.priv, ephPub), salt, ephPub, recipientAgree.pub, senderSignPub)
  const body = file.subarray(HEADER_LEN + 2 + sigLen)
  const REC = 12 + CHUNK + 16
  const parts = []
  for (let off = 0, i = 0; off < body.length; off += REC, i++) {
    const rec = body.subarray(off, Math.min(off + REC, body.length))
    if (rec.length < 28) throw new Error('truncated package')
    const last = off + REC >= body.length
    const d = crypto.createDecipheriv('aes-256-gcm', key, rec.subarray(0, 12))
    d.setAAD(aad(i, last)); d.setAuthTag(rec.subarray(rec.length - 16))
    parts.push(d.update(rec.subarray(12, rec.length - 16)), d.final())
  }
  const pt = Buffer.concat(parts)
  if (pt.length < 4) throw new Error('malformed package')
  const ml = pt.readUInt32BE(0)
  if (ml > 65536 || pt.length < 4 + ml) throw new Error('malformed package')
  const meta = JSON.parse(pt.subarray(4, 4 + ml).toString('utf8'))
  if (typeof meta.mime !== 'string' || !/^(image|video)\//.test(meta.mime)) throw new Error('unsupported type')
  return { meta, media: pt.subarray(4 + ml), senderSignPub: Buffer.from(senderSignPub) }
}

module.exports = { displayRotation, CHUNK, HEADER_LEN, newKeyPair, privToKeyObject, pubToKeyObject, ecdh, encodeIdentity, decodeIdentity, safetyCode, seal, open }
