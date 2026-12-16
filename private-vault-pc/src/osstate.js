'use strict';
// Windows only matters here: Electron's safeStorage does not hand the data to DPAPI directly. It encrypts
// with a random AES key that is DPAPI-wrapped and kept in <userData>/Local State (os_crypt.encrypted_key).
// If that file is deleted or reset, a vault with the OS key layer can never be opened again. So a copy of
// the file (already DPAPI-protected, useless to another account) is kept inside the vault folder and put
// back at startup when Local State is missing or carries a different key. No Electron imports.
const fs = require('node:fs');
const path = require('node:path');

const BACKUP = 'os-state.bak';
const MAX = 4 * 1024 * 1024;

function osKeyOf(file) {
  try {
    if (fs.statSync(file).size > MAX) return null;
    const k = JSON.parse(fs.readFileSync(file, 'utf8')).os_crypt.encrypted_key;
    return typeof k === 'string' && k.length > 0 ? k : null;
  } catch {
    return null;
  }
}

function copyAtomic(from, to) {
  const tmp = to + '.tmp';
  const data = fs.readFileSync(from);
  const fd = fs.openSync(tmp, 'w', 0o600);
  try { fs.writeSync(fd, data); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
  fs.renameSync(tmp, to);
}

/**
 * Call right after a successful create/unlock (the key in Local State is then known to be the working one).
 * Returns 'saved' | 'current' | 'none' (Local State has no OS key, e.g. not Windows or not yet written).
 */
function backupLocalState(userData, vaultRoot) {
  try {
    const live = path.join(userData, 'Local State');
    const key = osKeyOf(live);
    if (!key) return 'none';
    const bak = path.join(vaultRoot, BACKUP);
    if (osKeyOf(bak) === key) return 'current';
    copyAtomic(live, bak);
    return 'saved';
  } catch {
    return 'none';
  }
}

/**
 * Call synchronously at startup, before Electron reads Local State (i.e. before app 'ready').
 * Only acts when the vault's key file uses the OS layer and a backup exists.
 * Returns 'restored' | 'ok' | 'skip'.
 */
function restoreLocalState(userData, vaultRoot) {
  try {
    const layers = JSON.parse(fs.readFileSync(path.join(vaultRoot, 'key.json'), 'utf8')).layers;
    if (!Array.isArray(layers) || !layers.includes('os')) return 'skip';
    const bak = path.join(vaultRoot, BACKUP);
    const want = osKeyOf(bak);
    if (!want) return 'skip';
    const live = path.join(userData, 'Local State');
    if (osKeyOf(live) === want) return 'ok';
    copyAtomic(bak, live);
    return 'restored';
  } catch {
    return 'skip';
  }
}

module.exports = { BACKUP, backupLocalState, restoreLocalState };
