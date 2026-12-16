'use strict';
// Sharing identity (two P-256 key pairs) and confirmed contacts, stored in <vault>/share.pvd encrypted under the
// vault data key (same PVD1 format as the media). Usable only while unlocked: the decrypted keys are cached in
// memory and zeroed on every lock; a wipe deletes the file with the rest of the vault. No Electron imports.
const crypto = require('node:crypto');
const fs = require('node:fs');
const fsp = fs.promises;
const path = require('node:path');
const vc = require('./vaultcrypto');
const P = require('./pvshare');
const { VaultError, CHUNK } = vc;

const SHARE_ID = '00000000-0000-4000-8000-000000000000'; // fixed id for the AAD of this one file
const FILE = 'share.pvd';
// Version marker: the last version number written to share.pvd, MACed with the data key. It lets the app notice
// (not prevent) an older copy of share.pvd being put back (e.g. to restore a removed contact) or share.pvd being
// deleted. Someone who can also put back an old marker is not detected: see the README limits.
const MARKER = 'share.ver';
const MAX_CONTACTS = 1000;
const DEFAULT_NAME = 'Private Vault PC';
const CONTACT_ID_RE = /^[0-9a-f]{32}$/;

const contactId = (agreePub, signPub) => crypto.createHash('sha256').update(agreePub).update(signPub).digest('hex').slice(0, 32);

function checkName(name) {
  if (typeof name !== 'string') throw new VaultError('BAD_NAME', 'name must be text');
  const n = name.trim();
  if (!n || /[\u0000-\u001f\u007f]/.test(n)) throw new VaultError('BAD_NAME', 'enter a name without control characters');
  if (Buffer.byteLength(n, 'utf8') > P.MAX_NAME) throw new VaultError('BAD_NAME', `name too long (at most ${P.MAX_NAME} bytes)`);
  return n;
}

// plaintext: u32 jsonLen || json (public data only) || agreePriv(32) || signPriv(32)
function serialize(st) {
  const json = Buffer.from(JSON.stringify({
    v: 1, version: st.version || 0, changed: st.changed || 0, notice: st.notice || null, name: st.name, agreePub: st.agree.pub.toString('base64'), signPub: st.sign.pub.toString('base64'),
    contacts: st.contacts.map(c => ({ agreePub: c.agreePub.toString('base64'), signPub: c.signPub.toString('base64'), name: c.name, codeName: c.codeName, added: c.added })),
  }), 'utf8');
  const len = Buffer.alloc(4);
  len.writeUInt32BE(json.length);
  return Buffer.concat([len, json, st.agree.priv, st.sign.priv]);
}
function parse(plain) {
  const bad = () => new VaultError('BAD_SHARE_FILE', 'the sharing keys are damaged');
  if (plain.length < 4 + 64) throw bad();
  const n = plain.readUInt32BE(0);
  if (plain.length !== 4 + n + 64) throw bad();
  let j;
  try { j = JSON.parse(plain.subarray(4, 4 + n).toString('utf8')); } catch { throw bad(); }
  if (!j || j.v !== 1 || !Array.isArray(j.contacts)) throw bad();
  const pub = s => { const b = Buffer.from(String(s), 'base64'); P.pubToKeyObject(b); return b; };
  try {
    return {
      version: Number.isSafeInteger(j.version) && j.version >= 0 ? j.version : 0,
      changed: Number(j.changed) || 0,
      notice: j.notice === 'missing' ? 'missing' : null,
      name: String(j.name || DEFAULT_NAME),
      agree: { pub: pub(j.agreePub), priv: Buffer.from(plain.subarray(4 + n, 4 + n + 32)) },
      sign: { pub: pub(j.signPub), priv: Buffer.from(plain.subarray(4 + n + 32)) },
      contacts: j.contacts.map(c => ({ agreePub: pub(c.agreePub), signPub: pub(c.signPub), name: String(c.name || ''), codeName: String(c.codeName || c.name || ''), added: Number(c.added) || 0 })),
    };
  } catch {
    throw bad();
  }
}

class ShareStore {
  constructor(vault) {
    this.vault = vault;
    this.path = path.join(vault.root, FILE);
    this.markerPath = path.join(vault.root, MARKER);
    this.state = null;
    this.stateGen = -1;
    this.chain = Promise.resolve(); // serializes load/save so two requests cannot create two identities
    vault.lockHooks.push(() => this.forget());
  }

  forget() {
    if (this.state) { this.state.agree.priv.fill(0); this.state.sign.priv.fill(0); }
    this.state = null;
    this.stateGen = -1;
  }

  serial(fn) {
    const run = this.chain.then(fn, fn);
    this.chain = run.catch(() => {});
    return run;
  }

  alive(gen) { if (this.vault.gen !== gen || !this.vault.unlocked) throw new VaultError('LOCKED', 'vault is locked'); }

  /** Decrypts (or, on first use, creates) the identity and contacts. */
  load() {
    return this.serial(async () => {
      this.vault.requireKey();
      const gen = this.vault.gen;
      if (this.state && this.stateGen === gen) return this.state;
      let st;
      const marker = this.readMarker();
      if (fs.existsSync(this.path)) {
        const plain = await vc.decryptAll(this.vault.getKey, SHARE_ID, 'idk', this.path, 4 * CHUNK);
        try { st = parse(plain); } finally { plain.fill(0); }
        // older than the last version this vault wrote, marker removed or forged: tell the owner
        st.rolledBack = marker === 'bad' || (marker === null && st.version > 0) || (typeof marker === 'number' && st.version < marker);
        st.minVersion = typeof marker === 'number' ? marker : 0;
      } else {
        // A marker without share.pvd means the sharing keys existed and were deleted: a new identity is made
        // (the vault must stay usable) but the owner is told, instead of it happening silently.
        st = { name: DEFAULT_NAME, agree: P.newKeyPair(), sign: P.newKeyPair(), contacts: [], version: 0, notice: marker === null ? null : 'missing' };
        st.minVersion = typeof marker === 'number' ? marker : 0;
        await this.write(st, gen);
      }
      if (this.vault.gen !== gen) { st.agree.priv.fill(0); st.sign.priv.fill(0); throw new VaultError('LOCKED', 'vault is locked'); }
      this.state = st;
      this.stateGen = gen;
      return st;
    });
  }

  markerMac(v) {
    return crypto.createHmac('sha256', this.vault.getKey()).update(`PV-share-version\0${v}`).digest('hex');
  }
  /** null = no marker; 'bad' = present but not made with this vault's key; otherwise the version number. */
  readMarker() {
    let raw;
    try { raw = fs.readFileSync(this.markerPath, 'utf8'); } catch { return null; }
    try {
      const m = JSON.parse(raw);
      if (!Number.isSafeInteger(m.v) || m.v < 0 || typeof m.mac !== 'string') return 'bad';
      const a = Buffer.from(m.mac, 'hex'), b = Buffer.from(this.markerMac(m.v), 'hex');
      return a.length === b.length && crypto.timingSafeEqual(a, b) ? m.v : 'bad';
    } catch {
      return 'bad';
    }
  }

  async write(st, gen) {
    this.alive(gen);
    st.version = Math.max(st.version || 0, st.minVersion || 0) + 1;
    st.changed = Date.now();
    const plain = serialize(st);
    try {
      await vc.encryptBytes(this.vault.getKey, SHARE_ID, 'idk', plain, this.path);
      await vc.writeFileAtomic(this.markerPath, JSON.stringify({ v: st.version, mac: this.markerMac(st.version) }));
      await vc.syncDir(path.dirname(this.path));
    } finally {
      plain.fill(0);
    }
    st.minVersion = st.version;
    this.alive(gen);
  }

  async update(fn) {
    const st = await this.load();
    const gen = this.stateGen;
    return this.serial(async () => {
      this.alive(gen);
      const r = fn(st);
      st.notice = null;      // the owner has seen the Sharing screen and changed something
      st.rolledBack = false;
      await this.write(st, gen);
      return r;
    });
  }

  ownId(st) { return Buffer.concat([st.agree.pub, st.sign.pub]); }

  async identity() {
    const st = await this.load();
    return {
      string: P.encodeIdentity(st.agree.pub, st.sign.pub, st.name), name: st.name, isDefaultName: st.name === DEFAULT_NAME,
      changed: st.changed || 0, warning: st.notice === 'missing' ? 'missing' : (st.rolledBack ? 'rollback' : null),
    };
  }

  async setName(name) {
    const n = checkName(name);
    return this.update(st => { st.name = n; });
  }

  summary(st, c) {
    return { id: contactId(c.agreePub, c.signPub), name: c.name, codeName: c.codeName, safetyCode: P.safetyCode(this.ownId(st), Buffer.concat([c.agreePub, c.signPub])), added: c.added };
  }

  /** Decodes another vault's code and returns what the two people must compare. Stores nothing. */
  async preview(idString) {
    const st = await this.load();
    if (typeof idString !== 'string') throw new VaultError('BAD_ARGS', 'bad vault code');
    const d = P.decodeIdentity(idString.trim());
    if (d.agreePub.equals(st.agree.pub) || d.signPub.equals(st.sign.pub)) throw new VaultError('OWN_CODE', 'This is your own vault code.');
    const known = st.contacts.find(c => c.signPub.equals(d.signPub) || c.agreePub.equals(d.agreePub));
    return { name: d.name, safetyCode: P.safetyCode(this.ownId(st), Buffer.concat([d.agreePub, d.signPub])), known: !!known };
  }

  /** The local label for a new contact: given by the person, unique among the contacts (case-insensitive). */
  checkLabel(st, label) {
    const n = checkName(label);
    if ([...n].length > 64) throw new VaultError('BAD_NAME', 'name too long (at most 64 characters)');
    const k = n.toLowerCase();
    if (st.contacts.some(c => c.name.toLowerCase() === k)) throw new VaultError('LABEL_USED', `You already have a contact called "${n}". Choose another name for this one.`);
    return n;
  }

  /** The label a new contact would get (default: the name in its code); throws if invalid or already used. */
  async labelFor(label, codeName) {
    const st = await this.load();
    return this.checkLabel(st, label === undefined || label === null || label.trim() === '' ? ([...String(codeName || '')].slice(0, 64).join('').trim() || 'Unnamed vault') : label);
  }

  async safetyCodeFor(contact) {
    return this.summary(await this.load(), contact).safetyCode;
  }

  /**
   * Stores a contact under a local label. Only called by the main process after the person confirmed, in a
   * native dialog that shows the safety code computed here, that the codes match on both screens.
   * expectSafetyCode: the code that was shown; the contact is refused if the string now gives another one.
   */
  async addContact(idString, label, expectSafetyCode) {
    const p = await this.preview(idString); // same validation, own-code check
    if (typeof expectSafetyCode !== 'string' || expectSafetyCode !== p.safetyCode) throw new VaultError('MISMATCH', 'This is not the vault code whose safety code was shown. Check the code again.');
    const d = P.decodeIdentity(idString.trim());
    return this.update(st => {
      if (st.contacts.some(c => c.signPub.equals(d.signPub) || c.agreePub.equals(d.agreePub))) throw new VaultError('EXISTS', 'This vault is already a contact.');
      if (st.contacts.length >= MAX_CONTACTS) throw new VaultError('FULL', 'too many contacts');
      const name = this.checkLabel(st, label === undefined || label === null || label.trim() === '' ? ([...d.name].slice(0, 64).join('').trim() || 'Unnamed vault') : label);
      const c = { agreePub: d.agreePub, signPub: d.signPub, name, codeName: d.name, added: Date.now() };
      st.contacts.push(c);
      return this.summary(st, c);
    });
  }

  async contacts() {
    const st = await this.load();
    return st.contacts.map(c => this.summary(st, c));
  }

  async removeContact(id) {
    if (typeof id !== 'string' || !CONTACT_ID_RE.test(id)) throw new VaultError('BAD_ARGS', 'bad contact id');
    return this.update(st => {
      const i = st.contacts.findIndex(c => contactId(c.agreePub, c.signPub) === id);
      if (i < 0) throw new VaultError('NOT_FOUND', 'no such contact');
      st.contacts.splice(i, 1);
    });
  }

  async findContact(id) {
    if (typeof id !== 'string' || !CONTACT_ID_RE.test(id)) throw new VaultError('BAD_ARGS', 'bad contact id');
    const st = await this.load();
    const c = st.contacts.find(x => contactId(x.agreePub, x.signPub) === id);
    if (!c) throw new VaultError('NOT_FOUND', 'no such contact');
    return c;
  }

  /**
   * Seals one vault item for a contact into outPath (ciphertext only), streaming chunk by chunk from the
   * encrypted item. Written to a temporary name next to outPath and renamed when complete; removed on failure.
   */
  async send(itemId, contact, outPath, onProgress = () => {}) {
    const st = await this.load();
    const gen = this.stateGen;
    const meta = await this.vault.itemMeta(itemId);
    const reader = await this.vault.openMedia(itemId);
    const tmp = `${outPath}.${crypto.randomBytes(6).toString('hex')}.part`;
    let fh = null;
    try {
      fh = await fsp.open(tmp, 'wx', 0o600);
      const total = reader.size;
      const alive = () => this.alive(gen);
      const source = (async function* () {
        for (let i = 0; i < reader.chunkCount; i++) {
          alive();
          const c = await reader.chunk(i);
          onProgress(Math.min(total, (i + 1) * CHUNK), total);
          yield Buffer.from(c); // the reader reuses (and zeroes) its buffer on the next call
        }
      })();
      const write = async b => { let o = 0; while (o < b.length) o += (await fh.write(b, o, b.length - o)).bytesWritten; };
      await P.sealStream({ senderSign: st.sign, recipientAgreePub: contact.agreePub, meta: { mime: meta.mime, name: meta.name, added: meta.added, ...(meta.rot ? { rot: meta.rot } : {}) }, source, write });
      alive();
      await fh.sync();
      await fh.close();
      fh = null;
      await fsp.rename(tmp, outPath);
      return { size: (await fsp.stat(outPath)).size };
    } catch (e) {
      if (fh) await fh.close().catch(() => {});
      await fsp.rm(tmp, { force: true }).catch(() => {});
      throw e;
    } finally {
      await reader.close();
    }
  }

  /**
   * Opens a .pvshare: every check of SHARE_FORMAT.md section 4 in order, decrypting straight into the vault's
   * own encrypted storage. On any failure nothing of the item remains. Returns { id, name, from }.
   */
  async receive(filePath, onProgress = () => {}) {
    const st = await this.load();
    const fh = await fsp.open(filePath, 'r');
    try {
      const st2 = await fh.stat();
      if (!st2.isFile()) throw new VaultError('BAD_FILE', 'not a regular file');
      const reader = P.fileReader(fh, st2.size);
      let sender = null;
      const hdr = await P.openHeader(reader, {
        recipientAgree: st.agree,
        isTrustedSender: pub => { sender = st.contacts.find(c => c.signPub.equals(pub)) || null; return !!sender; },
      });
      const out = {};
      const id = await this.vault.storeStream(P.openBody(reader, hdr, out),
        () => ({ name: out.meta.name || 'Received item', mime: out.meta.mime, added: Date.now(), rot: out.meta.rot }), onProgress);
      return { id, name: out.meta.name, from: sender.name };
    } finally {
      await fh.close().catch(() => {});
    }
  }
}

module.exports = { ShareStore, SHARE_ID, FILE, MARKER, DEFAULT_NAME, contactId, checkName, serialize, parse };
