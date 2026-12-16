# Private Vault for PC (Windows 10/11)

Offline, encrypted photo and video vault. Desktop sibling of the Android app in `../private-vault`.
Electron, plain JavaScript, **no runtime npm dependencies** (only `electron` and `electron-builder` to build).
Also runs on Linux and macOS.

## What blocks sharing / leaks

| Threat | Protection |
|---|---|
| Another person opening the files | Every photo, video, thumbnail and its name/date is AES-256-GCM encrypted. Files on disk are named with random ids only. |
| Guessing the password | Key derived with scrypt (N=2^17, r=8, p=1, 32-byte random salt): each guess costs ~128 MB of RAM and noticeable time. Minimum 10 characters. Wrong attempts in the app get a doubling delay (1 s, 2 s, 4 s … up to 5 min). |
| Vault folder copied to another PC / account | On Windows the wrapped key gets a second layer from the Windows account (Electron `safeStorage`: an AES key that Windows DPAPI protects for your account, kept in the app data folder's `Local State` file). The copy is useless elsewhere even with the password. (macOS: Keychain. Linux: only when a real keyring is present; otherwise password only. `key.json` records which layers were used.) |
| Tampering, swapping, truncating files | 1 MiB chunks, each authenticated; the tag binds item id + kind + chunk number + last-chunk flag. Any change is detected and the item refuses to open. |
| Upload / network | The app has no network code. All requests except its own internal `vault://` scheme are cancelled, DNS is disabled, the only configured proxy is a dead address, WebRTC is restricted so it cannot send UDP (STUN/ICE) to anyone, every permission request is denied. No auto-update, telemetry or crash upload. (See Limits for what this does not cover.) |
| Share / export / "Save as" / print / drag-out / copy | None of it exists: no export code, downloads cancelled, print and save shortcuts blocked, drag and copy of media blocked, no context menu, no application menu, new windows and navigation blocked. |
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
5. Formats Chromium cannot decode (HEIC, some HEVC/MOV, AVI, WMV…) are still imported and encrypted; they show a "Preview not supported" tile.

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

## Develop / test

```
npm ci
node node_modules/electron/install.js      # once, downloads the Electron binary
npm test                                   # crypto, file-format and store unit tests (plain Node)
npm run test:e2e                           # full app test; needs Playwright (npm i -g playwright). Linux headless: xvfb-run -a npm run test:e2e
npm run dist:dir                           # unpacked Windows build in dist/win-unpacked
npm run dist:win                           # portable exe + zip
```

Layout: `src/vaultcrypto.js` (format + key wrapping, no Electron) · `src/vault.js` (store) · `src/osstate.js` (Local State backup) · `src/main.js` (hardening, protocol, IPC) · `src/preload.js` (bridge) · `renderer/` (UI).

### Not yet verified on Windows

Everything above was tested on Linux; the Windows build was only cross-built. Before trusting it with real media, run the portable exe once on Windows 10/11 and check: create vault → `key.json` lists `["password","os"]` and `vault\os-state.bak` appears within a minute; import a photo and a large video, play and seek; a screenshot of the window is black; minimize, Win+L and sleep each lock; close the app, rename `Local State`, start again → unlock must still work (restored from the backup); wipe (native confirmation appears) and re-create; start `Private Vault.exe --remote-debugging-port=9222` → it must exit immediately.

File format: `"PVD1"` then records of `nonce(12) | ciphertext(≤1 MiB) | tag(16)`; AAD = `"PVD1" | item id | kind (bin/thm/meta) | chunk index (u64) | last flag`.
