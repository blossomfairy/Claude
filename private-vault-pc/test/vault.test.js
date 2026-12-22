'use strict';
// Store-level regression tests (plain Node, no Electron): lock/unlock races, safe removal of originals,
// wipe completion, error reasons, and the Windows "Local State" backup.
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vc = require('../src/vaultcrypto');
const { Vault, importFailReason } = require('../src/vault');
const { BACKUP, backupLocalState, restoreLocalState } = require('../src/osstate');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-vault-'));
test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
const PASSWORD = 'correct horse battery staple';
let n = 0;
const fresh = () => path.join(dir, `v${n++}`);
const sleep = ms => new Promise(r => setTimeout(r, ms));

// One unlocked vault shared by the import tests (scrypt at full strength is slow).
let shared;
async function sharedVault() {
  if (!shared) {
    shared = new Vault(fresh());
    shared.init();
    await shared.create(PASSWORD);
  }
  return shared;
}
function source(name, bytes) {
  const d = path.join(dir, `src${n++}`);
  fs.mkdirSync(d);
  const p = path.join(d, name);
  fs.writeFileSync(p, bytes);
  return p;
}
const stored = async (v, id) => vc.decryptAll(v.getKey, id, 'bin', v.file(id, 'bin'));

test('SEC-5: a lock during the unlock key derivation is not lost', async () => {
  const v = new Vault(fresh());
  v.init();
  await v.create(PASSWORD);
  v.lock();
  const pending = v.unlock(PASSWORD);
  await sleep(20);
  assert.equal(v.busyKdf, true, 'the KDF must still be running for this test to mean anything');
  v.lock(); // what main.js does on lock-screen / suspend / minimize, key or no key
  const r = await pending;
  assert.equal(r.ok, false);
  assert.equal(r.code, 'LOCKED');
  assert.equal(v.unlocked, false);
  assert.equal(v.key, null);
  assert.deepEqual(await v.unlock(PASSWORD), { ok: true }); // an undisturbed unlock still works
  assert.equal(v.unlocked, true);
});

test('SEC-5: a lock during vault creation leaves a created but locked vault', async () => {
  const v = new Vault(fresh());
  v.init();
  const pending = v.create(PASSWORD);
  await sleep(20);
  assert.equal(v.busyKdf, true);
  v.lock();
  await assert.rejects(pending, e => e.code === 'LOCKED');
  assert.equal(v.unlocked, false);
  assert.equal(v.exists, true);
  assert.deepEqual(await v.unlock(PASSWORD), { ok: true });
});

test('remove original: normal case destroys the file after a verified, flushed import; all phases report progress', async () => {
  const v = await sharedVault();
  const data = crypto.randomBytes(3 * vc.CHUNK + 123);
  const p = source('a.png', data);
  const phases = new Set();
  const r = await v.importFile(p, true, (_d, _t, phase) => phases.add(phase));
  assert.equal(r.removed, true);
  assert.ok(!fs.existsSync(p));
  assert.ok((await stored(v, r.id)).equals(data));
  assert.deepEqual([...phases].sort(), ['encrypt', 'remove', 'verify']); // F1: keep-alive in every phase
});

test('F1: verify and remove phases call the progress callback once per chunk', async () => {
  const v = await sharedVault();
  const p = source('b.png', crypto.randomBytes(4 * vc.CHUNK));
  const count = { encrypt: 0, verify: 0, remove: 0 };
  await v.importFile(p, true, (_d, _t, phase) => { count[phase]++; });
  assert.deepEqual(count, { encrypt: 4, verify: 4, remove: 4 });
});

test('SEC-3: a source that grows during the import is kept', async () => {
  const v = await sharedVault();
  const p = source('grow.mp4', crypto.randomBytes(1000));
  let grown = false;
  const r = await v.importFile(p, true, (_d, _t, phase) => {
    if (phase === 'verify' && !grown) { grown = true; fs.appendFileSync(p, crypto.randomBytes(5000)); }
  });
  assert.equal(grown, true);
  assert.equal(r.removed, false);
  assert.equal(r.removeError, 'CHANGED');
  assert.equal(fs.statSync(p).size, 6000, 'original must be untouched');
  assert.equal((await stored(v, r.id)).length, 1000);
});

test('SEC-3: a source rewritten in place (same size, same mtime) is kept', async () => {
  const v = await sharedVault();
  const p = source('same.png', crypto.randomBytes(5000));
  const st = fs.statSync(p);
  const other = crypto.randomBytes(5000);
  let done = false;
  const r = await v.importFile(p, true, (_d, _t, phase) => {
    if (phase === 'verify' && !done) { done = true; fs.writeFileSync(p, other); fs.utimesSync(p, st.atime, st.mtime); }
  });
  assert.equal(r.removed, false);
  assert.equal(r.removeError, 'CHANGED');
  assert.ok(fs.readFileSync(p).equals(other));
});

test('SEC-3: a path swapped to another file during the import is kept', async () => {
  const v = await sharedVault();
  const data = crypto.randomBytes(2000);
  const p = source('swap.png', data);
  const intruder = crypto.randomBytes(2000);
  let done = false;
  const r = await v.importFile(p, true, (_d, _t, phase) => {
    if (phase === 'verify' && !done) { done = true; fs.renameSync(p, p + '.moved'); fs.writeFileSync(p, intruder); }
  });
  assert.equal(r.removed, false);
  assert.equal(r.removeError, 'CHANGED');
  assert.ok(fs.readFileSync(p).equals(intruder), 'the file that was never imported must survive');
  assert.ok(fs.readFileSync(p + '.moved').equals(data));
  assert.ok((await stored(v, r.id)).equals(data));
});

test('SEC-3: a source truncated after reading is kept; without removal nothing is touched', async () => {
  const v = await sharedVault();
  const p = source('cut.png', crypto.randomBytes(3000));
  let done = false;
  const r = await v.importFile(p, true, (_d, _t, phase) => {
    if (phase === 'verify' && !done) { done = true; fs.truncateSync(p, 10); }
  });
  assert.equal(r.removed, false);
  assert.equal(fs.statSync(p).size, 10);
  const keep = crypto.randomBytes(100);
  const q = source('keep.png', keep);
  assert.equal((await v.importFile(q, false)).removed, null);
  assert.ok(fs.readFileSync(q).equals(keep));
});

test('SEC-7: makeDurable flushes files and directory; fails loudly for a missing file', async () => {
  const f = path.join(dir, 'durable.bin');
  fs.writeFileSync(f, 'x');
  await vc.makeDurable([f]);
  await assert.rejects(vc.makeDurable([path.join(dir, 'nope.bin')]), e => e.code === 'ENOENT');
});

test('a lock during verification discards the import and keeps the original', async () => {
  const v = new Vault(fresh());
  v.init();
  await v.create(PASSWORD);
  const data = crypto.randomBytes(2 * vc.CHUNK);
  const p = source('locked.png', data);
  await assert.rejects(v.importFile(p, true, (_d, _t, phase) => { if (phase === 'verify') v.lock(); }), e => e.code === 'LOCKED');
  assert.ok(fs.readFileSync(p).equals(data));
  assert.deepEqual(fs.readdirSync(v.items), []);
});

test('F2: wipe falls back to deleting file by file; a stubborn file gives WIPE_INCOMPLETE and the next start finishes', async () => {
  const fsp = fs.promises;
  const realRm = fsp.rm, realUnlink = fsp.unlink;
  const v = new Vault(fresh());
  v.init();
  await v.create(PASSWORD);
  const a = await v.importFile(source('w1.png', crypto.randomBytes(500)), false);
  const b = await v.importFile(source('w2.png', crypto.randomBytes(500)), false);
  const stuck = v.file(b.id, 'meta');
  fsp.rm = async (p, o) => { if (o && o.recursive) throw Object.assign(new Error('busy'), { code: 'EBUSY' }); return realRm(p, o); };
  fsp.unlink = async p => { if (p === stuck) throw Object.assign(new Error('busy'), { code: 'EBUSY' }); return realUnlink(p); };
  try {
    await assert.rejects(v.wipe(), e => e.code === 'WIPE_INCOMPLETE');
  } finally {
    fsp.rm = realRm; fsp.unlink = realUnlink;
  }
  assert.equal(v.exists, false, 'the key file goes first');
  assert.equal(v.unlocked, false);
  assert.ok(!fs.existsSync(v.file(a.id, 'bin')), 'everything deletable was deleted');
  assert.ok(fs.existsSync(stuck));
  const again = new Vault(v.root);
  again.init(); // restart: no key file => leftovers are removed
  assert.deepEqual(fs.readdirSync(again.items), []);

  // fallback path with nothing stuck completes normally
  const v2 = new Vault(fresh());
  v2.init();
  await v2.create(PASSWORD);
  await v2.importFile(source('w3.png', crypto.randomBytes(500)), false);
  fsp.rm = async (p, o) => { if (o && o.recursive) throw Object.assign(new Error('busy'), { code: 'EBUSY' }); return realRm(p, o); };
  try { await v2.wipe(); } finally { fsp.rm = realRm; }
  assert.equal(v2.exists, false);
  assert.deepEqual(fs.readdirSync(v2.items), []);
});

test('init keeps items when the key file exists', async () => {
  const v = await sharedVault();
  const before = fs.readdirSync(v.items).length;
  assert.ok(before > 0);
  new Vault(v.root).init();
  assert.equal(fs.readdirSync(v.items).length, before);
});

test('F4: failure reasons name the real cause and never a path', () => {
  const e = code => Object.assign(new Error('/secret/path/x.png'), { code });
  assert.equal(importFailReason(e('ENOSPC')), 'not enough disk space for the vault');
  assert.equal(importFailReason(e('ENOENT')), 'file not found');
  for (const c of ['EACCES', 'EPERM', 'EBUSY']) assert.equal(importFailReason(e(c)), 'file is in use or access was denied');
  assert.equal(importFailReason(e('EWHATEVER')), 'could not be read or stored');
  assert.equal(importFailReason(new vc.VaultError('BAD_TYPE', 'not a supported photo or video file')), 'not a supported photo or video file');
});

test('SEC-6: Local State is backed up into the vault folder and restored when lost or replaced', () => {
  const ud = fresh(), root = path.join(ud, 'vault');
  fs.mkdirSync(root, { recursive: true });
  const live = path.join(ud, 'Local State'), bak = path.join(root, BACKUP);
  const state = key => JSON.stringify({ os_crypt: { encrypted_key: key }, other: 1 });

  assert.equal(backupLocalState(ud, root), 'none');             // no Local State at all
  fs.writeFileSync(live, JSON.stringify({ other: 1 }));
  assert.equal(backupLocalState(ud, root), 'none');             // no OS key in it (Linux/macOS, or not written yet)
  assert.ok(!fs.existsSync(bak));
  fs.writeFileSync(live, state('KEY-A'));
  assert.equal(backupLocalState(ud, root), 'saved');
  assert.equal(backupLocalState(ud, root), 'current');
  assert.equal(fs.readFileSync(bak, 'utf8'), state('KEY-A'));

  // not restored unless the vault really uses the OS layer
  fs.rmSync(live);
  assert.equal(restoreLocalState(ud, root), 'skip');
  fs.writeFileSync(path.join(root, 'key.json'), JSON.stringify({ layers: ['password'] }));
  assert.equal(restoreLocalState(ud, root), 'skip');
  fs.writeFileSync(path.join(root, 'key.json'), JSON.stringify({ layers: ['password', 'os'] }));
  assert.equal(restoreLocalState(ud, root), 'restored');        // deleted
  assert.equal(fs.readFileSync(live, 'utf8'), state('KEY-A'));
  assert.equal(restoreLocalState(ud, root), 'ok');
  fs.writeFileSync(live, state('KEY-B'));                       // reset by Chromium / a cleaner: new key
  assert.equal(restoreLocalState(ud, root), 'restored');
  assert.equal(fs.readFileSync(live, 'utf8'), state('KEY-A'));
  fs.writeFileSync(live, '{ broken');
  assert.equal(restoreLocalState(ud, root), 'restored');
  // a damaged Local State never overwrites a good backup
  fs.writeFileSync(live, '{ broken');
  assert.equal(backupLocalState(ud, root), 'none');
  assert.equal(fs.readFileSync(bak, 'utf8'), state('KEY-A'));
  assert.ok(!fs.existsSync(bak + '.tmp') && !fs.existsSync(live + '.tmp'));
});

test('SEC-6: the OS-layer error names the Local State cause', async () => {
  const layer = { encrypt: b => Buffer.concat([Buffer.from('OS'), b]), decrypt: () => { throw new Error('dpapi'); } };
  const { keyFile } = await vc.createKeyFile(PASSWORD, layer, { N: 1 << 15, r: 8, p: 1 });
  await assert.rejects(vc.openKeyFile(keyFile, PASSWORD, layer), e => e.code === 'OS_LAYER' && /Local State/.test(e.message));
  await assert.rejects(vc.openKeyFile(keyFile, PASSWORD, null), e => e.code === 'OS_LAYER');
});

test('verifyPassword (sharing re-check): right/wrong while open, same delay as unlock, never while locked', async () => {
  const v = new Vault(fresh());
  v.init();
  await v.create(PASSWORD);
  assert.deepEqual(await v.verifyPassword(PASSWORD), { ok: true });
  const w = await v.verifyPassword('wrong password 123');
  assert.equal(w.code, 'WRONG_PASSWORD');
  assert.equal((await v.verifyPassword(PASSWORD)).code, 'WAIT', 'a wrong re-check delays further guesses');
  assert.ok(v.waitMs() > 0 && v.unlocked, 'the vault stays open');
  await sleep(1050);
  assert.deepEqual(await v.verifyPassword(PASSWORD), { ok: true });
  assert.equal(v.waitMs(), 0, 'the right password clears the delay');
  v.lock();
  await assert.rejects(v.verifyPassword(PASSWORD), { code: 'LOCKED' });
});
