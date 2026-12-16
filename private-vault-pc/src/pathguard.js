'use strict';
// Is a path the user picked in a save dialog inside the app's own data folder? No Electron imports (unit-tested).
// path.relative ignores letter case on Windows; realpath resolves 8.3 short names, junctions and symlinks of the
// folders that already exist (the file itself usually does not exist yet).
const fs = require('node:fs');
const path = require('node:path');

function real(p) {
  const tail = [];
  let cur = path.resolve(p);
  for (;;) {
    try { return path.join(fs.realpathSync.native(cur), ...tail); } catch { /* not there (yet): go up */ }
    const up = path.dirname(cur);
    if (up === cur) return path.join(cur, ...tail);
    tail.unshift(path.basename(cur));
    cur = up;
  }
}

function isInside(root, file, p = path) {
  const r = p === path ? real(root) : p.resolve(root);
  const f = p === path ? real(file) : p.resolve(file);
  const rel = p.relative(r, f);
  return rel === '' || (rel !== '..' && !rel.startsWith('..' + p.sep) && !p.isAbsolute(rel));
}

module.exports = { isInside };
