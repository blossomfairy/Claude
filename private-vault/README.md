# Private Vault (Android 11+)

Offline, encrypted photo & video vault with an in-app camera and encrypted vault-to-vault sharing. Dependencies: the Android framework, Kotlin stdlib and one pure-Java library, `com.google.zxing:core` (draws and reads the QR vault code; no network, no Play Services).
**Not yet run on a physical phone** (compiled, linted, JVM unit tests of the crypto, key handling and sharing format only; the camera, recorder, QR scanner and all screens are untested on hardware). See "Check on a real phone" before trusting it with the only copy of anything.

## What blocks sharing / leaks
| Threat | Protection |
|---|---|
| Other apps reading your media | Files stored in app-private `noBackupFilesDir`, encrypted. The picked original is removed on import when the source allows it, and only after the stored copy has been decrypted again and length-checked. |
| Sharing / "Open with" / export | No share sheet, no `FileProvider`, no plaintext export code exists. Only the launcher activity is exported. The only things that can leave the app are (a) a `.pvshare` package: one item encrypted for one confirmed contact's vault, written through the system "save file" dialog, and (b) this vault's code (public keys only) as QR, text or `.pvid` file. |
| Network upload | No `INTERNET` permission (removed at manifest-merge). You carry `.pvshare` files yourself. Permissions: `USE_BIOMETRIC`, `HIDE_OVERLAY_WINDOWS` (both "normal", no prompt), `CAMERA` and `RECORD_AUDIO` (see Permissions). |
| Copies in the gallery | Photos and videos taken with the in-app **Camera** are encrypted as they are captured and never reach the gallery, MediaStore or any plaintext file. |
| Someone else's package / a swapped code | A package is accepted only if it is addressed to this vault, signed by a contact whose safety code you confirmed, and every chunk authenticates; otherwise nothing is stored. |
| Another app recording the sound of a video | Audio playback capture is disabled for the app and for the player. |
| Cloud / device-to-device backup | `allowBackup=false` + data-extraction rules exclude everything. |
| Screenshots, screen recording, casting, recents preview | `FLAG_SECURE` on every activity and dialog window, secure video surface, `setRecentsScreenshotEnabled(false)`. |
| Tapjacking (another app drawing over the vault) | Other apps' overlays are hidden on Android 12+; touches that arrive while the window is covered are dropped; Wipe/Reset needs a fresh fingerprint/face/PIN check. |
| Stolen phone / file dump | AES-256-GCM, 1 MiB authenticated chunks; data key wrapped by a non-exportable hardware Keystore key (StrongBox if available) that needs fingerprint/face/PIN on every unlock. |
| Someone who knows the phone PIN | Optional **vault passphrase**, chosen when the vault is created (PBKDF2-HMAC-SHA256, 600 000 iterations): the data key is wrapped with it underneath the Keystore layer, so unlocking needs the phone check *and* the passphrase. Without a passphrase the phone PIN alone opens the vault. |
| Tampering / truncation | GCM tag per chunk; AAD binds file id + chunk index + last-chunk flag; the final chunk is authenticated when a file is opened, so a shortened or extended file is rejected before playback. Items whose metadata fails authentication show as ⚠ (damaged) instead of disappearing. |
| Left open | The key is wiped from the vault's memory, and thumbnails are dropped, whenever the app leaves the screen (Home, app switch, the system file pickers, screen off), on the Lock button, and after 2 minutes without a touch (not while a video plays, a recording runs, or an import/send/receive runs). A running import, send or receive stops when the vault locks: the unfinished item or package is discarded and the original kept. A video recording is stopped and what was recorded is finished into the vault. |
| Panic | **Wipe** (or **Reset vault** on the lock screen) deletes the key file, destroys the hardware key (crypto-erase), then all files including the sharing identity and contacts. If the phone does not confirm the key is gone, the app says so instead of "wiped". |
| Debuggable build | Release builds are non-debuggable and minified, and refuse to unlock if they find themselves debuggable. No APK is shipped in the repository. |

## Install
There is no prebuilt APK: a debug build is debuggable over USB (anyone with the unlocked phone and a cable could read the app's memory and files), so build and sign a release yourself.

1. Create your own signing key once and keep it backed up offline, outside this repository (lose it and you can never update the app without uninstalling, which erases the vault):
   `keytool -genkeypair -v -keystore ~/private-vault.jks -alias vault -keyalg RSA -keysize 4096 -validity 10000`
2. Build: `./gradlew assembleRelease -PVAULT_STORE_FILE=$HOME/private-vault.jks -PVAULT_STORE_PASSWORD=... -PVAULT_KEY_ALIAS=vault` (also read from environment variables or `~/.gradle/gradle.properties`; `VAULT_KEY_PASSWORD` defaults to the store password). Result: `app/build/outputs/apk/release/app-release.apk`. Without these properties the output is `app-release-unsigned.apk`, which cannot be installed.
3. Check it: `aapt2 dump badging app-release.apk` must not print `application-debuggable`; `apksigner verify --print-certs app-release.apk` must show your certificate.
4. Copy the APK to the phone and install it (allow "install unknown apps" once). If a debug build was installed before, uninstall it first (this erases that vault).

`./gradlew assembleDebug` is for development only; it shows a red warning on the lock screen.

## Use
1. The phone must have a screen lock (PIN/pattern/password).
2. First start: read the warning, optionally set a vault passphrase (8+ characters; forgetting it loses the vault), confirm with fingerprint/face/PIN.
3. **Import** → select photos/videos → confirm with fingerprint/face/PIN again (the file picker covers the app, so the vault locks) → items are encrypted, verified, then the originals are removed when possible. Keep the app open until the summary appears; it says exactly what was stored, removed, kept or skipped.
4. Tap to view, long-press to delete or send.
5. **Camera** → take photos or record video straight into the vault (Photo/Video mode, Flip, Sound). Leaving the camera screen stops a recording; what was recorded is kept.
6. **Share** (format: `../private-vault-spec/SHARE_FORMAT.md`, same on Android, iPhone and PC):
   - *My vault code*: shows this vault's code as a QR code; also "Copy as text" and "Save .pvid file". The first use creates the vault's sharing identity (two P-256 key pairs, stored only inside the encrypted vault, destroyed by Wipe).
   - *Add contact*: scan the other vault's QR, paste its text, or open its `.pvid` file. The app then shows a **safety code**; add the contact only if the other vault shows the same digits. Both sides add each other.
   - *Send*: long-press an item → "Send to a contact" → pick the contact → choose where to save the `.pvshare` file → unlock again (the save dialog locks the vault) → send that file by any channel. Only that contact's vault can open it.
   - *Receive*: Share → "Receive a .pvshare package" → pick the file → unlock. The item is checked, decrypted piece by piece directly into the vault, and the report names the contact it came from (also shown when you long-press the item).

## Permissions
| Permission | Why | When asked |
|---|---|---|
| `CAMERA` | In-app camera, and scanning another vault's QR code | The first time the Camera or the scanner is opened |
| `RECORD_AUDIO` | Video recordings with sound | The first time a recording is started with "Sound" ticked; untick it to record silently without the permission |
| `USE_BIOMETRIC`, `HIDE_OVERLAY_WINDOWS` | Unlock prompt, anti-tapjacking | Never (normal permissions) |

There is still no `INTERNET`, storage or media permission. Files are only reached through the system pickers.

## Limits (no app can override these)
- Uninstalling the app, "Clear data", a factory reset, or **removing the phone's screen lock** erases the vault permanently; there is no backup and no recovery by design. The app then offers only "Reset vault".
- Root/compromised OS defeats any app. Without a vault passphrase, so does anyone who knows your phone PIN.
- Removing an original deletes only the one file you picked. Copies already synced to a cloud (Google Photos etc.), the gallery's trash, chat-app and Downloads duplicates, and other apps' thumbnail caches must be deleted by you. The only leak-free path is capturing with the in-app Camera.
- Deleting a single item only unlinks its (encrypted) files; storage may keep the blocks until overwritten. Only Wipe destroys the key.
- Someone with file-system access (root) can see how many items exist and their sizes, and can delete files or put back old copies; they cannot read or alter content.
- Memory is wiped on lock as far as Java allows (key arrays are zeroed, bitmaps released); a RAM dump of a rooted phone taken right after use may still find remnants.
- The video seek bar (position/duration only) is a system window that cannot be flagged secure.
- Photos over 64 MiB are refused at import and on receive; videos are limited only by free space (64 MiB is always left free).
- When the phone cannot make a preview of an imported file (a format or codec it cannot display), the item is stored but its original is never removed, because nothing can be exported again.
- **Sharing cannot be revoked.** Once a contact's vault has received an item you cannot delete it there. The recipient's app blocks screenshots too, but nothing stops them from photographing their screen with another device.
- **Pairing must be verified in person or by voice.** A vault code that arrives by chat or mail can be swapped on the way. Only the safety-code comparison (side by side, or read aloud on a call where you recognise the voice) proves the contact is the right vault. The name inside a code proves nothing.
- Whoever holds a contact's unlocked vault can open what you send to it. Deleting a contact stops future packages in both directions; it takes nothing back. A `.pvshare` file can be imported again by its recipient (it only re-adds the same item).
- A `.pvshare` file hides the content, the file name and the sender's and recipient's names, but not its approximate size, and its header carries the sender's public signing key (someone holding your vault code could tell that a package is from you).
- Clipboard: "Copy as text" puts the vault code (public keys only) on the clipboard, where other apps can read it.
- **In-app video is fragmented MP4 (H.264/AAC), made without a plaintext file.** Android's recorder can write MP4 only to a seekable file, which would mean a plaintext temp file; that was refused. Instead the recorder writes MPEG-2 TS into a pipe, the app rewrites that stream in memory as fragmented MP4 (`Mp4.kt`: a fragment every keyframe or 0.25 s, an index at the end) and encrypts it as it reads, so **no plaintext video is ever written to disk** and the file plays on iPhone and PC too. The MP4 keeps an unrotated picture: the vault stores the rotation per item and turns the picture itself (viewer and grid thumbnail); a shared package carries it as the optional `rot` meta field (SHARE_FORMAT.md). Android's player can seek in a fragmented MP4 only with an index in front of the fragments, which a stream cannot have, so the viewer inserts one (built from the end index, or by walking the fragments) while reading. If a recording cannot be converted from its start (no usable keyframe within about 8 MB), it is stored as the MPEG-2 TS it is instead of being lost. Recordings made by earlier builds (and such fallbacks) stay MPEG-2 TS and play here as before; when such an item is sent, it is converted to MP4 on the fly (if it cannot be, the send fails rather than sending a shortened video). **This path has never run on hardware.**
- **A recording is stored as it is made, and what was recorded survives a crash.** Its encrypted item exists from the first second. If storage runs out (or a write fails) the recording is stopped and everything up to that point is kept ("Storage is full: the recording was stopped…"); a recording is refused to start with less than 50 MiB free above the reserve. If the app is killed, crashes or the battery dies mid-recording, the next unlock keeps everything up to the last complete 1 MiB chunk and MP4 fragment (the last second or so, plus whatever the recorder had not yet handed over, is lost). The remaining window: a photo is lost if the app dies in the instant between the shutter and its encryption finishing.
- Save dialogs: if you choose an existing file as the target for a package or vault code, it is overwritten completely (truncated). If the send then fails, a file the app created is deleted; an existing file you chose is emptied, never deleted.
- A photo larger than 64 MiB can no longer be imported or received, but items up to 256 MiB stored by an earlier build still open.
- The camera screen is portrait-only (photos and videos still get the orientation the phone is held in). Photos use the camera's continuous autofocus/auto-exposure as-is: no tap-to-focus, flash, zoom or HDR.
- A photo is held in memory unencrypted for the moment between capture and encryption (as any viewed photo is).

## Check on a real phone
Nothing here has been exercised on hardware. Before importing anything irreplaceable, with "Remove originals" unticked: create the vault (with and without passphrase), unlock by fingerprint and by PIN, import a photo, a portrait photo, a large video; background the app mid-import; rotate and seek a video; take a screenshot/screen recording (must be black, including video, and silent); lock/unlock; Wipe.

Camera and sharing, equally unverified:
- Camera: permission prompt appears only when Camera is opened; preview is upright and undistorted (back and front); a photo appears in the vault upright in all four phone orientations and **not** in the gallery.
- Video: Record/Stop produces an item that plays, with and without sound, upright for portrait and landscape; a 10-minute recording works; pressing Home or turning the screen off mid-recording keeps the part recorded so far; a full disk stops cleanly; nothing appears in the gallery or in `Android/data`; the thumbnail may be missing (plain ▶ tile) on some phones.
- Whether this phone's recorder accepts MPEG-2 TS into a pipe at all (if not: "Recording could not start", and nothing is written); that a recording plays, seeks and shows its full duration here, after a crash mid-recording, and on the iPhone/PC apps.
- Sharing: QR code scans from another phone's screen; safety codes are equal on both vaults; a package made here opens on the other vault and on the iPhone/PC apps, and theirs open here; a multi-GB video sends and receives without running out of memory; a package for someone else, from a deleted contact, or a truncated file is refused and leaves no item.

## Build
`./gradlew testDebugUnitTest assembleDebug assembleRelease lintDebug`

The unit tests include the shared format vectors (`app/src/test/resources/vectors.json`, a copy of `../private-vault-spec/vectors/vectors.json`) and, when `node` is installed and `../private-vault-spec/reference/pvshare.js` exists at its checkout path, open packages sealed by this app's code with the reference implementation.
