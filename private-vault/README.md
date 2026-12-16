# Private Vault (Android 11+)

Offline, encrypted photo & video vault. No dependency besides the Android framework and Kotlin stdlib.
**Not yet run on a physical phone** (compiled, linted, JVM unit tests of the crypto and key handling only). See "Check on a real phone" before trusting it with the only copy of anything.

## What blocks sharing / leaks
| Threat | Protection |
|---|---|
| Other apps reading your media | Files stored in app-private `noBackupFilesDir`, encrypted. The picked original is removed on import when the source allows it, and only after the stored copy has been decrypted again and length-checked. |
| Sharing / "Open with" / export | No share sheet, no `FileProvider`, no export code exists. Only the launcher activity is exported. |
| Network upload | No `INTERNET` permission (removed at manifest-merge). Permissions: `USE_BIOMETRIC`, `HIDE_OVERLAY_WINDOWS` (both "normal", no prompt). |
| Cloud / device-to-device backup | `allowBackup=false` + data-extraction rules exclude everything. |
| Screenshots, screen recording, casting, recents preview | `FLAG_SECURE` on every activity and dialog window, secure video surface, `setRecentsScreenshotEnabled(false)`. |
| Tapjacking (another app drawing over the vault) | Other apps' overlays are hidden on Android 12+; touches that arrive while the window is covered are dropped; Wipe/Reset needs a fresh fingerprint/face/PIN check. |
| Stolen phone / file dump | AES-256-GCM, 1 MiB authenticated chunks; data key wrapped by a non-exportable hardware Keystore key (StrongBox if available) that needs fingerprint/face/PIN on every unlock. |
| Someone who knows the phone PIN | Optional **vault passphrase**, chosen when the vault is created (PBKDF2-HMAC-SHA256, 600 000 iterations): the data key is wrapped with it underneath the Keystore layer, so unlocking needs the phone check *and* the passphrase. Without a passphrase the phone PIN alone opens the vault. |
| Tampering / truncation | GCM tag per chunk; AAD binds file id + chunk index + last-chunk flag; the final chunk is authenticated when a file is opened, so a shortened or extended file is rejected before playback. Items whose metadata fails authentication show as ⚠ (damaged) instead of disappearing. |
| Left open | The key is wiped from the vault's memory, and thumbnails are dropped, whenever the app leaves the screen (Home, app switch, the system file picker, screen off), on the Lock button, and after 2 minutes without a touch (not while a video plays or an import runs). A running import stops when the vault locks: the unfinished item is discarded and its original kept. |
| Panic | **Wipe** (or **Reset vault** on the lock screen) deletes the key file, destroys the hardware key (crypto-erase), then all files. |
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
4. Tap to view, long-press to delete.

## Limits (no app can override these)
- Uninstalling the app, "Clear data", a factory reset, or **removing the phone's screen lock** erases the vault permanently; there is no backup and no recovery by design. The app then offers only "Reset vault".
- Root/compromised OS defeats any app. Without a vault passphrase, so does anyone who knows your phone PIN.
- Removing an original deletes only the one file you picked. Copies already synced to a cloud (Google Photos etc.), the gallery's trash, chat-app and Downloads duplicates, and other apps' thumbnail caches must be deleted by you. The only leak-free path would be capturing inside the app; there is no in-app camera yet.
- Deleting a single item only unlinks its (encrypted) files; storage may keep the blocks until overwritten. Only Wipe destroys the key.
- Someone with file-system access (root) can see how many items exist and their sizes, and can delete files or put back old copies; they cannot read or alter content.
- Memory is wiped on lock as far as Java allows (key arrays are zeroed, bitmaps released); a RAM dump of a rooted phone taken right after use may still find remnants.
- The video seek bar (position/duration only) is a system window that cannot be flagged secure.
- Photos over 256 MiB are refused at import; videos are limited only by free space (64 MiB is always left free).

## Check on a real phone
Nothing here has been exercised on hardware. Before importing anything irreplaceable, with "Remove originals" unticked: create the vault (with and without passphrase), unlock by fingerprint and by PIN, import a photo, a portrait photo, a large video; background the app mid-import; rotate and seek a video; take a screenshot/screen recording (must be black, including video); lock/unlock; Wipe.

## Build
`./gradlew testDebugUnitTest assembleDebug assembleRelease lintDebug`
