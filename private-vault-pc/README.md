# Private Vault for PC (Windows 10/11)

Offline, encrypted photo and video vault. Desktop sibling of the Android app in `../private-vault`.
Electron, plain JavaScript, **no runtime npm dependencies** (only `electron` and `electron-builder` to build; two
small QR libraries are vendored as plain files, see `vendor/VENDORED.md`). Also runs on Linux and macOS.

Features: encrypted import, viewer, panic wipe, **in-app camera** (photos and videos go straight into the vault)
and **vault-to-vault sharing** with the Android and iPhone apps (format: `../private-vault-spec/SHARE_FORMAT.md`).

## What blocks sharing / leaks

| Threat | Protection |
|---|---|
| Another person opening the files | Every photo, video, thumbnail and its name/date is AES-256-GCM encrypted. Files on disk are named with random ids only. |
| Guessing the password | Key derived with scrypt (N=2^17, r=8, p=1, 32-byte random salt): each guess costs ~128 MB of RAM and noticeable time. Minimum 10 characters. Wrong attempts in the app get a doubling delay (1 s, 2 s, 4 s … up to 5 min). |
| Vault folder copied to another PC / account | On Windows the wrapped key gets a second layer from the Windows account (Electron `safeStorage`: an AES key that Windows DPAPI protects for your account, kept in the app data folder's `Local State` file). The copy is useless elsewhere even with the password. (macOS: Keychain. Linux: only when a real keyring is present; otherwise password only. `key.json` records which layers were used.) |
| Tampering, swapping, truncating files | 1 MiB chunks, each authenticated; the tag binds item id + kind + chunk number + last-chunk flag. Any change is detected and the item refuses to open. |
| Upload / network | The app has no network code. All requests except its own internal `vault://` scheme are cancelled, DNS is disabled, the only configured proxy is a dead address, WebRTC is restricted so it cannot send UDP (STUN/ICE) to anyone. Every permission request is denied, with one exception: the camera (see **Camera**). No auto-update, telemetry or crash upload. The network block is re-checked by the test suite with the camera running. (See Limits for what this does not cover.) |
| Share / export / "Save as" / print / drag-out / copy | No plain export exists: downloads cancelled, print and save shortcuts blocked, drag and copy of media blocked, no context menu, no application menu, new windows and navigation blocked. The only things that can leave the app are (a) a `.pvshare` package, which is encrypted so that only the one contact vault you chose can open it, and (b) your vault code (public keys only). Both leave only through the Windows save dialog (or as the QR code on screen); the app never puts anything on the clipboard. |
| Sharing with the wrong person | A package is sealed to one contact's key and signed by your vault; a contact is stored only after both people compared a 30-digit safety code. The decision is made by the main process, not the page: only the code whose safety code was last shown can be added (one-time token; changing the text cancels it), adding a contact and sending an item each need a click in a native Windows dialog that shows the contact's name and safety code (and the item's name), and the first add or send after each unlock asks for the vault password again, so someone at your unlocked PC cannot add their own vault and send your items out. A received package is opened only if it is for this vault, signed by a confirmed contact, intact in every chunk, and a photo or video; otherwise nothing is stored. |
| Screenshots / screen recording / screen sharing | Window excluded from capture (`setContentProtection`) on Windows and macOS. |
| Plaintext left on disk | Media is decrypted in memory only and streamed to the viewer. No temp files, no browser disk cache (in-memory session, `no-store` responses). Thumbnails are drawn in memory and stored encrypted. |
| Left open | Locks on Windows lock screen, sleep, minimize/hide, after 3 minutes without input, and with the **Lock** button. Locking zeroes the key in memory and reloads the window so nothing decoded stays on screen. A lock that arrives while the password is still being checked wins (the vault stays locked). The 3-minute timer keeps running while the "Add photos / videos" file picker is open: the vault locks behind it and whatever is then picked is ignored. |
| Code injection into the app | Sandboxed renderer without Node, context isolation, strict CSP (no inline script, no eval), tiny validated IPC bridge. DevTools disabled. Packaged build: Electron fuses flipped (no run-as-node, no `NODE_OPTIONS`, no `--inspect`, app loaded only from the integrity-checked `app.asar`). Unless it is started from source as `electron <folder>`, the app refuses to start with debugging/injection switches such as `--remote-debugging-port` or `--no-sandbox` and ignores the test data-dir variable; this does not depend on the name of the exe. |
| Panic | **Wipe vault** (type `WIPE`, then confirm in a Windows dialog that only a person can click) destroys the key file first, then every file. Available on the lock screen too, **without the password**. |

## Get it on a PC

On the Windows PC (or any machine — the Windows build also cross-builds from Linux/macOS):

1. Install Node.js 22 LTS from nodejs.org.
2. In this folder: `npm ci`
3. `npm run dist:win`
4. Run `dist\PrivateVault-portable-1.0.0.exe` (single file, no installer), or unzip `dist\Private Vault-1.0.0-win.zip` and run `Private Vault.exe`.

The build is **unsigned**, so Windows SmartScreen shows "Windows protected your PC" the first time: **More info → Run anyway**. Only do that for a file you built yourself.

Without building: `npm ci` then `npm start` runs it from source (development mode: test hooks are active, do not keep real media in a vault used this way).

The vault lives in `%APPDATA%\Private Vault\vault` (Linux: `~/.config/Private Vault/vault`).

## Use

1. First start: choose a password (10+ characters). **There is no reset.**
2. **Add photos / videos** → pick files → each is encrypted, re-read and verified.
3. Optional **Remove originals after import** (off by default): after an item is verified and flushed to disk, the original is overwritten with random data and deleted directly (never via the Recycle Bin). The original is only touched if it is still exactly the file that was encrypted (same file, size, date and content, re-read and compared). A file that was still being copied, downloaded, recorded or synced, or that changed in any way, is kept and listed under "Could not remove".
4. Click a tile to view; **Delete** in the viewer removes one item (asks first).
5. Formats Chromium cannot decode (HEIC, some HEVC/MOV, AVI, WMV…) are still imported and encrypted; they show a "Preview not supported" tile. A received video this PC cannot play (for example `video/mp2t`, the MPEG-TS recordings of older Android vault versions) opens to a message naming its type instead of a blank player.

### Camera

**Camera** opens the webcam inside the app. **Take photo** stores a JPEG, **Record video** / **Stop** stores an
**MP4 with H.264 video** (a key frame every second), so it also plays in the Android and iPhone vaults. Sound (if
**Record sound** is ticked) is AAC where Chromium has an AAC encoder (it uses the operating system's encoder, so
expected on Windows and macOS), otherwise Opus. Only if this Chromium cannot record H.264 MP4 at all does it fall
back to WebM (VP9/VP8 + Opus), which plays here and on Android but **not on iPhone**. Each frame goes from the camera to the app's main
process and is encrypted there as it arrives; nothing is written anywhere unencrypted, and an unfinished recording is
never a visible item. When the window is minimized or hidden, Windows locks, the PC sleeps or the vault is wiped
during a recording, the recording is **discarded** (not saved half-way); the idle lock does not interrupt a running
recording. Recorded videos show their length and can be seeked (MP4: Chromium writes a fragmented MP4 whose
fragments carry their own timing, stored as recorded except that the header's partial durations, which cover only the
first second, are set to 0 as in the iPhone app's recordings; WebM: the app writes the duration in when saving).

Which recording format you get depends on the Chromium encoders on the machine (`MediaRecorder.isTypeSupported`):

| Type asked for (in this order) | Linux (verified here, Electron 45.7.0 / Chromium 156) | Windows |
|---|---|---|
| `video/mp4;codecs=avc1.42E01F,mp4a.40.2` (H.264 + AAC) | not supported (no AAC encoder) | **unverified**; expected via Media Foundation |
| `video/mp4;codecs=avc1,mp4a` | not supported | unverified |
| `video/mp4;codecs=avc1,opus` (H.264 + Opus) | **supported: used** | unverified |
| WebM VP9/VP8 + Opus (last resort) | supported | unverified |

(`video/mp4` with no codecs is also "supported" on Linux, but Chromium then records **VP9** in MP4, which the iPhone
cannot play, so the app never asks for it.) On Linux a recording with sound is therefore H.264 + **Opus** in MP4;
the iPhone may play its picture but not its sound (AVPlayer's support for Opus in MP4 is not verified). Its 80 ms
Opus encoder delay is signalled only by the Opus header's pre-skip (no edit list), which Chromium applies (Android's
extractor is expected to); whether the iPhone does is not verified. A recording
without sound has no audio track and is unaffected.

When the camera is asked for: the app itself grants camera access to its own page only while the vault is unlocked,
the window is visible and the Camera (or QR scan) screen is open; the microphone only while a recording **with sound**
is running. Every other permission (location, notifications, screen capture, clipboard, MIDI, …) stays denied.
Windows itself does not ask per desktop app: camera and microphone must be allowed under **Settings → Privacy &
security → Camera / Microphone → "Let desktop apps access your camera / microphone"**. If they are off, the app says
"Camera access was refused". The webcam light shows when the camera is on.

### Sharing with another Private Vault (PC, Android, iPhone)

1. **Sharing → My vault code** shows your vault code as a QR code and as text (`PVID1:…`). It contains only public
   keys and the name you choose (the app asks you to choose one while it is still "Private Vault PC", so contacts
   can tell PC vaults apart). Let them scan the QR, or **Save as .pvid file…** and hand that over.
2. **Add a contact**: scan the other vault's QR code with the webcam (**Scan QR with camera**), paste their code, or
   open their `.pvid` file. The app shows a **safety code** (six groups of five digits). The other person adds you
   and sees a safety code too. Compare the two **in person or on a voice call you trust**. Only if every digit
   matches, choose the name you want to see for this contact (**Save this contact as**, pre-filled with the name in
   their code; two contacts cannot have the same name) and press **The codes match – add contact**. The first time
   after each unlock the app asks for your vault password; then a Windows dialog shows the safety code once more:
   click **Add contact** only if it is still the same. Contacts are stored encrypted inside the vault.
3. **Send**: open an item, **Send to contact…**, pick the contact (each is shown with the first group of its safety
   code), confirm in the Windows dialog that names the item, the contact and its safety code (and enter the vault
   password if it is the first sharing action since unlocking), choose where to save the `.pvshare` file. Move
   that file to them any way you like (USB stick, e-mail, chat): it is ciphertext that only their vault can open.
4. **Receive**: **Sharing → Receive a package…** and pick the `.pvshare` file. It is checked (for this vault, from a
   confirmed contact, signature, every chunk, photo/video type) and decrypted straight into the vault. A package from
   anyone who is not a confirmed contact, or a damaged/altered one, is refused and nothing is stored.
   If the sender marked the item with a display rotation (`rot`, e.g. a portrait video from a phone), it is stored
   (encrypted) with the item and the photo/video is shown turned upright in the grid and viewer; sending it on keeps
   the rotation. Webcam photos and videos are upright and carry none.

Your vault's keys are created on first use of Sharing, stored encrypted under the vault key, usable only while
unlocked, and destroyed by **Wipe vault** (a new vault gets a new code; contacts must pair again). If the sharing
keys file (`share.pvd`) is found missing, or older than the last version the vault wrote (`share.ver`, a version
number MACed with the vault key), the Sharing screen says so in red instead of carrying on silently.

## Limits (be honest with yourself about these)

- **Windows has no per-app sandbox.** Any program running as your Windows user while the vault is unlocked — malware, a remote-access tool, a debugger — can read the app's memory or the screen. A keylogger can capture the password. An administrator (or anyone who can boot the PC from other media and install something) can do the same. No desktop vault can prevent this; "hack-proof" is not achievable on a general-purpose PC. What this app does guarantee: files at rest are unreadable without the password, and the app itself offers no way to share or export.
- **Forgotten password = vault gone.** There is no recovery, by design.
- **The Windows-account layer ties the vault to this Windows account on this PC.** Reinstalling Windows, deleting the account, or an administrator *resetting* (not changing) the account password destroys that layer and with it the vault. There is deliberately no export, so there is no backup either: keep originals you cannot afford to lose somewhere else, or accept the risk.
- **The whole `%APPDATA%\Private Vault` folder is one unit, not just `vault`.** The Windows-account layer needs the `Local State` file that sits next to the `vault` folder. Never delete, "clean" or partly restore that folder. As a safety net the app keeps a copy of `Local State` inside the vault folder (`os-state.bak`, protected by Windows for your account like the original) after each successful unlock and puts it back at the next start if the original is missing or was reset. This safety net has **not been tested on a real Windows PC yet**; if unlocking ever reports that the operating-system key layer could not be opened although the password is right, this file is the cause.
- **Network blocking has an edge.** Everything a web page's script can do is blocked (requests, DNS, WebSocket, WebRTC UDP; checked by the test suite). The WebRTC restriction is enforced inside the page process, so an attacker who achieves native code execution there (a browser-engine exploit triggered by a crafted media file) is stopped only by the Chromium sandbox, not by these settings. Do not import files from people you do not trust.
- **Anyone at your unlocked Windows session can wipe the vault without the password** (lock screen → Wipe vault). That is the point of a panic wipe; it destroys, it never reveals.
- **No vault location choice, no free-space check.** The vault is on the system drive under `%APPDATA%`. When the disk fills up, the import stops and says "not enough disk space"; the originals are untouched.
- **Unsigned build**: SmartScreen warning; some antivirus tools distrust unsigned portable apps. A code-signing certificate fixes that.
- **Screenshots are blocked only on Windows and macOS**, not on Linux. A phone camera pointed at the screen always works.
- **Removing originals is best effort.** SSDs remap blocks, NTFS may keep old data in journals/shadow copies, and cloud-synced folders (OneDrive, Google Drive, iCloud), backups and "Recent"/thumbnail caches of Windows Explorer or other apps can keep copies or the file name. Delete those yourself.
- **While unlocked, the key and decoded pictures are in RAM.** They can end up in the Windows pagefile or hibernation file. Use BitLocker (device encryption) to cover that and a stolen disk.
- The attempt delay only slows guessing inside the app. Someone who copies the vault folder can guess offline at scrypt speed, so the password strength is what counts (helped on Windows by the account layer).
- A video longer than 3 minutes watched without touching mouse or keyboard will hit the idle lock.
- Minimizing the window during an import locks the vault and cancels the import (items already finished stay; the one in progress is discarded, its original untouched). A long import itself counts as activity in all its phases (encrypting, verifying, removing the original), so the idle timer does not interrupt it.
- If a wipe cannot delete every file (for example antivirus holding one open), the key file is still destroyed first, the app says so, and the leftovers (unreadable without the key) are removed at the next start.
- **A sent item cannot be taken back.** Once a contact has received it, it is in their vault. Deleting it in yours, removing the contact or wiping your vault does not remove it there. Replaying a package only imports the same item again.
- **The recipient sees the item.** Their vault has no export, but they (or anyone at their unlocked device) can photograph the screen. Share only what you would show that person.
- **Pair in person or by voice.** The safety code protects against someone swapping the vault code on the way (a chat or e-mail you do not control). It only works if you compare it over a different channel than the one that carried the code, ideally face to face. Never confirm a code you were sent in the same message as the vault code.
- A `.pvshare` file is ciphertext, but not anonymous: its header carries the sender vault's public signing key and a fingerprint of the recipient's key, and its size shows roughly how large the item is. Its file name is whatever you choose in the save dialog (the default is generic). The item's original name travels encrypted inside and is shown to the recipient.
- **Removing a contact is not rollback-proof.** Someone who can write to your vault folder (but has no password) can put back an older copy of `share.pvd` and a removed contact is trusted again. The app detects this and warns on the Sharing screen, but only if `share.ver` was not rolled back too; a copy of both files taken together is not detected (that would need state outside the folder, such as a TPM, which the app does not use). The same holds for deleting both files (a new vault code is then made without a warning). Check your contact list after anyone else had access to the PC. Item files have the same limit: an old deleted item can be put back by someone who kept a copy.
- **Sharing at an unlocked PC**: the vault password is asked once per unlock before the first contact is added or the first item is sent; after that, until the vault locks, anyone at the PC can send items to *existing* contacts (each needs a click in a Windows dialog). Lock the vault (or Windows) when you leave. The password is typed into the app's page, so a compromised page (see "Code injection") could capture it, as it could on the unlock screen.
- Your vault code and the name in it are public: anyone you give it to can see the name. The name is display-only for the other side; the keys and the safety code are what count.
- **Camera**: Windows' camera/microphone privacy switches apply to all desktop apps at once (there is no per-app prompt for desktop apps). A recording interrupted by minimize/lock/sleep/wipe is discarded, not saved. Recorded MP4 files are fragmented (no index at the end): the player reads every fragment header when it opens one (a 5-minute, 190 MB fragmented MP4 opened in about 2 s with its full duration and seeked to the end in under 0.1 s here). WebM recordings (fallback, and older items) have no seek index; the app adds the duration so the player can seek, but seeking far ahead in a very long recording reads through the file up to that point (fast, but not instant). QR scanning needs a sharp, well-lit code filling a good part of the picture.
- The camera is granted to the app's own page only; a renderer compromise (see "Code injection" above) could use it while the camera screen is open, as it could read the vault itself.

## Develop / test

```
npm ci
node node_modules/electron/install.js      # once, downloads the Electron binary
npm test                                   # crypto, file-format, store, sharing-format (spec vectors + reference interop), recording and vendored-QR unit tests (plain Node)
npm run test:electron                      # the same unit tests inside Electron's runtime (BoringSSL, as in the app)
npm run test:e2e                           # full app tests (one vault, then two vaults sharing + camera); needs Playwright (npm i -g playwright). Linux headless: xvfb-run -a npm run test:e2e
npm run dist:dir                           # unpacked Windows build in dist/win-unpacked
npm run dist:win                           # portable exe + zip
```

Layout: `src/vaultcrypto.js` (format + key wrapping, no Electron) · `src/vault.js` (store, recordings) · `src/pvshare.js` (PVS1/PVID1 sharing format, streaming, no Electron) · `src/contacts.js` (identity keys + contacts, encrypted) · `src/webm.js` (duration fix for WebM recordings) · `src/osstate.js` (Local State backup) · `src/main.js` (hardening, protocol, permissions, IPC) · `src/preload.js` (bridge) · `renderer/` (UI) · `vendor/` (QR encoder/decoder, see `vendor/VENDORED.md`).

The two-vault e2e test gives Chromium a fake camera with `--use-fake-device-for-media-stream` (vault A's fake camera
shows vault B's QR code from a generated `.y4m` file, so the webcam scan is really exercised). It does not use
`--use-fake-ui-for-media-stream`: that switch makes Chromium grant camera and microphone **without** asking
Electron's permission handler. The packaged app refuses to start with any of these fake-capture switches.

### Not yet verified on Windows

Everything above was tested on Linux; the Windows build was only cross-built. Before trusting it with real media, run the portable exe once on Windows 10/11 and check: create vault → `key.json` lists `["password","os"]` and `vault\os-state.bak` appears within a minute; import a photo and a large video, play and seek; a screenshot of the window is black; minimize, Win+L and sleep each lock; close the app, rename `Local State`, start again → unlock must still work (restored from the backup); wipe (native confirmation appears) and re-create; start `Private Vault.exe --remote-debugging-port=9222` → it must exit immediately. Camera: with a real webcam take a photo, record with and without sound, seek in the video; the recordings must be named `.mp4`; send one with sound to an iPhone vault and check picture and sound there. Which types Windows Chromium supports and what it writes can be checked from source with `npm run test:e2e` (fake camera; it prints a `NOTE: MediaRecorder.isTypeSupported` line, and with `PV_SAMPLE_OUT=<file>` set it writes the test's own fake-camera MP4 there and prints `ffprobe` output: expected `h264` + `aac`); turn "Let desktop apps access your camera" off → the app must say access was refused. Sharing: pair with a phone running the Android or iPhone app (scan the phone's QR with the webcam, let the phone scan the PC's QR), compare safety codes, send a photo and a video both ways. Interop was so far tested only against the spec's test vectors and its Node reference implementation, not against the phone apps themselves.

File format: `"PVD1"` then records of `nonce(12) | ciphertext(≤1 MiB) | tag(16)`; AAD = `"PVD1" | item id | kind (bin/thm/meta) | chunk index (u64) | last flag`.
