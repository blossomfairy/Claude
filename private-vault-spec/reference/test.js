'use strict'
const test = require('node:test'), assert = require('node:assert'), crypto = require('crypto')
const P = require('./pvshare'), V = require('../vectors/vectors.json')
const H = s => Buffer.from(s, 'hex')
const bob = { priv: H(V.keys.bob.agree.privHex), pub: H(V.keys.bob.agree.pubHex) }
const trusted = pub => pub.equals(H(V.keys.alice.sign.pubHex))

test('identity strings', () => {
  for (const i of V.identity) { const d = P.decodeIdentity(i.string)
    assert.equal(Buffer.concat([d.agreePub, d.signPub]).toString('hex'), i.idHex); assert.equal(d.name, i.name) }
  for (const s of V.identityInvalid) assert.throws(() => P.decodeIdentity(s))
})
test('safety code is symmetric and pair-specific', () => {
  assert.equal(V.safetyCode[0].code, V.safetyCode[1].code); assert.notEqual(V.safetyCode[0].code, V.safetyCode[2].code)
  assert.match(V.safetyCode[0].code, /^(\d{5} ){5}\d{5}$/)
})
test('valid packages open', () => {
  for (const p of V.packagesValid) { const r = P.open({ file: Buffer.from(p.fileB64, 'base64'), recipientAgree: bob, isTrustedSender: trusted })
    assert.deepEqual(r.meta, p.meta); assert.equal(r.media.toString('hex'), p.mediaHex)
    assert.equal(P.displayRotation(r.meta), p.rotation, p.name) }
})
test('invalid packages rejected', () => {
  for (const p of V.packagesInvalid) assert.throws(() => P.open({ file: Buffer.from(p.fileB64, 'base64'), recipientAgree: bob, isTrustedSender: trusted }), p.name)
})
test('multi-chunk round trips', () => {
  const a = P.newKeyPair(), s = P.newKeyPair()
  for (const n of [P.CHUNK - 30, P.CHUNK, 2 * P.CHUNK + 7]) {
    const media = crypto.randomBytes(n), meta = { mime: 'video/mp4', name: 'v', added: 1 }
    const f = P.seal({ senderSign: s, recipientAgreePub: a.pub, meta, media })
    assert.ok(P.open({ file: f, recipientAgree: a, isTrustedSender: () => true }).media.equals(media))
    const cut = f.subarray(0, f.length - (12 + 16 + 5)) // drop bytes from the final record
    assert.throws(() => P.open({ file: cut, recipientAgree: a, isTrustedSender: () => true }))
  }
})
