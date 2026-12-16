# Private Vault (iPhone, iOS 16+)

> **Status: this code has NOT been compiled or run yet.** It was written on a Linux machine with no Xcode, macOS or Swift toolchain. Expect to fix a few compile errors and to test every protection on a real iPhone before trusting it with anything. See "Not verified yet" at the bottom.

Offline, encrypted photo and video vault. iOS counterpart of `../private-vault` (Android). Zero third-party dependencies; only Apple frameworks (SwiftUI/UIKit, CryptoKit, Security, LocalAuthentication, PhotosUI, AVFoundation, ImageIO).

## What it protects against
| Threat | Protection |
|---|---|
| Other apps reading your media | Files live in the app sandbox (`Application Support/vault`), encrypted. No app group, no extension, no widget, no file sharing (`UIFileSharingEnabled` / `LSSupportsOpeningDocumentsInPlace` absent). |
| Sharing / "Open in" / export | No share sheet, no `UIActivityViewController`, no document export, no drag and drop, no pasteboard code exists. |
| Network upload | No networking code at all (no URLSession, no sockets, no web view). |
| iCloud / computer backup | Every vault file and folder has `isExcludedFromBackup = true`; no iCloud entitlement. |
| Stolen phone / file dump | AES-256-GCM (CryptoKit), 1 MiB authenticated chunks. The 256-bit data key is wrapped (ECIES) by a Secure Enclave P-256 key that never leaves the chip and needs Face ID / Touch ID / passcode for every unlock. Files also carry `FileProtectionType.complete` (unreadable while the phone is locked). |
| Tampering / truncation | GCM tag per chunk; AAD binds item id + chunk index + last-chunk flag. |
| Left open / app switcher | Data key and all decoded images are dropped whenever the app stops being active; an opaque cover hides the UI in the app-switcher snapshot. Unlock again on return. |
| Screen recording, AirPlay / cable mirroring | Content is hidden while `UIScreen.isCaptured` is true; AVPlayer external playback is disabled. |
| Screenshots | Best effort only: media is drawn inside the secure layer of a secure text field, which iOS leaves blank in screenshots and recordings. See Limits. |
| Plaintext on disk | Imports are streamed from the picker's temporary file straight into the encrypted file, and that temporary file is deleted immediately. Photos are decoded from memory; video is decrypted on the fly through an `AVAssetResourceLoaderDelegate` (no temporary file). |
| Panic | **Wipe** (also on the lock screen) deletes the Secure Enclave key first (crypto-erase), then all files. |

## Open, sign, install
You need a Mac with Xcode 15 or newer, an iPhone on iOS 16+, and an Apple ID.

1. Open `PrivateVault.xcodeproj`. If Xcode refuses to open it, install XcodeGen (`brew install xcodegen`), run `xcodegen generate` in this folder (uses `project.yml`), and open the regenerated project.
2. Select the **PrivateVault** target > **Signing & Capabilities** > tick *Automatically manage signing* > choose your **Team** (add your Apple ID under Xcode > Settings > Accounts if the list is empty). `DEVELOPMENT_TEAM` is intentionally empty in the project.
3. If Xcode says the bundle identifier is taken, change `com.privatevault.PrivateVault` to something unique.
4. Plug in the iPhone, trust the computer, enable **Settings > Privacy & Security > Developer Mode** on the phone (restart required), pick the phone as the run destination, press **Run**.
5. First launch with a free Apple ID: on the phone open **Settings > General > VPN & Device Management** and trust your developer certificate.
6. The phone must have a passcode. The Simulator cannot be used (no Secure Enclave; the app refuses to unlock rather than weaken the key).

Tests: `Tests/VaultCryptoTests.swift` covers the chunk format. It is not wired into the hand-written project (to keep that file simple); `project.yml` defines a `PrivateVaultTests` target, or add a Unit Testing Bundle target in Xcode and drop the file in.

## Use
1. **Import** > pick photos / videos (no Photos permission needed for picking) > they are encrypted.
2. The app then offers to remove the originals. That step asks for Photos access and iOS shows its own delete confirmation. Only items whose import fully succeeded are ever offered. Removed originals go to **Recently Deleted**: open Photos > Recently Deleted and delete them there too.
3. Tap to view, long-press to delete one item, **Lock** to lock now.

## Limits (be honest with yourself about these)
- **Screenshots cannot be fully blocked by any iOS app.** There is no iOS equivalent of Android's `FLAG_SECURE`. The secure-text-field technique relies on undocumented UIKit internals; it works on current iOS versions but Apple can break it in any update. If the app shows "screenshot protection is not available", it is not active. Test it: take a screenshot of a photo and check that it comes out blank. Another phone's camera pointed at the screen defeats everything.
- **A free Apple ID build expires after 7 days.** The app then stops launching until you re-run it from Xcode. The vault data survives a re-install over the top with the same bundle id and team, but do not delete the app. A paid developer account extends this to one year.
- **Deleting the app erases the vault permanently.** There is no backup by design. Restoring the phone from a backup or moving to a new phone also loses it (the key cannot leave this device's Secure Enclave).
- **Removing the device passcode destroys the vault key.** iOS deletes the key when the passcode is turned off; the files can then never be decrypted.
- **Copies elsewhere.** Originals remain in Photos > Recently Deleted for up to 30 days, in iCloud Photos, in Shared Albums, on other devices signed in to the same Apple ID, in other apps' backups, and in messages you sent. This app cannot remove those.
- **Someone who knows your passcode** can unlock the vault (passcode is the fallback for Face ID / Touch ID) and can enrol their own face.
- **Jailbroken or compromised iOS** defeats any app.
- **While unlocked**, the data key and the item being viewed are in RAM.
- **Temporary import copy.** The system photo picker itself writes a temporary plaintext copy into this app's private tmp folder before the app can read it. The app deletes it right after encrypting, but deleted flash storage is not securely overwritten. The app raises that copy to complete file protection as soon as it gets it. If the app is killed mid-import the copy stays behind until the app is next opened or locked, when it empties its tmp folder.
- **Live Photos** are imported as the still image only; removing the original also removes its motion part.
- **Leaving during an import stops it.** Locking (leaving the app, or tapping Lock) drops the import's copy of the key; the item being written is discarded and the rest are skipped. Their originals stay in Photos. After the next unlock the app shows how many were secured and offers to remove only those originals; import the rest again. **Wipe** during an import stops it and offers nothing.

## Not verified yet (no compiler was available)
- Whole project: never built. Hand-written `project.pbxproj` never opened in Xcode.
- `SecureContainerView`: the internal `UITextField` canvas lookup, and touch/scroll handling for views placed inside it.
- Video: `EncryptedAssetLoader` with large files (memory use when AVPlayer asks for the whole resource), unusual containers.
- Secure Enclave flow: prompt behaviour of `.userPresence`, error texts, key persistence across re-installs.
- Auto-lock interplay with the Face ID sheet, the photo picker and the Photos deletion dialogs; locking in the middle of opening an item or of an import.
- Thumbnails are blanked when a cell scrolls off screen (`didEndDisplaying`); check that scrolling back and reloading never leaves blank tiles.
- Swift concurrency diagnostics (code targets Swift 5 language mode; UIKit calls are hopped to the main queue).
