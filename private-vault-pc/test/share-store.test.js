'use strict';
// Sharing store (identity + contacts under the vault key), send/receive through real vaults, camera recordings
// (streamed, discarded on lock) and the WebM duration fix. Plain Node, no Electron.
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vc = require('../src/vaultcrypto');
const P = require('../src/pvshare');
const { Vault } = require('../src/vault');
const { ShareStore, FILE, MARKER, DEFAULT_NAME } = require('../src/contacts');
const { WebmFixer, readHeader } = require('../src/webm');

const REF = require(path.join(__dirname, '..', '..', 'private-vault-spec', 'reference', 'pvshare.js'));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-store-'));
test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
const PASSWORD = 'correct horse battery staple';
let n = 0;
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function newVault() {
  const v = new Vault(path.join(dir, `v${n++}`));
  v.init();
  await v.create(PASSWORD);
  return { v, s: new ShareStore(v) };
}
const files = v => fs.readdirSync(v.items).sort();
const leftovers = v => [...fs.readdirSync(v.items), ...fs.readdirSync(v.root)].filter(f => f.endsWith('.tmp') || f.endsWith('.part'));
async function storeBytes(v, bytes, mime = 'image/jpeg', name = 'p.jpg') {
  return v.storeStream([bytes], () => ({ mime, name, added: 123 }));
}
/** What the main process does after the person confirmed the safety code it showed. */
async function add(store, idString, label) { return store.addContact(idString, label, (await store.preview(idString)).safetyCode); }
const plain = (v, id) => vc.decryptAll(v.getKey, id, 'bin', v.file(id, 'bin'), 1 << 30);

let A, B;
test.before(async () => { A = await newVault(); B = await newVault(); });

test('identity is created on first use, stored encrypted, stable across lock/unlock, unusable while locked', async () => {
  const { v, s } = A;
  assert.ok(!fs.existsSync(path.join(v.root, FILE)));
  const id1 = await s.identity();
  assert.match(id1.string, /^PVID1:[A-Za-z0-9_-]+$/);
  const d = P.decodeIdentity(id1.string);
  assert.equal(d.name, 'Private Vault PC');
  const disk = fs.readFileSync(path.join(v.root, FILE));
  assert.equal(disk.subarray(0, 4).toString(), 'PVD1');
  const priv = s.state.sign.priv, apriv = s.state.agree.priv;
  assert.ok(!disk.includes(priv) && !disk.includes(apriv), 'private keys are not on disk in the clear');
  assert.ok(!disk.includes(d.agreePub), 'even the public keys are only stored encrypted');
  v.lock();
  assert.ok(priv.every(b => b === 0) && apriv.every(b => b === 0), 'private keys zeroed on lock');
  assert.equal(s.state, null);
  await assert.rejects(s.identity(), { code: 'LOCKED' });
  await assert.rejects(s.contacts(), { code: 'LOCKED' });
  assert.deepEqual(await v.unlock(PASSWORD), { ok: true });
  assert.equal((await s.identity()).string, id1.string);
  await s.setName('Anna’s laptop');
  assert.equal(P.decodeIdentity((await s.identity()).string).name, 'Anna’s laptop');
  await assert.rejects(s.setName('x'.repeat(65)), { code: 'BAD_NAME' });
  await assert.rejects(s.setName('a\nb'), { code: 'BAD_NAME' });
  // a store on a fresh unlock decrypts the same file
  const again = new ShareStore(v);
  assert.equal((await again.identity()).string, (await s.identity()).string);
});

test('concurrent first use creates exactly one identity', async () => {
  const { v } = await newVault();
  const s = new ShareStore(v);
  const r = await Promise.all([s.identity(), s.identity(), s.contacts(), s.identity()]);
  assert.equal(new Set([r[0].string, r[1].string, r[3].string]).size, 1);
  assert.equal((await new ShareStore(v).identity()).string, r[0].string);
});

test('contacts: safety codes agree on both sides; own code, duplicates and junk are refused', async () => {
  const a = await A.s.identity(), b = await B.s.identity();
  const pa = await A.s.preview(b.string), pb = await B.s.preview(a.string);
  assert.equal(pa.safetyCode, pb.safetyCode);
  assert.match(pa.safetyCode, /^(\d{5} ){5}\d{5}$/);
  assert.equal(pa.name, P.decodeIdentity(b.string).name);
  assert.equal(pa.known, false);
  await assert.rejects(A.s.preview(a.string), { code: 'OWN_CODE' });
  await assert.rejects(A.s.preview('PVID1:abc'), { code: 'BAD_IDENTITY' });
  await assert.rejects(A.s.addContact(a.string), { code: 'OWN_CODE' });
  // preview stores nothing
  assert.deepEqual(await A.s.contacts(), []);
  const c = await add(A.s, `  ${b.string}\n`);
  assert.equal(c.safetyCode, pa.safetyCode);
  await assert.rejects(add(A.s, b.string), { code: 'EXISTS' });
  assert.equal((await A.s.preview(b.string)).known, true);
  // persisted encrypted, survives lock/unlock
  A.v.lock();
  await A.v.unlock(PASSWORD);
  assert.deepEqual((await A.s.contacts()).map(x => x.id), [c.id]);
  assert.ok(!fs.readFileSync(path.join(A.v.root, FILE)).includes(Buffer.from(c.name)));
});

test('send A -> B: B rejects while A is unconfirmed, accepts after; identical bytes; nothing left behind', async () => {
  const media = crypto.randomBytes(2 * (1 << 20) + 12345);
  const itemA = await storeBytes(A.v, media, 'video/mp4', 'holiday.mp4');
  const bOnA = (await A.s.contacts())[0];
  const pkg = path.join(dir, 'a-to-b.pvshare');
  let prog = 0;
  await A.s.send(itemA, await A.s.findContact(bOnA.id), pkg, () => { prog++; });
  assert.ok(prog >= 3);
  const raw = fs.readFileSync(pkg);
  assert.equal(raw.subarray(0, 4).toString(), 'PVS1');
  assert.ok(!raw.includes(media.subarray(1000, 1064)), 'package is ciphertext');
  assert.ok(!raw.includes(Buffer.from('holiday.mp4')));
  assert.deepEqual(fs.readdirSync(dir).filter(f => f.endsWith('.part')), []);

  const before = files(B.v);
  await assert.rejects(B.s.receive(pkg), { code: 'UNKNOWN_SENDER' });
  assert.deepEqual(files(B.v), before);
  await add(B.s, (await A.s.identity()).string);
  const r = await B.s.receive(pkg);
  assert.equal(r.name, 'holiday.mp4');
  assert.equal(r.from, P.decodeIdentity((await A.s.identity()).string).name);
  assert.ok((await plain(B.v, r.id)).equals(media));
  const listed = (await B.v.list()).find(i => i.id === r.id);
  assert.deepEqual([listed.mime, listed.name, listed.video, listed.size], ['video/mp4', 'holiday.mp4', true, media.length]);
  // the reference implementation also opens what the app wrote, with B's keys
  const st = await B.s.load();
  const ref = REF.open({ file: raw, recipientAgree: { priv: st.agree.priv, pub: st.agree.pub }, isTrustedSender: () => true });
  assert.ok(ref.media.equals(media));
  // replay only re-imports the same item
  const r2 = await B.s.receive(pkg);
  assert.notEqual(r2.id, r.id);
  assert.ok((await plain(B.v, r2.id)).equals(media));
  await B.v.remove(r2.id);
});

test('rot: received rotation is stored encrypted with the item, invalid values become 0, re-share carries it, 0 is omitted', async () => {
  const stA = await A.s.load(), stB = await B.s.load();
  const keysOf = st => ({ priv: Buffer.from(st.agree.priv), pub: st.agree.pub });
  const rawMeta = async (v, id) => JSON.parse((await vc.decryptAll(v.getKey, id, 'meta', v.file(id, 'meta'), 65536)).toString('utf8'));
  const media = crypto.randomBytes(5000);
  const got = {};
  for (const [label, rot, want] of [['r90', 90, 90], ['r180', 180, 180], ['r270', 270, 270], ['r45', 45, 0], ['rstr', '90', 0], ['rneg', -90, 0], ['rnull', null, 0]]) {
    const f = path.join(dir, `rot-${label}.pvshare`);
    fs.writeFileSync(f, REF.seal({ senderSign: stA.sign, recipientAgreePub: stB.agree.pub, meta: { mime: 'video/webm', name: `${label}.webm`, added: 1, rot }, media }));
    const r = await B.s.receive(f);
    got[label] = r.id;
    assert.equal((await B.v.list()).find(i => i.id === r.id).rot, want, label);
    assert.equal((await B.v.itemMeta(r.id)).rot, want, label);
    const m = await rawMeta(B.v, r.id);
    assert.equal('rot' in m, want !== 0, `${label}: only a non-zero rotation is stored`);
    if (want) assert.equal(m.rot, want);
  }
  // re-share B -> A carries the effective rotation; a rotation-0 item is sent without "rot"
  const contactA = await B.s.findContact((await B.s.contacts())[0].id);
  for (const [label, want] of [['r90', 90], ['r270', 270], ['r45', 0]]) {
    const pkg = path.join(dir, `reshare-${label}.pvshare`);
    await B.s.send(got[label], contactA, pkg);
    const ref = REF.open({ file: fs.readFileSync(pkg), recipientAgree: keysOf(stA), isTrustedSender: () => true });
    assert.equal('rot' in ref.meta, want !== 0, label);
    assert.equal(REF.displayRotation(ref.meta), want, label);
    assert.ok(ref.media.equals(media));
    const back = await A.s.receive(pkg);
    assert.equal((await A.v.itemMeta(back.id)).rot, want, label);
    await A.v.remove(back.id);
  }
  // items stored by the vault's own paths (camera photo, import) have no rotation and send none
  const own = await storeBytes(A.v, media, 'image/jpeg', 'cam.jpg');
  assert.equal((await A.v.itemMeta(own)).rot, 0);
  assert.equal('rot' in (await rawMeta(A.v, own)), false);
  const bOnA = await A.s.findContact((await A.s.contacts())[0].id);
  const pkg0 = path.join(dir, 'rot0.pvshare');
  await A.s.send(own, bOnA, pkg0);
  const ref0 = REF.open({ file: fs.readFileSync(pkg0), recipientAgree: keysOf(stB), isTrustedSender: () => true });
  assert.deepEqual(Object.keys(ref0.meta).sort(), ['added', 'mime', 'name']);
  await A.v.remove(own);
  for (const id of Object.values(got)) await B.v.remove(id);
});

test('tampered, truncated, wrong-recipient and non-media packages leave nothing behind', async () => {
  const media = crypto.randomBytes(3 * (1 << 20));
  const itemA = await storeBytes(A.v, media);
  const bId = (await A.s.contacts())[0].id;
  const pkg = path.join(dir, 'good.pvshare');
  await A.s.send(itemA, await A.s.findContact(bId), pkg);
  const good = fs.readFileSync(pkg);
  const before = files(B.v);
  const cases = {
    lateRecord: (() => { const t = Buffer.from(good); t[t.length - 5] ^= 1; return t; })(),     // fails after 3 records streamed in
    truncated: good.subarray(0, good.length - 1),
    trailing: Buffer.concat([good, Buffer.from([0])]),
    header: (() => { const t = Buffer.from(good); t[200] ^= 1; return t; })(),
  };
  for (const [name, bytes] of Object.entries(cases)) {
    const f = path.join(dir, `bad-${name}.pvshare`);
    fs.writeFileSync(f, bytes);
    await assert.rejects(B.s.receive(f), e => ['CORRUPT', 'BAD_SIGNATURE'].includes(e.code), name);
    assert.deepEqual(files(B.v), before, name);
    assert.deepEqual(leftovers(B.v), [], name);
  }
  // sealed for A's own key (not for B)
  const self = path.join(dir, 'self.pvshare');
  const stA = await A.s.load();
  fs.writeFileSync(self, REF.seal({ senderSign: stA.sign, recipientAgreePub: stA.agree.pub, meta: { mime: 'image/png', name: 'x', added: 1 }, media: Buffer.from('x') }));
  await assert.rejects(B.s.receive(self), { code: 'NOT_FOR_US' });
  // text/html from a confirmed contact: authenticated fully, then refused, then removed
  const stB = await B.s.load();
  const html = path.join(dir, 'html.pvshare');
  fs.writeFileSync(html, REF.seal({ senderSign: stA.sign, recipientAgreePub: stB.agree.pub, meta: { mime: 'text/html', name: 'x', added: 1 }, media: crypto.randomBytes(1 << 21) }));
  await assert.rejects(B.s.receive(html), { code: 'UNSUPPORTED' });
  assert.deepEqual(files(B.v), before);
  assert.deepEqual(leftovers(B.v), []);
  // a lock in the middle of receiving discards the item
  const p = B.s.receive(pkg);
  await sleep(5);
  B.v.lock();
  await assert.rejects(p, { code: 'LOCKED' });
  assert.deepEqual(files(B.v), before);
  assert.deepEqual(leftovers(B.v), []);
  await B.v.unlock(PASSWORD);
});

test('removing a contact means its packages are refused again', async () => {
  const media = Buffer.from('small');
  const itemA = await storeBytes(A.v, media);
  const pkg = path.join(dir, 'later.pvshare');
  await A.s.send(itemA, await A.s.findContact((await A.s.contacts())[0].id), pkg);
  const aOnB = (await B.s.contacts())[0];
  await B.s.removeContact(aOnB.id);
  await assert.rejects(B.s.receive(pkg), { code: 'UNKNOWN_SENDER' });
  await assert.rejects(B.s.removeContact(aOnB.id), { code: 'NOT_FOUND' });
  await assert.rejects(B.s.removeContact('../x'), { code: 'BAD_ARGS' });
  await add(B.s, (await A.s.identity()).string);
  assert.ok((await plain(B.v, (await B.s.receive(pkg)).id)).equals(media));
});

test('a send interrupted by a lock leaves no package file', async () => {
  const itemA = await storeBytes(A.v, crypto.randomBytes(8 * (1 << 20)));
  const c = await A.s.findContact((await A.s.contacts())[0].id);
  const out = path.join(dir, 'interrupted.pvshare');
  const p = A.s.send(itemA, c, out);
  await sleep(5);
  A.v.lock();
  await assert.rejects(p, e => e.code === 'LOCKED');
  assert.ok(!fs.existsSync(out));
  assert.deepEqual(fs.readdirSync(dir).filter(f => f.startsWith('interrupted')), []);
  await A.v.unlock(PASSWORD);
});

test('wipe destroys the sharing keys with the vault', async () => {
  const { v, s } = await newVault();
  await s.identity();
  assert.ok(fs.existsSync(path.join(v.root, FILE)));
  await v.wipe();
  assert.ok(!fs.existsSync(path.join(v.root, FILE)));
  assert.equal(s.state, null);
  await v.create(PASSWORD);
  // a new vault gets a new identity
  assert.ok(fs.existsSync(v.keyPath));
});

// ---------- WebM ----------

function vsize(len) { return len < 127 ? Buffer.from([0x80 | len]) : Buffer.from([0x40 | (len >> 8), len & 255]); }
const el = (idHex, data) => Buffer.concat([Buffer.from(idHex, 'hex'), vsize(data.length), Buffer.from(data)]);
const UNKNOWN = Buffer.from('01ffffffffffffff', 'hex');
function synthWebm(clusters = 5, perCluster = 10, frameMs = 33) {
  const parts = [
    el('1a45dfa3', el('4282', Buffer.from('webm'))),
    Buffer.from('18538067', 'hex'), UNKNOWN,
    el('1549a966', Buffer.concat([el('2ad7b1', Buffer.from([0x0f, 0x42, 0x40])), el('4d80', Buffer.from('Chrome'))])),
    el('1654ae6b', el('ae', el('d7', Buffer.from([1])))),
  ];
  let t = 0;
  for (let c = 0; c < clusters; c++) {
    const tc = t;
    parts.push(Buffer.from('1f43b675', 'hex'), UNKNOWN, el('e7', Buffer.from([(tc >> 8) & 255, tc & 255])));
    for (let f = 0; f < perCluster; f++) {
      const rel = t - tc;
      parts.push(el('a3', Buffer.concat([Buffer.from([0x81, (rel >> 8) & 255, rel & 255, 0x80]), crypto.randomBytes(200 + f)])));
      t += frameMs;
    }
  }
  return { bytes: Buffer.concat(parts), lastTc: t - frameMs };
}
function findDuration(buf) {
  // Info is right after EBML header + Segment header
  const ebml = readHeader(buf, 0);
  let p = ebml.hlen + ebml.size;
  p += readHeader(buf, p).hlen;
  const info = readHeader(buf, p);
  const body = buf.subarray(p + info.hlen, p + info.hlen + info.size);
  for (let q = 0; q < body.length;) { const c = readHeader(body, q); if (c.id === 0x4489) return body.readDoubleBE(q + c.hlen); q += c.hlen + c.size; }
  return null;
}

test('WebmFixer inserts a Duration and finds the real length, whatever the chunking', () => {
  const { bytes, lastTc } = synthWebm();
  for (const step of [1, 3, 64, 1000, bytes.length]) {
    const f = new WebmFixer();
    const parts = [];
    for (let o = 0; o < bytes.length; o += step) parts.push(f.push(bytes.subarray(o, o + step)));
    parts.push(f.end());
    const out = Buffer.concat(parts);
    assert.equal(out.length, bytes.length + 18, `step ${step}`);
    assert.equal(findDuration(out), 0);
    assert.equal(f.duration(), lastTc + 33);
    out.writeDoubleBE(f.duration(), f.durationOffset);
    assert.equal(findDuration(out), lastTc + 33);
    // everything after Info is unchanged
    assert.ok(out.subarray(out.length - (bytes.length - 100)).equals(bytes.subarray(100)));
  }
});

test('WebmFixer passes through what it does not understand', () => {
  const junk = crypto.randomBytes(5000);
  const f = new WebmFixer();
  const out = Buffer.concat([f.push(junk.subarray(0, 10)), f.push(junk.subarray(10)), f.end()]);
  assert.ok(out.equals(junk));
  assert.equal(f.durationOffset, null);
  // a file that already has a Duration is left alone
  const { bytes } = synthWebm(1, 2);
  const g = new WebmFixer();
  const once = Buffer.concat([g.push(bytes), g.end()]);
  once.writeDoubleBE(5, g.durationOffset);
  const h = new WebmFixer();
  assert.ok(Buffer.concat([h.push(once), h.end()]).equals(once));
  assert.equal(h.durationOffset, null);
});

test('recordings: streamed into the vault, duration filled in, only visible when finished', async () => {
  const { v } = await newVault();
  const { bytes, lastTc } = synthWebm(40, 30);
  const rec = v.beginRecording({ mime: 'video/webm', name: 'Video 1.webm' });
  for (let o = 0; o < bytes.length; o += 7000) {
    await rec.push(bytes.subarray(o, o + 7000));
    assert.deepEqual((await v.list()).length, 0, 'not visible while recording');
  }
  const r = await rec.finish(9999);
  assert.equal(r.durationKnown, true);
  const items = await v.list();
  assert.deepEqual(items.map(i => [i.mime, i.name, i.video]), [['video/webm', 'Video 1.webm', true]]);
  const stored = await plain(v, r.id);
  assert.equal(findDuration(stored), lastTc + 33);
  assert.equal(stored.length, bytes.length + 18);
  assert.equal(v.recordings.size, 0);
  await assert.rejects(rec.push(Buffer.from('x')), { code: 'CLOSED' });
  assert.deepEqual(leftovers(v), []);
  assert.throws(() => v.beginRecording({ mime: 'text/html', name: 'x' }), { code: 'BAD_TYPE' });
});

test('recordings: a fragmented MP4 is stored as it arrives with the moov durations zeroed; an unknown video type is listed but never served as such', async () => {
  const { v } = await newVault();
  const box = (type, body) => { const h = Buffer.alloc(8); h.writeUInt32BE(8 + body.length); h.write(type, 4, 'latin1'); return Buffer.concat([h, body]); };
  // full boxes filled with 0xAB: the duration field (v0: 4 bytes, v1: 8) at its offset must become 0, nothing else
  const full = (type, ver, len, durAt) => { const b = Buffer.alloc(len, 0xab); b[0] = ver; b.fill(0, 1, 4); return { b: box(type, b), durAt, n: ver ? 8 : 4 }; };
  const mvhd = full('mvhd', 1, 112, 32), tkhd1 = full('tkhd', 1, 96, 36), mdhd1 = full('mdhd', 1, 36, 32);
  const tkhd0 = full('tkhd', 0, 84, 28), mdhd0 = full('mdhd', 0, 24, 24), hdlr = box('hdlr', Buffer.alloc(37, 0xab));
  const trak = (t, m) => box('trak', Buffer.concat([t.b, box('mdia', Buffer.concat([m.b, hdlr]))]));
  const moov = box('moov', Buffer.concat([mvhd.b, trak(tkhd1, mdhd1), trak(tkhd0, mdhd0), box('mvex', Buffer.alloc(64, 0xab))]));
  const ftyp = box('ftyp', Buffer.from('isom\0\0\0\0isomavc1'));
  const frags = [1, 2, 3].map(() => Buffer.concat([box('moof', crypto.randomBytes(200)), box('mdat', crypto.randomBytes(400000))]));
  const bytes = Buffer.concat([ftyp, moov, ...frags]);
  const want = Buffer.from(bytes);
  for (const x of [mvhd, tkhd1, mdhd1, tkhd0, mdhd0]) { const at = want.indexOf(x.b); want.fill(0, at + x.durAt, at + x.durAt + x.n); }
  assert.equal(want.length, bytes.length);
  assert.equal(Buffer.compare(want, bytes) !== 0, true);
  // pieces of `small` bytes over the head (split inside box headers and fields), then `step`
  const store = async (data, step, name, small = step) => {
    const rec = v.beginRecording({ mime: 'video/mp4', name });
    for (let o = 0, n; o < data.length; o += n) { n = o < 2000 ? small : step; await rec.push(data.subarray(o, o + n)); }
    return rec.finish(3000);
  };
  const r = await store(bytes, 300000, 'Video 1.mp4', 7);
  assert.equal(r.durationKnown, true);
  assert.deepEqual((await v.list()).map(i => [i.mime, i.type, i.name, i.video]), [['video/mp4', 'video/mp4', 'Video 1.mp4', true]]);
  assert.ok((await plain(v, r.id)).equals(want));
  assert.ok((await plain(v, (await store(bytes, 300000, 'b.mp4')).id)).equals(want));
  // anything it does not understand is stored byte for byte: a broken moov child, no ftyp first, an endless head
  const broken = Buffer.concat([ftyp, box('moov', Buffer.concat([mvhd.b, Buffer.from([0, 0, 0xff, 0xff, 0x74, 0x72, 0x61, 0x6b])])), ...frags]);
  const noFtyp = Buffer.concat([moov, ...frags]);
  const huge = Buffer.concat([ftyp, Buffer.from([0x00, 0x20, 0x00, 0x00]), Buffer.from('moov'), crypto.randomBytes(1200000)]);
  for (const d of [broken, noFtyp, huge]) assert.ok((await plain(v, (await store(d, 100000, 'x.mp4')).id)).equals(d));
  const ts = await v.storeStream([Buffer.alloc(376, 0x47)], () => ({ mime: 'video/mp2t', name: 'old.ts', added: 1 }));
  const it = (await v.list()).find(i => i.id === ts);
  assert.deepEqual([it.mime, it.type, it.video], ['application/octet-stream', 'video/mp2t', true]);
  assert.equal((await v.meta(ts)).mime, 'application/octet-stream');
  const odd = await v.storeStream([Buffer.alloc(10)], () => ({ mime: 'video/x"><b', name: 'odd', added: 2 }));
  assert.deepEqual((await v.list()).filter(i => i.id === odd).map(i => [i.type, i.video]), [['application/octet-stream', false]]);
});

test('recordings: abort, lock and wipe in the middle leave no half item', async () => {
  const { v } = await newVault();
  const { bytes } = synthWebm(60, 30);
  const empty = files(v);
  // explicit abort
  let rec = v.beginRecording({ mime: 'video/webm', name: 'a.webm' });
  await rec.push(bytes.subarray(0, bytes.length >> 1));
  await rec.abort();
  assert.deepEqual(files(v), empty);
  assert.deepEqual(leftovers(v), []);
  // lock mid-recording
  rec = v.beginRecording({ mime: 'video/webm', name: 'b.webm' });
  await rec.push(bytes.subarray(0, bytes.length >> 1));
  v.lock();
  await v.settle();
  assert.deepEqual(files(v), empty);
  assert.deepEqual(leftovers(v), []);
  await assert.rejects(rec.push(bytes.subarray(0, 10)), e => ['CLOSED', 'LOCKED'].includes(e.code));
  await assert.rejects(rec.finish(), { code: 'CLOSED' });
  await v.unlock(PASSWORD);
  // lock while finishing
  rec = v.beginRecording({ mime: 'video/webm', name: 'c.webm' });
  await rec.push(bytes);
  const fin = rec.finish();
  v.lock();
  await assert.rejects(fin, e => ['LOCKED', 'CANCELLED'].includes(e.code));
  await v.settle();
  assert.deepEqual(files(v), empty);
  assert.deepEqual(leftovers(v), []);
  await v.unlock(PASSWORD);
  // wipe mid-recording
  rec = v.beginRecording({ mime: 'video/webm', name: 'd.webm' });
  await rec.push(bytes.subarray(0, 1000));
  await v.wipe();
  await v.settle();
  assert.deepEqual(fs.readdirSync(v.items), []);
});

test('photos are stored through the same verified path', async () => {
  const { v } = await newVault();
  const jpg = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), crypto.randomBytes(5000)]);
  const id = await storeBytes(v, jpg, 'image/jpeg', 'Photo.jpg');
  assert.ok((await plain(v, id)).equals(jpg));
  assert.deepEqual(await v.itemMeta(id), { name: 'Photo.jpg', mime: 'image/jpeg', added: 123, size: jpg.length, rot: 0 });
  // a failing source leaves nothing
  await assert.rejects(v.storeStream((async function* () { yield jpg; throw new Error('boom'); })(), () => ({ mime: 'image/jpeg', name: 'x' })));
  await assert.rejects(v.storeStream([jpg], () => { throw new Error('late'); }));
  assert.deepEqual(files(v).filter(f => !f.startsWith(id)), []);
  assert.deepEqual(leftovers(v), []);
});

test('recordings: a failing writer makes further pushes fail instead of hanging', async () => {
  const { v } = await newVault();
  const { bytes } = synthWebm(20, 30);
  const rec = v.beginRecording({ mime: 'video/webm', name: 'e.webm' });
  await rec.push(bytes.subarray(0, 5000));
  const realKey = v.key;
  v.key = Buffer.alloc(5); // the writer's next seal throws (stands in for an I/O error such as a full disk)
  let err = null;
  for (let i = 0; i < 40 && !err; i++) {
    try { await Promise.race([rec.push(crypto.randomBytes(1 << 20)), sleep(5000).then(() => { throw new Error('hung'); })]); } catch (e) { err = e; }
  }
  v.key = realKey;
  assert.ok(err && err.message !== 'hung', String(err));
  await rec.abort();
  assert.deepEqual(files(v), []);
  assert.deepEqual(leftovers(v), []);
});

test('F1: a contact is stored only for the code whose safety code was shown; labels are local and unique', async () => {
  const { s } = await newVault();
  const x = await new ShareStore((await newVault()).v).identity();
  const y = await new ShareStore((await newVault()).v).identity();
  assert.equal(P.decodeIdentity(x.string).name, DEFAULT_NAME, 'fresh PC vaults share the default name');
  const shownX = (await s.preview(x.string)).safetyCode;
  // the text was replaced after the check: Y's key must not be stored under the code shown for X
  await assert.rejects(s.addContact(y.string, 'Mom', shownX), { code: 'MISMATCH' });
  await assert.rejects(s.addContact(y.string, 'Mom'), { code: 'MISMATCH' });
  assert.deepEqual(await s.contacts(), []);
  const cx = await s.addContact(x.string, 'Mom', shownX);
  assert.deepEqual([cx.name, cx.codeName], ['Mom', DEFAULT_NAME]);
  await assert.rejects(add(s, y.string, ' mom '), { code: 'LABEL_USED' });
  await assert.rejects(add(s, y.string, 'a\nb'), { code: 'BAD_NAME' });
  const cy = await add(s, y.string); // no label given: the name from the code
  assert.equal(cy.name, DEFAULT_NAME);
  await assert.rejects(add(s, (await new ShareStore((await newVault()).v).identity()).string), { code: 'LABEL_USED' });
  // labels survive a lock/unlock
  s.vault.lock();
  await s.vault.unlock(PASSWORD);
  assert.deepEqual((await s.contacts()).map(c => [c.name, c.codeName]), [['Mom', DEFAULT_NAME], [DEFAULT_NAME, DEFAULT_NAME]]);
  assert.equal((await s.identity()).isDefaultName, true);
});

test('F5: an older share.pvd put back, or share.pvd deleted, is reported instead of accepted silently', async () => {
  const { v, s } = await newVault();
  const other = await new ShareStore((await newVault()).v).identity();
  const id0 = await s.identity();
  assert.equal(id0.warning, null);
  await add(s, other.string, 'Ex');
  const withContact = fs.readFileSync(path.join(v.root, FILE));
  await s.removeContact((await s.contacts())[0].id);
  // someone without the password puts the old file back to restore the removed contact
  fs.writeFileSync(path.join(v.root, FILE), withContact);
  v.lock();
  await v.unlock(PASSWORD);
  assert.equal((await s.identity()).warning, 'rollback');
  assert.equal((await s.contacts()).length, 1, 'the old file still decrypts: detected, not prevented');
  // a forged or deleted marker is reported too
  fs.writeFileSync(path.join(v.root, MARKER), JSON.stringify({ v: 999, mac: '00' }));
  v.lock(); await v.unlock(PASSWORD);
  assert.equal((await s.identity()).warning, 'rollback');
  // the next change clears it and writes a version above every earlier one
  await s.removeContact((await s.contacts())[0].id);
  v.lock(); await v.unlock(PASSWORD);
  assert.equal((await s.identity()).warning, null);
  // deleting share.pvd: a new identity is made, and the owner is told until the next change
  fs.rmSync(path.join(v.root, FILE));
  v.lock(); await v.unlock(PASSWORD);
  const id1 = await s.identity();
  assert.equal(id1.warning, 'missing');
  assert.notEqual(id1.string, id0.string);
  v.lock(); await v.unlock(PASSWORD);
  assert.equal((await s.identity()).warning, 'missing', 'still reported on the next unlock');
  await s.setName('Anna');
  v.lock(); await v.unlock(PASSWORD);
  assert.equal((await s.identity()).warning, null);
  // a vault that never had sharing keys gets them silently
  assert.equal((await (await newVault()).s.identity()).warning, null);
});

test('save-dialog guard: paths inside the app data folder are refused whatever the letter case, links or ".."', () => {
  const { isInside } = require('../src/pathguard');
  const W = path.win32;
  const root = 'C:\\Users\\Me\\AppData\\Roaming\\Private Vault';
  assert.equal(isInside(root, 'c:\\users\\me\\appdata\\roaming\\private vault\\vault\\items\\x.pvshare', W), true);
  assert.equal(isInside(root, 'C:\\Users\\Me\\AppData\\Roaming\\Private Vault\\..\\Private Vault\\x.pvid', W), true);
  assert.equal(isInside(root, 'C:\\Users\\Me\\AppData\\Roaming\\Private Vault Other\\x.pvid', W), false);
  assert.equal(isInside(root, 'C:\\Users\\Me\\Desktop\\..x.pvshare', W), false);
  assert.equal(isInside(root, 'D:\\x.pvshare', W), false);
  // real folders: a symlink pointing into the data folder is caught
  const data = fs.mkdtempSync(path.join(dir, 'ud-'));
  fs.mkdirSync(path.join(data, 'vault'));
  const link = path.join(dir, `link-${n++}`);
  fs.symlinkSync(path.join(data, 'vault'), link);
  assert.equal(isInside(data, path.join(link, 'new-file.pvshare')), true);
  assert.equal(isInside(data, path.join(data, 'not-yet', 'deeper', 'x.pvid')), true);
  assert.equal(isInside(data, path.join(dir, 'x.pvshare')), false);
});
