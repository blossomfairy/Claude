'use strict';
// Vendored QR libraries: unchanged files (hashes recorded in vendor/VENDORED.md) and an encode -> decode round trip.
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const P = require('../src/pvshare');

const V = path.join(__dirname, '..', 'vendor');
const sha = f => crypto.createHash('sha256').update(fs.readFileSync(path.join(V, f))).digest('hex');

test('vendored files match the hashes recorded in VENDORED.md', () => {
  const doc = fs.readFileSync(path.join(V, 'VENDORED.md'), 'utf8');
  for (const f of ['qrcode-generator/qrcode.js', 'jsqr/jsQR.js']) {
    const m = new RegExp('`' + f.replace(/[.\/]/g, '\\$&') + '`: `([0-9a-f]{64})`').exec(doc);
    assert.ok(m, `hash for ${f} recorded`);
    assert.equal(sha(f), m[1], f);
    assert.ok(fs.existsSync(path.join(V, path.dirname(f), 'LICENSE')), `LICENSE next to ${f}`);
  }
  for (const f of ['qrcode-generator/qrcode.js', 'jsqr/jsQR.js']) {
    const src = fs.readFileSync(path.join(V, f), 'utf8');
    for (const bad of ['XMLHttpRequest', 'fetch(', 'WebSocket', 'importScripts', 'eval(', 'new Function']) assert.ok(!src.includes(bad), `${f} contains ${bad}`);
  }
});

test('a vault code drawn as QR by qrcode-generator is read back by jsQR', () => {
  const qrcode = require(path.join(V, 'qrcode-generator', 'qrcode.js'));
  const jsQR = require(path.join(V, 'jsqr', 'jsQR.js'));
  const k = () => P.newKeyPair().pub;
  const s = P.encodeIdentity(k(), k(), 'x'.repeat(64));
  const q = qrcode(0, 'M');
  q.addData(s, 'Byte');
  q.make();
  const n = q.getModuleCount(), cell = 4, quiet = 4, size = (n + 2 * quiet) * cell;
  const img = new Uint8ClampedArray(size * size * 4).fill(255);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    if (!q.isDark(r, c)) continue;
    for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) {
      const o = (((r + quiet) * cell + y) * size + (c + quiet) * cell + x) * 4;
      img[o] = img[o + 1] = img[o + 2] = 0;
    }
  }
  const got = jsQR(img, size, size);
  assert.ok(got, 'decoded');
  assert.equal(got.data, s);
  assert.ok(P.decodeIdentity(got.data));
});
