# Vendored third-party files

Desktop Chromium has no QR encoder and no `BarcodeDetector` on Windows/Linux, so two small pure-JavaScript
libraries are copied in as plain files (they are **not** npm dependencies). The renderer loads them only as
`<script src>` from the app's own `vault://app/vendor/…` origin, allowed by the CSP's `script-src 'self'`.
They contain no network code and are not modified.

| Package | Version | Used file | License | Purpose |
|---|---|---|---|---|
| `qrcode-generator` | 2.0.4 | `qrcode-generator/qrcode.js` (= `dist/qrcode.js`) | MIT (Kazuhiko Arase) | draw "My vault code" QR |
| `jsqr` | 1.4.0 | `jsqr/jsQR.js` (= `dist/jsQR.js`) | Apache-2.0 (Cosmo Wolfe) | read a QR from the webcam |

## Provenance

Fetched with `npm pack qrcode-generator@2.0.4 jsqr@1.4.0` from registry.npmjs.org on 2026-12-16. Each tarball's
SHA-512 was computed locally (`openssl dgst -sha512 -binary <tgz> | base64`) and compared with the registry's
published `dist.integrity` (`npm view <pkg>@<version> dist.integrity`); both matched:

- `qrcode-generator-2.0.4.tgz`: `sha512-mZSiP6RnbHl4xL2Ap5HfkjLnmxfKcPWpWe/c+5XxCuetEenqmNFf1FH/ftXPCtFG5/TDobjsjz6sSNL0Sr8Z9g==`
- `jsqr-1.4.0.tgz`: `sha512-dxLob7q65Xg2DvstYkRpkYtmKm2sPJ9oFhrhmudT1dZvNFFTlroai3AWSpLey/w5vMcLBXRgOJsbXpdN9HzU/A==`

SHA-256 of the copied files (byte-identical to the files inside the tarballs):

- `qrcode-generator/qrcode.js`: `79ec86f82856005b1c887905cfccfcfbec3821ca61c7fd5a952faa5f778f791c`
- `jsqr/jsQR.js`: `bc40c8a15196236b2314db0856f72ca0b49980cd5413b8c852a7349f5fee0859`

`jsqr/LICENSE` is the package's own LICENSE file. The `qrcode-generator` tarball ships no LICENSE file; its
license is stated in the header of `qrcode.js` and in `package.json` (`"license": "MIT"`), so
`qrcode-generator/LICENSE` is the standard MIT text with that header's copyright line.

To update: repeat the `npm pack`, check the integrity again, replace the files, update this table and the hashes
(`test/vendor.test.js` checks the SHA-256 values above).
