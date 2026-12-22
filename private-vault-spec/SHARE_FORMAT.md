# Private Vault sharing format (PVS1 / PVID1)

Normative for the Android, iPhone and PC apps. `reference/pvshare.js` is the reference
implementation; `vectors/` holds test vectors every implementation must pass.

All integers big-endian. `||` is concatenation. Curve: NIST P-256 (secp256r1).
Public keys are always the 65-byte uncompressed X9.63 form (`04 || X || Y`).

## 1. Vault identity
Each vault owns two P-256 key pairs, created on first use and stored only inside the
vault's own encrypted storage (usable only while unlocked):
- **agreement key** (ECDH), **signing key** (ECDSA with SHA-256).

`id = agreePub(65) || signPub(65)` (130 bytes).

Identity string, shown as a QR code and as text / `.pvid` file:

    "PVID1:" || base64url_nopad( id || u8 nameLen || name_utf8 )     nameLen <= 64

Implementations MUST reject strings with a wrong prefix, wrong length, trailing bytes,
or keys that are not valid points on P-256. The name is display-only and untrusted.

## 2. Safety code (must be compared by the two people before a contact is trusted)

    d    = SHA-256( "PVSAFETY1" || min(idA, idB) || max(idA, idB) )   (bytewise lexicographic order)
    code = six groups g0..g5,  g_i = u32(d[4i .. 4i+4]) mod 100000, zero-padded to 5 digits,
           joined with single spaces                                   e.g. "01234 56789 ..."

A contact is stored (encrypted) only after the user confirms the codes match on both screens.

## 3. Package file (`.pvshare`) — one media item, readable only by the recipient vault

    header  = "PVS1"(4) || ephPub(65) || senderSignPub(65) || recipFp(32) || salt(32)      (198 bytes)
    recipFp = SHA-256( recipientAgreePub )
    sig     = ECDSA-P256-SHA256, ASN.1 DER, by the sender signing key over  "PVS1-SIG" || header
    file    = header || u16 sigLen || sig || body

    shared  = ECDH( ephemeralPrivate, recipientAgreePub )   -> 32-byte X coordinate
    key     = HKDF-SHA256( ikm = shared, salt = salt,
                           info = "PVS1-KEY" || ephPub || recipientAgreePub || senderSignPub, L = 32 )

    plaintext = u32 metaLen || meta_json_utf8 || media bytes        metaLen <= 65536
    meta      = {"mime": string, "name": string, "added": integer ms since epoch, "rot"?: integer}
    rot       = optional, clockwise degrees to turn the decoded media for upright display;
                one of 0, 90, 180, 270. Absent means 0.

    body: plaintext split into 1 MiB (1048576-byte) chunks; the final chunk (which may be full,
    and is the only chunk allowed to be shorter) is flagged last. There is always >= 1 chunk.
        record_i = nonce(12, random) || AES-256-GCM( key, nonce, chunk_i, aad_i ) || tag(16)
        aad_i    = "PVS1" || u64 i || u8 last(0|1)
    A record is the last one iff it ends exactly at end of file.

A fresh ephemeral key pair and fresh salt are generated per package and the ephemeral
private key is discarded after writing.

## 4. Receiving — all checks are mandatory, in this order, before anything is stored
1. Magic is `PVS1`; file is long enough; `sigLen` in 8..80.
2. `recipFp` equals SHA-256 of this vault's own agreement public key (else: "not for this vault").
3. `senderSignPub` belongs to a stored, safety-code-confirmed contact (else reject; never auto-trust).
4. Signature verifies.
5. Every chunk authenticates with its index and last flag; a short non-final record, a missing
   final record, or trailing bytes are errors.
6. `mime` must start with `image/` or `video/`; `name` is display-only (never used as a path).
   `rot` is display-only: it counts only if it is a JSON number whose value is exactly 0, 90,
   180 or 270 (so `90`, `90.0` and `9e1` all mean 90). Anything else (wrong type, other value,
   a non-whole value such as 90.5) is treated as 0, never as an error. Senders write integers. Other unknown keys
   are ignored. Store the effective rotation with the item and apply it when showing it.
7. Decrypt straight into the vault's own encrypted storage. Plaintext never touches disk.
   On any failure the partially written item is deleted.

## 5. Rules for every app
- Senders put `rot` in `meta` whenever the stored item has a non-zero display rotation (for
  example a video recorded in portrait whose frames are stored landscape), and omit it when 0.
  Re-sharing a received item carries its effective rotation along.
- Only `.pvshare` (ciphertext) and identity strings (public keys) may ever leave a vault.
- The app itself still has no network access; the user moves the package by any channel.
- A received item cannot be revoked by the sender. Replaying a package only re-imports the same item.
