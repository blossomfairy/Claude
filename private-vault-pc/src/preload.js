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
let progressCb = null;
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
}));
