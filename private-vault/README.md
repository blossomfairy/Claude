# Private Vault (Android 11+)

Offline, encrypted photo & video vault. No dependency besides the Android framework and Kotlin stdlib.

## What blocks sharing / leaks
| Threat | Protection |
|---|---|
| Other apps reading your media | Files stored in app-private `noBackupFilesDir`, encrypted. Removed from the shared gallery on import (when the source app allows delete). |
| Sharing / "Open with" / export | No share sheet, no `FileProvider`, no export code exists. Only the launcher activity is exported. |
| Network upload | No `INTERNET` permission (removed at manifest-merge). Only permission: `USE_BIOMETRIC`. |
| Cloud / device-to-device backup | `allowBackup=false` + data-extraction rules exclude everything. |
| Screenshots, screen recording, casting, recents preview | `FLAG_SECURE` + `setRecentsScreenshotEnabled(false)` on every screen. |
| Stolen phone / file dump | AES-256-GCM, 1 MiB authenticated chunks; data key wrapped by a non-exportable hardware Keystore key (StrongBox if available) that needs fingerprint/face/PIN on every unlock and an unlocked device. |
| Tampering / truncation | GCM tag per chunk; AAD binds file id + chunk index + last-chunk flag. |
| Left open | Key wiped from RAM whenever the app leaves the screen. |
| Panic | **Wipe** destroys the hardware key (crypto-erase) then all files. |

## Use
1. Device must have a screen lock.
2. Install `PrivateVault.apk` (allow "install unknown apps" once), open, unlock.
3. **Import** → select photos/videos → encrypted; originals removed from gallery when possible (app reports any it couldn't remove).
4. Tap to view, long-press to delete.

## Limits (no app can override these)
- Uninstalling the app or "Clear data" erases the vault permanently; there is no backup by design.
- Root/compromised OS, or someone who knows your PIN, defeats any app.
- Originals already synced to a cloud (Google Photos, etc.) must be deleted there.

## Build
`./gradlew assembleRelease` (sign with your own key) · tests: `./gradlew testDebugUnitTest`
