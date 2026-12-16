'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vc = require('../src/vaultcrypto');

const { CHUNK, REC, IV, TAG } = vc;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-unit-'));
test.after(() => fs.rmSync(dir, { recursive: true, force: true }));

const key = crypto.randomBytes(32);
const ID = crypto.randomUUID();
const ID2 = crypto.randomUUID();
let n = 0;
const tmp = () => path.join(dir, `f${n++}.bin`);

// Feeds data in awkward piece sizes to exercise the streaming chunker.
function* pieces(buf, step) {
  for (let o = 0; o < buf.length; o += step) yield buf.subarray(o, Math.min(buf.length, o + step));
}
async function enc(data, id = ID, kind = 'bin', k = key, step = 300000) {
  const f = tmp();
  const info = await vc.encryptStream(k, id, kind, pieces(data, step), f);
  return { f, info };
}
const rejectsCode = (p, code) => assert.rejects(p, e => e instanceof vc.VaultError && e.code === code);

const SIZES = [0, 1, CHUNK - 1, CHUNK, CHUNK + 1, 2 * CHUNK, 3 * CHUNK + 12345];

for (const size of SIZES) {
  test(`round trip ${size} bytes`, async () => {
    const data = crypto.randomBytes(size);
    const { f, info } = await enc(data);
    assert.equal(info.size, size);
    assert.equal(info.sha256, crypto.createHash('sha256').update(data).digest('hex'));
    const chunks = Math.max(1, Math.ceil(size / CHUNK));
    assert.equal(fs.statSync(f).size, 4 + size + chunks * (IV + TAG));
    assert.deepEqual(vc.layout(fs.statSync(f).size), { chunkCount: chunks, size });
    assert.ok((await vc.decryptAll(key, ID, 'bin', f)).equals(data));
    assert.deepEqual(await vc.verifyFile(key, ID, 'bin', f), info);
    assert.ok(!fs.existsSync(f + '.tmp'));
  });
}

test('chunking is independent of input piece size', async () => {
  const data = crypto.randomBytes(2 * CHUNK + 77);
  for (const step of [1 << 16, CHUNK, CHUNK + 1, 3 * CHUNK]) {
    const { f } = await enc(data, ID, 'bin', key, step);
    assert.ok((await vc.decryptAll(key, ID, 'bin', f)).equals(data));
  }
});

test('ciphertext does not contain plaintext and nonces are fresh', async () => {
  const data = Buffer.alloc(CHUNK + 100, 'PLAINTEXT-MARKER-');
  const a = await enc(data);
  const b = await enc(data);
  const ra = fs.readFileSync(a.f);
  assert.equal(ra.indexOf('PLAINTEXT-MARKER-'), -1);
  assert.ok(!ra.equals(fs.readFileSync(b.f)));
});

test('random-access reads', async () => {
  const data = crypto.randomBytes(3 * CHUNK + 999);
  const { f } = await enc(data);
  const r = await vc.Reader.open(key, ID, 'bin', f);
  try {
    assert.equal(r.size, data.length);
    const cases = [[0, 1], [0, 10], [CHUNK - 5, 10], [CHUNK, CHUNK], [2 * CHUNK - 1, CHUNK + 2],
      [data.length - 7, 7], [data.length - 7, 100], [data.length, 10], [data.length + 5, 10], [5, 0], [0, data.length]];
    for (const [pos, len] of cases) {
      const got = await r.read(pos, len);
      assert.ok(got.equals(data.subarray(pos, Math.min(data.length, pos + len))), `read(${pos},${len})`);
    }
    for (let i = 0; i < 40; i++) {
      const pos = crypto.randomInt(data.length);
      const len = crypto.randomInt(2 * CHUNK);
      assert.ok((await r.read(pos, len)).equals(data.subarray(pos, pos + len)));
    }
    await rejectsCode(r.read(-1, 5), 'RANGE');
    await rejectsCode(r.read(0, 1.5), 'RANGE');
    await rejectsCode(r.chunk(r.chunkCount), 'RANGE');
  } finally {
    await r.close();
  }
});

test('tampering with any region is rejected', async () => {
  const data = crypto.randomBytes(2 * CHUNK + 500);
  const { f } = await enc(data);
  const orig = fs.readFileSync(f);
  const offsets = [0, 4, 4 + IV, 4 + IV + 1000, 4 + REC - 1, 4 + REC, 4 + REC + IV + 5, orig.length - 1, orig.length - TAG - 1];
  for (const off of offsets) {
    const bad = Buffer.from(orig);
    bad[off] ^= 0x01;
    const g = tmp();
    fs.writeFileSync(g, bad);
    await rejectsCode(vc.decryptAll(key, ID, 'bin', g), 'CORRUPT');
    await rejectsCode(vc.verifyFile(key, ID, 'bin', g), 'CORRUPT');
  }
});

test('truncation and extension are rejected', async () => {
  const data = crypto.randomBytes(2 * CHUNK + 500);
  const { f } = await enc(data);
  const orig = fs.readFileSync(f);
  const cuts = [
    orig.subarray(0, orig.length - 1),            // one byte short
    orig.subarray(0, 4 + 2 * REC),                // drop the last chunk at a record boundary
    orig.subarray(0, 4 + REC),                    // keep only chunk 0
    orig.subarray(0, 4 + REC + 10),               // sliver of a record
    orig.subarray(0, 4),                          // header only
    orig.subarray(0, 2),
    Buffer.alloc(0),
    Buffer.concat([orig, Buffer.alloc(1)]),       // extended
    Buffer.concat([orig, orig.subarray(4 + 2 * REC)]), // last chunk appended again
  ];
  for (const c of cuts) {
    const g = tmp();
    fs.writeFileSync(g, c);
    await rejectsCode(vc.verifyFile(key, ID, 'bin', g), 'CORRUPT');
  }
  // A file whose only chunk is exactly CHUNK cannot be passed off with an added empty tail chunk.
  const one = await enc(crypto.randomBytes(CHUNK));
  const empty = await enc(Buffer.alloc(0));
  const g = tmp();
  fs.writeFileSync(g, Buffer.concat([fs.readFileSync(one.f), fs.readFileSync(empty.f).subarray(4)]));
  await rejectsCode(vc.verifyFile(key, ID, 'bin', g), 'CORRUPT');
});

test('chunk reordering and duplication are rejected', async () => {
  const data = crypto.randomBytes(3 * CHUNK);
  const { f } = await enc(data);
  const o = fs.readFileSync(f);
  const rec = i => o.subarray(4 + i * REC, 4 + (i + 1) * REC);
  for (const order of [[1, 0, 2], [0, 2, 1], [0, 0, 2], [0, 1, 1]]) {
    const g = tmp();
    fs.writeFileSync(g, Buffer.concat([o.subarray(0, 4), ...order.map(rec)]));
    await rejectsCode(vc.verifyFile(key, ID, 'bin', g), 'CORRUPT');
  }
});

test('wrong key is rejected', async () => {
  const { f } = await enc(crypto.randomBytes(1000));
  await rejectsCode(vc.decryptAll(crypto.randomBytes(32), ID, 'bin', f), 'CORRUPT');
});

test('cross-item and cross-kind swaps are rejected', async () => {
  const data = crypto.randomBytes(CHUNK + 10);
  const { f } = await enc(data, ID, 'bin');
  await rejectsCode(vc.decryptAll(key, ID2, 'bin', f), 'CORRUPT');
  await rejectsCode(vc.decryptAll(key, ID, 'thm', f), 'CORRUPT');
  await rejectsCode(vc.decryptAll(key, ID, 'meta', f), 'CORRUPT');
  // splice a chunk from another item's file with identical layout
  const other = await enc(data, ID2, 'bin');
  const a = fs.readFileSync(f), b = fs.readFileSync(other.f);
  const g = tmp();
  fs.writeFileSync(g, Buffer.concat([a.subarray(0, 4 + REC), b.subarray(4 + REC)]));
  await rejectsCode(vc.verifyFile(key, ID, 'bin', g), 'CORRUPT');
});

test('bad magic, ids and kinds are rejected', async () => {
  const { f } = await enc(Buffer.from('hello'));
  const bad = fs.readFileSync(f);
  bad[0] = 0x58;
  const g = tmp();
  fs.writeFileSync(g, bad);
  await rejectsCode(vc.decryptAll(key, ID, 'bin', g), 'CORRUPT');
  for (const id of ['../../etc/passwd', '', 'x'.repeat(36), ID.toUpperCase(), ID + '/..']) {
    await rejectsCode(vc.encryptBytes(key, id, 'bin', Buffer.from('x'), tmp()), 'BAD_ID');
    await rejectsCode(vc.Reader.open(key, id, 'bin', f), 'BAD_ID');
  }
  await rejectsCode(vc.encryptBytes(key, ID, 'nope', Buffer.from('x'), tmp()), 'BAD_KIND');
});

test('a locked (function) key stops encryption and decryption', async () => {
  let live = Buffer.from(key);
  const getKey = () => live;
  const { f } = await enc(crypto.randomBytes(2 * CHUNK + 5), ID, 'bin', getKey);
  const r = await vc.Reader.open(getKey, ID, 'bin', f);
  await r.chunk(0);
  live.fill(0); live = null; // lock
  await rejectsCode(r.chunk(1), 'LOCKED');
  await r.close();
  const out = tmp();
  await rejectsCode(vc.encryptBytes(getKey, ID, 'bin', Buffer.from('secret'), out), 'LOCKED');
  assert.ok(!fs.existsSync(out) && !fs.existsSync(out + '.tmp'));
});

test('failed encryption leaves no partial file', async () => {
  const out = tmp();
  async function* failing() { yield crypto.randomBytes(CHUNK + 5); throw new Error('disk gone'); }
  await assert.rejects(vc.encryptStream(key, ID, 'bin', failing(), out), /disk gone/);
  assert.ok(!fs.existsSync(out) && !fs.existsSync(out + '.tmp'));
});

test('decryptAll refuses oversized files', async () => {
  const { f } = await enc(crypto.randomBytes(CHUNK + 1));
  await rejectsCode(vc.decryptAll(key, ID, 'bin', f, CHUNK), 'TOO_BIG');
});

// ---------- key file ----------

const PW = 'correct horse battery';
// Stand-in for DPAPI/Keychain: XOR with a per-"account" secret plus a check byte.
const fakeOs = secret => ({
  encrypt: b => Buffer.concat([Buffer.from([0xA5]), Buffer.from(b.map((x, i) => x ^ secret[i % secret.length]))]),
  decrypt: b => {
    const out = Buffer.from(b.subarray(1).map((x, i) => x ^ secret[i % secret.length]));
    if (b[0] !== 0xA5 || out.length !== 60) throw new Error('os decrypt failed');
    return out;
  },
});

test('password rules', async () => {
  await rejectsCode(vc.createKeyFile('short', null), 'WEAK_PASSWORD');
  await rejectsCode(vc.createKeyFile('123456789', null), 'WEAK_PASSWORD');
  await rejectsCode(vc.createKeyFile('x'.repeat(2000), null), 'BAD_PASSWORD');
  await rejectsCode(vc.createKeyFile(12345678901, null), 'BAD_PASSWORD');
  assert.equal(vc.MIN_PASSWORD, 10);
});

test('key wrap / unwrap with password only', async () => {
  const { dataKey, keyFile } = await vc.createKeyFile(PW, null);
  assert.equal(dataKey.length, 32);
  assert.deepEqual(keyFile.layers, ['password']);
  assert.deepEqual([keyFile.kdf.N, keyFile.kdf.r, keyFile.kdf.p], [1 << 17, 8, 1]);
  assert.equal(Buffer.from(keyFile.kdf.salt, 'base64').length, 32);
  const json = JSON.parse(JSON.stringify(keyFile));
  assert.ok(!JSON.stringify(keyFile).includes(dataKey.toString('base64')));
  assert.ok((await vc.openKeyFile(json, PW, null)).equals(dataKey));
  await rejectsCode(vc.openKeyFile(json, PW + 'x', null), 'WRONG_PASSWORD');
  await rejectsCode(vc.openKeyFile(json, '', null), 'WRONG_PASSWORD');
  await rejectsCode(vc.openKeyFile(json, PW.toUpperCase(), null), 'WRONG_PASSWORD');
});

test('two vaults with the same password get different keys and salts', async () => {
  const a = await vc.createKeyFile(PW, null);
  const b = await vc.createKeyFile(PW, null);
  assert.ok(!a.dataKey.equals(b.dataKey));
  assert.notEqual(a.keyFile.kdf.salt, b.keyFile.kdf.salt);
});

test('key wrap / unwrap with OS layer', async () => {
  const mine = fakeOs(crypto.randomBytes(16));
  const theirs = fakeOs(crypto.randomBytes(16));
  const { dataKey, keyFile } = await vc.createKeyFile(PW, mine);
  assert.deepEqual(keyFile.layers, ['password', 'os']);
  assert.ok((await vc.openKeyFile(keyFile, PW, mine)).equals(dataKey));
  await rejectsCode(vc.openKeyFile(keyFile, PW + '!', mine), 'WRONG_PASSWORD');
  // Copied to another machine/account: useless even with the right password.
  await rejectsCode(vc.openKeyFile(keyFile, PW, null), 'OS_LAYER');
  await assert.rejects(vc.openKeyFile(keyFile, PW, theirs), e => ['WRONG_PASSWORD', 'OS_LAYER', 'BAD_KEYFILE'].includes(e.code));
});

test('tampered key files are rejected', async () => {
  const { keyFile } = await vc.createKeyFile(PW, null);
  const mut = fn => { const k = JSON.parse(JSON.stringify(keyFile)); fn(k); return k; };
  const flip = s => { const b = Buffer.from(s, 'base64'); b[5] ^= 1; return b.toString('base64'); };
  await rejectsCode(vc.openKeyFile(mut(k => { k.wrapped = flip(k.wrapped); }), PW, null), 'WRONG_PASSWORD');
  await rejectsCode(vc.openKeyFile(mut(k => { k.kdf.salt = flip(k.kdf.salt); }), PW, null), 'WRONG_PASSWORD');
  await rejectsCode(vc.openKeyFile(mut(k => { k.kdf.N = 1 << 16; }), PW, null), 'WRONG_PASSWORD');
  await rejectsCode(vc.openKeyFile(mut(k => { k.kdf.N = 1024; }), PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile(mut(k => { k.kdf.N = 2 ** 30; }), PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile(mut(k => { k.kdf.r = 1; }), PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile(mut(k => { k.layers = []; }), PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile(mut(k => { k.v = 2; }), PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile(mut(k => { k.wrapped = 'AAAA'; }), PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile(null, PW, null), 'BAD_KEYFILE');
  await rejectsCode(vc.openKeyFile('{}', PW, null), 'BAD_KEYFILE');
});

test('writeFileAtomic replaces content and leaves no temp file', async () => {
  const f = path.join(dir, 'key.json');
  await vc.writeFileAtomic(f, 'one');
  await vc.writeFileAtomic(f, 'two');
  assert.equal(fs.readFileSync(f, 'utf8'), 'two');
  assert.ok(!fs.existsSync(f + '.tmp'));
});
