'use strict'
// Regenerates ../vectors/vectors.json. Keys, salts and nonces are fixed so output is reproducible
// (except the ECDSA signature bytes, which are randomized but always verify).
const fs = require('fs'), path = require('path'), crypto = require('crypto')
const P = require('./pvshare')

function fixedPair(seed) {
  const d = crypto.createHash('sha256').update('pv-vector-key:' + seed).digest()
  const e = crypto.createECDH('prime256v1'); e.setPrivateKey(d)
  const pub = e.getPublicKey()
  return { priv: d, pub, pkcs8: P.privToKeyObject(d, pub).export({ format: 'der', type: 'pkcs8' }) }
}
const hex = b => b.toString('hex'), b64 = b => b.toString('base64')
const kp = k => ({ privHex: hex(k.priv), pubHex: hex(k.pub), pkcs8B64: b64(k.pkcs8) })

const alice = { agree: fixedPair('alice-agree'), sign: fixedPair('alice-sign'), name: 'Alice phone' }
const bob = { agree: fixedPair('bob-agree'), sign: fixedPair('bob-sign'), name: 'Bob PC' }
const mallory = { agree: fixedPair('mallory-agree'), sign: fixedPair('mallory-sign'), name: 'M' }
const id = v => Buffer.concat([v.agree.pub, v.sign.pub])
const opts = n => ({ eph: fixedPair('eph-' + n), salt: crypto.createHash('sha256').update('salt-' + n).digest(),
  nonce: i => crypto.createHash('sha256').update(`nonce-${n}-${i}`).digest().subarray(0, 12) })

const media = Buffer.from('\x89PNG\r\n\x1a\n-private-vault-test-vector-media-', 'latin1')
const meta = { mime: 'image/png', name: 'holiday été.png', added: 1797379200000 }
const pkg = P.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media, opts: opts('a') })
const pkgEmpty = P.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub,
  meta: { mime: 'video/mp4', name: '', added: 0 }, media: Buffer.alloc(0), opts: opts('b') })
const tampered = Buffer.from(pkg); tampered[tampered.length - 20] ^= 1
const badSig = Buffer.from(pkg); badSig[P.HEADER_LEN + 2 + 10] ^= 1
const metaRot = { mime: 'video/mp2t', name: 'portrait.ts', added: 1765000000000, rot: 90 }
const pkgRot = P.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta: metaRot, media, opts: opts('f') })
const metaBadRot = { mime: 'image/jpeg', name: 'odd.jpg', added: 1765000000000, rot: 45 }
const pkgBadRot = P.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta: metaBadRot, media, opts: opts('g') })
const metaStrRot = { mime: 'image/jpeg', name: 'str.jpg', added: 1765000000000, rot: '90' }
const pkgStrRot = P.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta: metaStrRot, media, opts: opts('h') })
const truncated = pkg.subarray(0, pkg.length - 1)
const trailing = Buffer.concat([pkg, Buffer.from([0])])

const out = {
  note: 'See ../SHARE_FORMAT.md. Receiver in every package vector is bob; alice is the trusted sender.',
  keys: { alice: { agree: kp(alice.agree), sign: kp(alice.sign) }, bob: { agree: kp(bob.agree), sign: kp(bob.sign) },
    mallory: { agree: kp(mallory.agree), sign: kp(mallory.sign) } },
  identity: [
    { name: alice.name, string: P.encodeIdentity(alice.agree.pub, alice.sign.pub, alice.name), idHex: hex(id(alice)) },
    { name: bob.name, string: P.encodeIdentity(bob.agree.pub, bob.sign.pub, bob.name), idHex: hex(id(bob)) },
  ],
  identityInvalid: [
    'PVID2:' + P.encodeIdentity(alice.agree.pub, alice.sign.pub, 'x').slice(6),
    P.encodeIdentity(alice.agree.pub, alice.sign.pub, 'x') + 'AA',
    'PVID1:' + Buffer.concat([Buffer.alloc(65, 4), alice.sign.pub, Buffer.from([0])]).toString('base64url'),
    'PVID1:' + id(alice).toString('base64url'),
  ],
  safetyCode: [
    { a: 'alice', b: 'bob', code: P.safetyCode(id(alice), id(bob)) },
    { a: 'bob', b: 'alice', code: P.safetyCode(id(bob), id(alice)) },
    { a: 'alice', b: 'mallory', code: P.safetyCode(id(alice), id(mallory)) },
  ],
  kdf: (() => { const o = opts('a'); const shared = P.ecdh(bob.agree.priv, o.eph.pub)
    const info = Buffer.concat([Buffer.from('PVS1-KEY'), o.eph.pub, bob.agree.pub, alice.sign.pub])
    return { ephPubHex: hex(o.eph.pub), sharedHex: hex(shared), saltHex: hex(o.salt),
      keyHex: hex(Buffer.from(crypto.hkdfSync('sha256', shared, o.salt, info, 32))) } })(),
  packagesValid: [
    { name: 'small', fileB64: b64(pkg), meta, mediaHex: hex(media), rotation: 0 },
    { name: 'empty-media', fileB64: b64(pkgEmpty), meta: { mime: 'video/mp4', name: '', added: 0 }, mediaHex: '', rotation: 0 },
    { name: 'rotated-90', fileB64: b64(pkgRot), meta: metaRot, mediaHex: hex(media), rotation: 90 },
    { name: 'rot-invalid-number', fileB64: b64(pkgBadRot), meta: metaBadRot, mediaHex: hex(media), rotation: 0 },
    { name: 'rot-invalid-string', fileB64: b64(pkgStrRot), meta: metaStrRot, mediaHex: hex(media), rotation: 0 },
  ],
  packagesInvalid: [
    { name: 'tampered-ciphertext', fileB64: b64(tampered) },
    { name: 'bad-signature', fileB64: b64(badSig) },
    { name: 'truncated', fileB64: b64(truncated) },
    { name: 'trailing-byte', fileB64: b64(trailing) },
    { name: 'for-other-recipient', fileB64: b64(P.seal({ senderSign: alice.sign, recipientAgreePub: mallory.agree.pub, meta, media, opts: opts('c') })) },
    { name: 'untrusted-sender', fileB64: b64(P.seal({ senderSign: mallory.sign, recipientAgreePub: bob.agree.pub, meta, media, opts: opts('d') })) },
    { name: 'non-media-mime', fileB64: b64(P.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta: { mime: 'text/html', name: 'x', added: 1 }, media, opts: opts('e') })) },
  ],
}
fs.writeFileSync(path.join(__dirname, '../vectors/vectors.json'), JSON.stringify(out, null, 1) + '\n')
console.log('wrote vectors.json')
