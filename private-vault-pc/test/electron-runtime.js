'use strict';
// Runs the unit tests inside Electron's own Node runtime (BoringSSL instead of OpenSSL): the app's crypto runs
// there, and the two libraries do not accept exactly the same key encodings.
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const electron = require(path.join(__dirname, '..', 'node_modules', 'electron'));
const files = ['crypto', 'vault', 'pvshare', 'share-store', 'vendor'].map(f => path.join(__dirname, `${f}.test.js`));
let failed = 0;
for (const f of files) {
  const r = spawnSync(electron, [f], { stdio: 'inherit', env: { ...process.env, ELECTRON_RUN_AS_NODE: '1' } });
  if (r.status !== 0) { failed++; console.error(`FAILED under Electron: ${path.basename(f)}`); }
}
process.exit(failed ? 1 : 0);
