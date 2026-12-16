'use strict';
// PVS1 / PVID1 sharing format: spec vectors, streaming round trips, and interop with the spec's Node reference.
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const P = require('../src/pvshare');

const SPEC = path.join(__dirname, '..', '..', 'private-vault-spec');
const V = JSON.parse(fs.readFileSync(path.join(SPEC, 'vectors', 'vectors.json'), 'utf8'));
const REF = require(path.join(SPEC, 'reference', 'pvshare.js'));
const H = s => Buffer.from(s, 'hex');
const pair = k => ({ priv: H(k.privHex), pub: H(k.pubHex) });
const alice = { agree: pair(V.keys.alice.agree), sign: pair(V.keys.alice.sign) };
const bob = { agree: pair(V.keys.bob.agree), sign: pair(V.keys.bob.sign) };
const mallory = { agree: pair(V.keys.mallory.agree), sign: pair(V.keys.mallory.sign) };
const id = v => Buffer.concat([v.agree.pub, v.sign.pub]);
const trustAlice = pub => pub.equals(alice.sign.pub);
// Every open gets a fresh copy of the private key: the opener zeroes derived keys, never the caller's key.
const bobOpen = (file, trusted = trustAlice) => P.openBuffer(file, { recipientAgree: { priv: Buffer.from(bob.agree.priv), pub: bob.agree.pub }, isTrustedSender: trusted });

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-share-'));
test.after(() => fs.rmSync(dir, { recursive: true, force: true }));

test('identity strings: vectors decode, invalid ones are rejected, encode round-trips', () => {
  for (const i of V.identity) {
    const d = P.decodeIdentity(i.string);
    assert.equal(Buffer.concat([d.agreePub, d.signPub]).toString('hex'), i.idHex);
    assert.equal(d.name, i.name);
    assert.equal(P.encodeIdentity(d.agreePub, d.signPub, d.name), i.string);
  }
  assert.equal(V.identityInvalid.length, 4);
  for (const s of V.identityInvalid) assert.throws(() => P.decodeIdentity(s), { code: 'BAD_IDENTITY' }, s.slice(0, 12));
  const good = V.identity[0].string;
  for (const s of [good.slice(0, -1), good + 'A', ' ' + good, good.replace('PVID1:', 'pvid1:'), good.replace(/.$/, '+'), '', 'PVID1:', null, 42,
    'PVID1:' + Buffer.concat([id(alice), Buffer.from([65]), Buffer.alloc(65, 0x61)]).toString('base64url')]) {
    assert.throws(() => P.decodeIdentity(s), { code: 'BAD_IDENTITY' });
  }
  assert.throws(() => P.encodeIdentity(alice.agree.pub, alice.sign.pub, 'x'.repeat(65)), { code: 'BAD_NAME' });
  // 64 bytes of UTF-8 is the limit, not 64 characters
  assert.ok(P.decodeIdentity(P.encodeIdentity(alice.agree.pub, alice.sign.pub, 'é'.repeat(32))).name === 'é'.repeat(32));
  assert.throws(() => P.encodeIdentity(alice.agree.pub, alice.sign.pub, 'é'.repeat(33)), { code: 'BAD_NAME' });
});

test('safety codes match the vectors, are symmetric and pair-specific', () => {
  const who = { alice, bob, mallory };
  for (const s of V.safetyCode) assert.equal(P.safetyCode(id(who[s.a]), id(who[s.b])), s.code);
  assert.equal(P.safetyCode(id(alice), id(bob)), P.safetyCode(id(bob), id(alice)));
  assert.notEqual(P.safetyCode(id(alice), id(bob)), P.safetyCode(id(alice), id(mallory)));
  assert.match(P.safetyCode(id(alice), id(bob)), /^(\d{5} ){5}\d{5}$/);
});

test('kdf vector: ECDH shared secret and HKDF key', () => {
  const shared = P.ecdh(bob.agree.priv, H(V.kdf.ephPubHex));
  assert.equal(shared.toString('hex'), V.kdf.sharedHex);
  const key = P.deriveKey(shared, H(V.kdf.saltHex), H(V.kdf.ephPubHex), bob.agree.pub, alice.sign.pub);
  assert.equal(key.toString('hex'), V.kdf.keyHex);
});

test('every valid package vector opens with the exact meta, effective rotation and media', async () => {
  assert.deepEqual(V.packagesValid.map(p => p.name), ['small', 'empty-media', 'rotated-90', 'rot-invalid-number', 'rot-invalid-string']);
  for (const p of V.packagesValid) {
    const r = await bobOpen(Buffer.from(p.fileB64, 'base64'));
    assert.deepEqual(r.meta, { mime: p.meta.mime, name: p.meta.name, added: p.meta.added, rot: p.rotation }, p.name);
    assert.equal(P.displayRotation(p.meta), p.rotation, p.name);
    assert.equal(REF.displayRotation(p.meta), p.rotation, p.name);
    assert.equal(r.media.toString('hex'), p.mediaHex, p.name);
    assert.ok(r.senderSignPub.equals(alice.sign.pub));
  }
});

test('every invalid package vector is rejected with the right reason', async () => {
  const expect = {
    'tampered-ciphertext': 'CORRUPT', 'bad-signature': 'BAD_SIGNATURE', truncated: 'CORRUPT', 'trailing-byte': 'CORRUPT',
    'for-other-recipient': 'NOT_FOR_US', 'untrusted-sender': 'UNKNOWN_SENDER', 'non-media-mime': 'UNSUPPORTED',
  };
  assert.deepEqual(V.packagesInvalid.map(p => p.name).sort(), Object.keys(expect).sort());
  for (const p of V.packagesInvalid) await assert.rejects(bobOpen(Buffer.from(p.fileB64, 'base64')), { code: expect[p.name] }, p.name);
  // never auto-trust: the valid vector from alice is rejected while alice is not a confirmed contact
  await assert.rejects(bobOpen(Buffer.from(V.packagesValid[0].fileB64, 'base64'), () => false), { code: 'UNKNOWN_SENDER' });
});

test('checks run in the spec order', async () => {
  const good = Buffer.from(V.packagesValid[0].fileB64, 'base64');
  const notMagic = Buffer.from(good); notMagic[0] ^= 1;
  await assert.rejects(bobOpen(notMagic, () => false), { code: 'NOT_PACKAGE' });          // 1 before 3
  const sigLen = Buffer.from(good); sigLen.writeUInt16BE(81, P.HEADER_LEN);
  await assert.rejects(bobOpen(sigLen, () => false), { code: 'CORRUPT' });                 // 1 before 3
  await assert.rejects(bobOpen(good.subarray(0, P.HEADER_LEN + 1)), { code: 'NOT_PACKAGE' });
  const otherRecipient = Buffer.from(V.packagesInvalid.find(p => p.name === 'for-other-recipient').fileB64, 'base64');
  await assert.rejects(bobOpen(otherRecipient, () => false), { code: 'NOT_FOR_US' });     // 2 before 3
  const badSigUnknown = Buffer.from(good); badSigUnknown[P.HEADER_LEN + 2 + 10] ^= 1;
  await assert.rejects(bobOpen(badSigUnknown, () => false), { code: 'UNKNOWN_SENDER' });  // 3 before 4
  // 5 before 6: a non-media package with a damaged record reports the damage, not the type
  const html = Buffer.from(V.packagesInvalid.find(p => p.name === 'non-media-mime').fileB64, 'base64');
  const htmlTampered = Buffer.from(html); htmlTampered[htmlTampered.length - 3] ^= 1;
  await assert.rejects(bobOpen(htmlTampered), { code: 'CORRUPT' });
  // the header (and so the signature) covers ephemeral key, sender, recipient and salt
  for (const off of [5, 70, 140, 170]) {
    const t = Buffer.from(good); t[off] ^= 1;
    await assert.rejects(bobOpen(t), e => ['BAD_SIGNATURE', 'NOT_FOR_US', 'UNKNOWN_SENDER', 'BAD_KEY'].includes(e.code), `offset ${off}`);
  }
});

test('the app seals byte-identically to the reference (same eph key, salt, nonces; signature aside)', async () => {
  const fixed = n => {
    const d = crypto.createHash('sha256').update('pv-vector-key:eph-' + n).digest();
    const e = crypto.createECDH('prime256v1'); e.setPrivateKey(d);
    return { priv: d, pub: e.getPublicKey() };
  };
  const media = crypto.randomBytes(2 * P.CHUNK + 333);
  const meta = { mime: 'video/mp4', name: 'clip ü.mp4', added: 1797379200000 };
  const opts = { eph: fixed('x'), salt: crypto.createHash('sha256').update('salt-x').digest(),
    nonce: i => crypto.createHash('sha256').update(`nonce-x-${i}`).digest().subarray(0, 12) };
  const parts = [];
  await P.sealStream({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, opts,
    source: (async function* () { for (let o = 0; o < media.length; o += 77777) yield media.subarray(o, o + 77777); })(),
    write: async b => { parts.push(b); } });
  const ours = Buffer.concat(parts);
  const theirs = REF.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media, opts });
  const sigEnd = f => P.HEADER_LEN + 2 + f.readUInt16BE(P.HEADER_LEN);
  assert.ok(ours.subarray(0, P.HEADER_LEN).equals(theirs.subarray(0, P.HEADER_LEN)), 'header');
  assert.ok(ours.subarray(sigEnd(ours)).equals(theirs.subarray(sigEnd(theirs))), 'body');
});

test('multi-chunk streaming round trips (including exact chunk boundaries) and truncation', async () => {
  for (const n of [0, 1, P.CHUNK - 30, P.CHUNK - 4 - 40, P.CHUNK, 2 * P.CHUNK + 7, 3 * P.CHUNK]) {
    const media = crypto.randomBytes(n);
    const meta = { mime: 'video/mp4', name: 'v', added: 1 };
    const file = path.join(dir, `rt-${n}.pvshare`);
    const fh = await fs.promises.open(file, 'w');
    let writes = 0;
    await P.sealStream({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta,
      source: (async function* () { for (let o = 0; o < n; o += 300000) yield media.subarray(o, o + 300000); })(),
      write: async b => { writes++; assert.ok(b.length <= P.REC || writes === 1); await fh.write(b); } });
    await fh.close();
    const st = fs.statSync(file);
    const ptLen = 4 + Buffer.byteLength(JSON.stringify(meta)) + n;
    const chunks = Math.max(1, Math.ceil(ptLen / P.CHUNK));
    const sig = fs.readFileSync(file).readUInt16BE(P.HEADER_LEN);
    assert.equal(st.size, P.HEADER_LEN + 2 + sig + ptLen + chunks * 28, `size for ${n}`);
    // open from disk, streaming: the media arrives in pieces no larger than one chunk
    const rfh = await fs.promises.open(file, 'r');
    const reader = P.fileReader(rfh, st.size);
    const hdr = await P.openHeader(reader, { recipientAgree: { priv: Buffer.from(bob.agree.priv), pub: bob.agree.pub }, isTrustedSender: trustAlice });
    const out = {};
    const h = crypto.createHash('sha256');
    let got = 0;
    for await (const piece of P.openBody(reader, hdr, out)) { assert.ok(piece.length <= P.CHUNK); h.update(piece); got += piece.length; }
    await rfh.close();
    assert.equal(got, n);
    assert.equal(h.digest('hex'), crypto.createHash('sha256').update(media).digest('hex'));
    assert.deepEqual(out.meta, { ...meta, rot: 0 });
    const whole = fs.readFileSync(file);
    await assert.rejects(bobOpen(whole.subarray(0, whole.length - (12 + 16 + 5))), { code: 'CORRUPT' }, `truncated ${n}`);
    await assert.rejects(bobOpen(Buffer.concat([whole, Buffer.alloc(1)])), { code: 'CORRUPT' }, `trailing ${n}`);
    if (chunks > 1) {
      // dropping a whole final record must fail too (the previous record was not sealed as last)
      const lastLen = whole.length - (P.HEADER_LEN + 2 + sig) - (chunks - 1) * P.REC;
      await assert.rejects(bobOpen(whole.subarray(0, whole.length - lastLen)), { code: 'CORRUPT' }, `missing final ${n}`);
    }
  }
});

test('a failed open yields no meta: consumers must discard what they received', async () => {
  const media = crypto.randomBytes(2 * P.CHUNK + 5);
  const f = await P.sealBuffer({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta: { mime: 'image/png', name: 'x', added: 1 }, media });
  f[f.length - 100] ^= 1; // damage the final record: the first records already streamed out
  const reader = P.bufferReader(f);
  const hdr = await P.openHeader(reader, { recipientAgree: { priv: Buffer.from(bob.agree.priv), pub: bob.agree.pub }, isTrustedSender: trustAlice });
  const out = {};
  let streamed = 0;
  await assert.rejects((async () => { for await (const p of P.openBody(reader, hdr, out)) streamed += p.length; })(), { code: 'CORRUPT' });
  assert.ok(streamed > 0);
  assert.equal(out.meta, undefined);
  assert.ok(hdr.key.every(b => b === 0), 'package key zeroed');
});

test('interop: packages sealed by the app open with the reference, and the other way round', async () => {
  for (const n of [0, 1000, P.CHUNK + 1, 2 * P.CHUNK]) {
    const media = crypto.randomBytes(n);
    const meta = { mime: 'image/jpeg', name: `p${n}.jpg`, added: 1700000000000 + n };
    const ours = await P.sealBuffer({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media });
    const r = REF.open({ file: ours, recipientAgree: bob.agree, isTrustedSender: trustAlice });
    assert.deepEqual(r.meta, meta);
    assert.ok(r.media.equals(media));
    const theirs = REF.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media });
    const o = await bobOpen(theirs);
    assert.deepEqual(o.meta, { ...meta, rot: 0 });
    assert.ok(o.media.equals(media));
    // the reference rejects a tampered package of ours, and we reject a tampered one of theirs
    const t1 = Buffer.from(ours); t1[t1.length - 1] ^= 1;
    assert.throws(() => REF.open({ file: t1, recipientAgree: bob.agree, isTrustedSender: trustAlice }));
    const t2 = Buffer.from(theirs); t2[t2.length - 1] ^= 1;
    await assert.rejects(bobOpen(t2), { code: 'CORRUPT' });
  }
  // identity strings and safety codes agree with the reference implementation
  const k1 = P.newKeyPair(), k2 = P.newKeyPair();
  const s = P.encodeIdentity(k1.pub, k2.pub, 'Ünïcode PC');
  assert.equal(s, REF.encodeIdentity(k1.pub, k2.pub, 'Ünïcode PC'));
  assert.deepEqual(REF.decodeIdentity(s).name, 'Ünïcode PC');
  const other = Buffer.concat([P.newKeyPair().pub, P.newKeyPair().pub]);
  assert.equal(P.safetyCode(Buffer.concat([k1.pub, k2.pub]), other), REF.safetyCode(Buffer.concat([k1.pub, k2.pub]), other));
});

test('the sender never needs the recipient private key and the ephemeral key is not reused', async () => {
  const media = Buffer.from('same media');
  const meta = { mime: 'image/png', name: 'a', added: 1 };
  const a = await P.sealBuffer({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media });
  const b = await P.sealBuffer({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media });
  assert.ok(!a.subarray(4, 69).equals(b.subarray(4, 69)), 'fresh ephemeral key per package');
  assert.ok(!a.subarray(166, 198).equals(b.subarray(166, 198)), 'fresh salt per package');
  assert.ok(!a.includes(media), 'no plaintext in the package');
  assert.ok(!a.includes(Buffer.from('"mime"')), 'meta is encrypted');
  await assert.rejects(P.sealBuffer({ senderSign: alice.sign, recipientAgreePub: Buffer.alloc(65, 4), meta, media }), { code: 'BAD_KEY' });
});

test('rot: only the JSON integers 0/90/180/270 count, anything else is 0 and never an error; it round-trips', async () => {
  for (const [rot, want] of [[0, 0], [90, 90], [180, 180], [270, 270], ['90', 0], [45, 0], [90.5, 0], [null, 0], [true, 0], [false, 0],
    [-90, 0], [360, 0], [[90], 0], [{}, 0], [undefined, 0]]) {
    assert.equal(P.displayRotation({ rot }), want, JSON.stringify(rot));
    const meta = { mime: 'video/mp4', name: 'r', added: 5, ...(rot === undefined ? {} : { rot }) };
    const media = crypto.randomBytes(100);
    const o = await bobOpen(REF.seal({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta, media }));
    assert.deepEqual(o.meta, { mime: 'video/mp4', name: 'r', added: 5, rot: want }, JSON.stringify(rot));
    assert.ok(o.media.equals(media));
  }
  assert.equal(P.displayRotation(null), 0);
  // the app's packages carry rot to the reference unchanged
  const ours = await P.sealBuffer({ senderSign: alice.sign, recipientAgreePub: bob.agree.pub, meta: { mime: 'image/png', name: 'p', added: 1, rot: 270 }, media: Buffer.from('x') });
  assert.equal(REF.open({ file: ours, recipientAgree: bob.agree, isTrustedSender: trustAlice }).meta.rot, 270);
});
