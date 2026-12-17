'use strict';
// Sandboxed preload: the page gets this small, argument-checked API and nothing else.
const { contextBridge, ipcRenderer } = require('electron');

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const password = p => {
  if (typeof p !== 'string' || p.length === 0 || p.length > 4096) throw new TypeError('bad password argument');
  return p;
};
const id = v => {
  if (typeof v !== 'string' || !UUID_RE.test(v)) throw new TypeError('bad id argument');
  return v;
};
const num = v => (Number.isFinite(v) ? Number(v) : 0);
const text = (v, max) => {
  if (typeof v !== 'string' || v.length > max) throw new TypeError('bad text argument');
  return v;
};
const optPassword = v => (v === null || v === undefined ? null : password(v));
const contact = v => {
  if (typeof v !== 'string' || !/^[0-9a-f]{32}$/.test(v)) throw new TypeError('bad contact argument');
  return v;
};
const bytes = (v, max) => {
  if (!(v instanceof Uint8Array) || v.length > max) throw new TypeError('bad data argument');
  return v;
};
let progressCb = null;
let shareProgressCb = null;
ipcRenderer.on('pv:share-progress', (_e, d) => {
  if (!shareProgressCb || !d || typeof d !== 'object') return;
  shareProgressCb({ done: num(d.done), total: num(d.total), phase: d.phase === 'open' ? 'open' : 'seal' });
});
ipcRenderer.on('pv:import-progress', (_e, d) => {
  if (!progressCb || !d || typeof d !== 'object') return;
  const phase = ['encrypt', 'verify', 'remove'].includes(d.phase) ? d.phase : 'encrypt';
  progressCb({ index: num(d.index), count: num(d.count), done: num(d.done), total: num(d.total), phase });
});

contextBridge.exposeInMainWorld('pv', Object.freeze({
  state: () => ipcRenderer.invoke('pv:state'),
  create: p => ipcRenderer.invoke('pv:create', password(p)),
  unlock: p => ipcRenderer.invoke('pv:unlock', password(p)),
  lock: () => ipcRenderer.invoke('pv:lock'),
  activity: () => ipcRenderer.invoke('pv:activity'),
  list: () => ipcRenderer.invoke('pv:list'),
  importMedia: removeOriginals => {
    if (typeof removeOriginals !== 'boolean') throw new TypeError('bad argument');
    return ipcRenderer.invoke('pv:import', removeOriginals);
  },
  setThumb: (itemId, bytes) => {
    if (bytes !== null && !(bytes instanceof Uint8Array)) throw new TypeError('bad thumbnail argument');
    if (bytes !== null && bytes.length > 400 * 1024) throw new TypeError('thumbnail too large');
    return ipcRenderer.invoke('pv:setThumb', id(itemId), bytes);
  },
  remove: itemId => ipcRenderer.invoke('pv:remove', id(itemId)),
  wipe: () => ipcRenderer.invoke('pv:wipe'),
  onImportProgress: cb => { progressCb = typeof cb === 'function' ? cb : null; },
  // sharing (packages and vault codes only ever leave through the native save dialog)
  identity: () => ipcRenderer.invoke('pv:identity'),
  setName: name => ipcRenderer.invoke('pv:setName', text(name, 256)),
  saveIdentity: () => ipcRenderer.invoke('pv:saveIdentity'),
  openIdentity: () => ipcRenderer.invoke('pv:openIdentity'),
  previewContact: s => ipcRenderer.invoke('pv:previewContact', text(s, 4096)),
  // token: from previewContact (the main process remembers which code it showed); password: once per unlock
  addContact: (token, label, pw) => ipcRenderer.invoke('pv:addContact', text(token, 64), text(label, 256), optPassword(pw)),
  contacts: () => ipcRenderer.invoke('pv:contacts'),
  removeContact: c => ipcRenderer.invoke('pv:removeContact', contact(c)),
  send: (itemId, c, pw) => ipcRenderer.invoke('pv:send', id(itemId), contact(c), optPassword(pw)),
  receive: () => ipcRenderer.invoke('pv:receive'),
  onShareProgress: cb => { shareProgressCb = typeof cb === 'function' ? cb : null; },
  // camera (permission exists only between cameraOpen and cameraClose, while unlocked)
  cameraOpen: () => ipcRenderer.invoke('pv:cameraOpen'),
  cameraClose: () => ipcRenderer.invoke('pv:cameraClose'),
  photo: jpeg => ipcRenderer.invoke('pv:photo', bytes(jpeg, 64 * 1024 * 1024)),
  recStart: (withAudio, mime) => {
    if (typeof withAudio !== 'boolean' || (mime !== 'video/mp4' && mime !== 'video/webm')) throw new TypeError('bad argument');
    return ipcRenderer.invoke('pv:recStart', withAudio, mime);
  },
  recChunk: (rid, seq, data) => {
    if (!Number.isSafeInteger(seq) || seq < 0) throw new TypeError('bad argument');
    return ipcRenderer.invoke('pv:recChunk', text(rid, 64), seq, bytes(data, 16 * 1024 * 1024));
  },
  recStop: (rid, ms) => ipcRenderer.invoke('pv:recStop', text(rid, 64), num(ms)),
  recAbort: rid => ipcRenderer.invoke('pv:recAbort', text(rid, 64)),
}));
