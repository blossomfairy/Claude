# Private Vault (iPhone, iOS 16+)

> **Status: this code has NOT been compiled or run yet.** It was written on a Linux machine with no Xcode, macOS or Swift toolchain. Expect to fix a few compile errors and to test every protection on a real iPhone before trusting it with anything. See "Not verified yet" at the bottom.

Offline, encrypted photo and video vault. iOS counterpart of `../private-vault` (Android). Zero third-party dependencies; only Apple frameworks (SwiftUI/UIKit, CryptoKit, Security, LocalAuthentication, PhotosUI, AVFoundation, ImageIO, CoreImage).

Besides importing from Photos it has an **in-app camera** (photos and videos go straight into the vault, never into the Photos library) and **vault-to-vault sharing** (an item can be sent to another Private Vault on Android, iPhone or PC as an encrypted `.pvshare` package that only that one vault can open; format: `../private-vault-spec/SHARE_FORMAT.md`).

## What it protects against
| Threat | Protection |
|---|---|
| Other apps reading your media | Files live in the app sandbox (`Application Support/vault`), encrypted. No app group, no extension, no widget, no file sharing (`UIFileSharingEnabled` / `LSSupportsOpeningDocumentsInPlace` absent). |
| Sharing / "Open in" / export of plaintext | There is still no way to export a photo or video in the clear: no "Open in", no document export, no drag and drop. The only things that can leave the app are (a) a sealed `.pvshare` package, which is ciphertext for one confirmed contact, and (b) this vault's code, which is public keys. Both go through one type, `OutgoingFile`, whose initializer is private: the one `UIActivityViewController` in the app (`ShareSheet.present`) and the one pasteboard write (`ShareSheet.copy`, identity string only) cannot be given anything else. |
| Sending to the wrong person / a swapped code | A contact is stored only after you confirm a 30-digit safety code that both vaults show. Packages are encrypted to that contact's key (ECDH P-256 + HKDF-SHA256 + AES-256-GCM, fresh ephemeral key per package) and signed (ECDSA P-256). |
| Forged or altered incoming packages | Receiving checks, in order: format, that it is addressed to this vault, that the sender is a confirmed contact (never auto-trusted), the signature, every chunk's authentication with index and last flag, and that it holds a photo or video. Anything else is rejected and nothing is stored. |
| Camera roll / gallery copies of new captures | The in-app camera never writes to the Photos library and never creates a plaintext file: photos are encrypted from memory, video is encoded into in-memory segments that are encrypted as they arrive. |
| Network upload | No networking code at all (no URLSession, no sockets, no web view). |
| iCloud / computer backup | Every vault file and folder has `isExcludedFromBackup = true`; no iCloud entitlement. |
| Stolen phone / file dump | AES-256-GCM (CryptoKit), 1 MiB authenticated chunks. The 256-bit data key is wrapped (ECIES) by a Secure Enclave P-256 key that never leaves the chip and needs Face ID / Touch ID / passcode for every unlock. Files also carry `FileProtectionType.complete` (unreadable while the phone is locked). |
| Tampering / truncation | GCM tag per chunk; AAD binds item id + chunk index + last-chunk flag. |
| Left open / app switcher | Data key and all decoded images are dropped whenever the app stops being active; an opaque cover hides the UI in the app-switcher snapshot. Unlock again on return. |
| Screen recording, AirPlay / cable mirroring | Content is hidden while `UIScreen.isCaptured` is true; AVPlayer external playback is disabled. |
| Screenshots | Best effort only: media is drawn inside the secure layer of a secure text field, which iOS leaves blank in screenshots and recordings. See Limits. |
| Plaintext on disk | Received packages are decrypted chunk by chunk straight into the vault's own encrypted file (about 2 MiB in memory at a time, whatever the size); a failure deletes the partial item. Imports are streamed from the picker's temporary file straight into the encrypted file, and that temporary file is deleted immediately. Photos are decoded from memory; video is decrypted on the fly through an `AVAssetResourceLoaderDelegate` (no temporary file). |
| Panic | **Wipe** (also on the lock screen) deletes the Secure Enclave key first (crypto-erase), then all files, including the sharing identity (both private keys) and the contact list, which are stored encrypted under the vault data key like any other vault file. |

## Open, sign, install
You need a Mac with Xcode 15 or newer, an iPhone on iOS 16+, and an Apple ID.

1. Open `PrivateVault.xcodeproj`. If Xcode refuses to open it, install XcodeGen (`brew install xcodegen`), run `xcodegen generate` in this folder (uses `project.yml`), and open the regenerated project.
2. Select the **PrivateVault** target > **Signing & Capabilities** > tick *Automatically manage signing* > choose your **Team** (add your Apple ID under Xcode > Settings > Accounts if the list is empty). `DEVELOPMENT_TEAM` is intentionally empty in the project.
3. If Xcode says the bundle identifier is taken, change `com.privatevault.PrivateVault` to something unique.
4. Plug in the iPhone, trust the computer, enable **Settings > Privacy & Security > Developer Mode** on the phone (restart required), pick the phone as the run destination, press **Run**.
5. First launch with a free Apple ID: on the phone open **Settings > General > VPN & Device Management** and trust your developer certificate.
6. The phone must have a passcode. The Simulator cannot be used (no Secure Enclave; the app refuses to unlock rather than weaken the key).

Tests: `Tests/VaultCryptoTests.swift` covers the chunk format; `Tests/PVShareTests.swift` runs the sharing format against the shared test vectors (identity strings, safety codes, key derivation, valid and invalid packages; the vector values are embedded in the file). They are not wired into the hand-written project (to keep that file simple); `project.yml` defines a `PrivateVaultTests` target, or add a Unit Testing Bundle target in Xcode and drop the file in.

## Use
1. **Import** > pick photos / videos (no Photos permission needed for picking) > they are encrypted.
2. The app then offers to remove the originals. That step asks for Photos access and iOS shows its own delete confirmation. Only items whose import fully succeeded are ever offered. Removed originals go to **Recently Deleted**: open Photos > Recently Deleted and delete them there too.
3. Tap to view, long-press for **Send to contact** / **Delete**, **Lock** to lock now.
4. **Camera** > **Photo** or **Record** / **Stop**. Captures appear in the vault only. While recording, the screen does not auto-lock. If a recording fails midway (for example the storage is full), it stops at once and says "Recording stopped: the video could not be saved"; nothing partial is kept.
5. **Share** shows this vault's code as a QR code (also as a `.pvid` file or as text).
   - *Add a contact*: scan the other vault's QR code, paste its text, or open its `.pvid` file. Both of you then read out the safety code; add the contact only if every group matches. Do the same on the other vault with your code.
   - *Send*: long-press an item > **Send to contact** > pick the contact. The app writes a `.pvshare` file and opens the system share sheet for it (AirDrop, Files, a messenger, mail...). The app itself sends nothing over the network.
   - *Receive*: **Share** > **Open a .pvshare package** > pick the file. The app tells you which contact it came from. Keep the Share screen open until it is done: closing it (the app asks first) or locking stops the receive and nothing is added.
   - *Rotation*: a package may say how far to turn its photo/video for upright display (`rot`). The received item keeps that rotation (viewer, player and grid thumbnail show it turned) and passes it on if you send it again. Items from this iPhone's camera and from Photos are already upright, so they are sent without `rot`. **Known gap:** older in-app recordings from the other apps (Android: MPEG-2 TS, `video/mp2t`; PC: WebM, `video/webm`) cannot be played by iOS. Such a video is received and kept (with its rotation, and can be passed on); its tile and the viewer say "can't be played on iPhone". New recordings from both apps are MP4 (H.264) and are not affected; nor are photos or gallery imports (usually MP4).

## Permissions (and why)
| Permission | When asked | Why |
|---|---|---|
| Face ID | first unlock | unlock the vault key |
| Photos (read/write) | only if you choose "Remove originals" after an import | delete the originals you just imported |
| Camera (`NSCameraUsageDescription`) | first use of **Camera** or **Scan their QR code** | take photos / videos into the vault; read another vault's QR code |
| Microphone (`NSMicrophoneUsageDescription`) | first **Record** in **Camera** (not for photos) | sound for videos recorded in the vault. The microphone is only connected from that first recording on. If refused, videos are recorded without sound and the REC label says "no sound". |

There is still no network code in the app: `.pvshare` files travel by whatever channel you choose in the share sheet.

## Limits (be honest with yourself about these)
- **Screenshots cannot be fully blocked by any iOS app.** There is no iOS equivalent of Android's `FLAG_SECURE`. The secure-text-field technique relies on undocumented UIKit internals; it works on current iOS versions but Apple can break it in any update. If the app shows "screenshot protection is not available", it is not active. Test it: take a screenshot of a photo and check that it comes out blank. Another phone's camera pointed at the screen defeats everything.
- **A free Apple ID build expires after 7 days.** The app then stops launching until you re-run it from Xcode. The vault data survives a re-install over the top with the same bundle id and team, but do not delete the app. A paid developer account extends this to one year.
- **Deleting the app erases the vault permanently.** There is no backup by design. Restoring the phone from a backup or moving to a new phone also loses it (the key cannot leave this device's Secure Enclave).
- **Removing the device passcode destroys the vault key.** iOS deletes the key when the passcode is turned off; the files can then never be decrypted.
- **Copies elsewhere.** Originals remain in Photos > Recently Deleted for up to 30 days, in iCloud Photos, in Shared Albums, on other devices signed in to the same Apple ID, in other apps' backups, and in messages you sent. This app cannot remove those.
- **Someone who knows your passcode** can unlock the vault (passcode is the fallback for Face ID / Touch ID) and can enrol their own face.
- **Jailbroken or compromised iOS** defeats any app.
- **While unlocked**, the data key and the item being viewed are in RAM.
- **A shared item cannot be taken back.** Once the other vault has opened a package, the item is theirs: you cannot revoke, expire or delete it remotely. Anyone holding the `.pvshare` file learns nothing without the recipient's vault, but the recipient can keep the item forever.
- **The recipient can still photograph their screen** (or use a second device), and the screenshot defence on their side has the same limits as on yours.
- **Pairing is only as good as the safety-code check.** Compare the code in person or on a voice call where you recognise the voice. If you skip it, or compare it over the same channel the code was sent through, someone in the middle could have swapped the code and would then receive what you send. The contact name inside a code is chosen by the other side and proves nothing.
- **Sharing reveals that you shared.** A `.pvshare` file's size is about the item's size, the file and the channel you send it through are visible to that channel, and the package header contains your vault's public signing key (so two packages from you can be linked).
- **Outgoing package file.** The `.pvshare` ciphertext is written to this app's tmp folder (complete file protection) so the share sheet can read it; it is removed when the sheet finishes and whenever the vault locks. If you leave the app while the share sheet is open, the vault locks and the send is abandoned. Opening a `.pvshare` / `.pvid` file makes the system copy it into the same tmp folder; that copy (ciphertext / public keys) is removed after use.
- **Opening a package from another app is not wired up.** The `.pvshare` / `.pvid` file types are not registered with iOS, so tapping such a file in Files or a messenger does not open Private Vault. Save it to Files, then use **Share > Open a .pvshare package**.
- **Recording that is interrupted.** When the vault locks during a recording (you leave the app, a call comes in), the recording is finished and stored: for that, the recorder keeps its own copy of the data key for the moment it takes to write the last segments (normally well under a second) inside an iOS background task. If iOS ends that task first, or grants no background time at all, the unfinished video is deleted and the key copy dropped. A wipe during that moment discards the video.
- **Camera video format.** Videos recorded in the app are fragmented MP4 (H.264 + AAC), because that is how AVFoundation hands encoded video to an app in memory instead of writing a file. See "Not verified yet": scrubbing in such a video may not work.
- **Camera photo size.** The camera runs in a video format (so you can switch between photo and video instantly) and photos are taken at the largest still size that format allows. On many iPhones that is the full sensor; on some it is lower than the system Camera app's photos.
- **Camera frames in memory.** While the camera is open, unencrypted frames are in RAM (as with any camera app), and iOS shows its green / orange indicators.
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
- **Sharing crypto (`PVShare.swift`)**: written against the spec, the JavaScript reference and the test vectors, but `Tests/PVShareTests.swift` has never been run. Run it before trusting interoperability with the Android and PC apps.
- **Camera video with no plaintext file (`SegmentRecorder.swift`)**: uses `AVAssetWriter(contentType:)` with `outputFileTypeProfile = .mpeg4AppleHLS` and the segment delegate. Unverified: that the settings are accepted, that every segment is delivered before `finishWriting` completes, and above all that the stored file (initialization segment followed by the media segments) **plays through `EncryptedAssetLoader`**, shows a duration, and can be scrubbed. Also unverified: that `AVAssetWriter` in this mode uses no scratch file of its own (Apple documents the segments as delivered in memory; this could not be observed here). If it does not play, do NOT "fix" it by recording to a temporary file; that would put plaintext video on disk.
- Thumbnails of received videos are made through the same resource loader (`AVAssetImageGenerator`); if that fails the tile is plain grey but the video is stored.
- Camera screen: orientation handling, front camera, behaviour when access is refused, stopping a recording on lock, the background task; adding the microphone to the running session on the first Record tap; that `maxPhotoDimensions` gives full-size stills with the `.high` preset and is accepted after flipping cameras; that disabling the idle timer keeps a long recording going; the mid-recording failure message (e.g. by filling the storage).
- QR: that the generated code (about 190 to 260 characters) scans reliably from another phone or a PC screen; the scanner.
- Display rotation of received items (`rot`): the turned image, the turned and refitted video in the player (portrait and landscape, on device rotation), and the baked grid thumbnail.
- Share sheet and file picker: whether they make the app inactive, cleanup of the outgoing file, opening files from iCloud Drive.
- Swift concurrency diagnostics (code targets Swift 5 language mode; UIKit calls are hopped to the main queue).
