---
name: mopc-video-editor-pipeline
description: "Setup and location of the AI video-editing pipeline built for MOPC social media reels, per Brad Bonanno's \"AI Video Editing Playbook\""
metadata: 
  node_type: memory
  type: project
  originSessionId: fdf9ba8e-0889-4509-adca-68eacb1d735a
  modified: 2026-09-07T00:43:59.868Z
---

Built from `~/Downloads/ai-video-editing-playbook.pdf` (Brad Bonanno's build spec).
Runs inside **WSL2 Ubuntu 26.04** (chosen over native Windows tools per the user's
explicit choice, even though ffmpeg/node/python/uv/git were already installed natively
on Windows too) — home at `/home/diaba`, workspace at `~/video-editor`
(`\\wsl.localhost\Ubuntu\home\diaba\video-editor` from the Windows side).

**Stack status (updated 2026-09-06):** ffmpeg, node 22, python3, uv, git-lfs, and the
Claude Code CLI are all installed inside WSL (npm global prefix repointed to
`~/.npm-global` to avoid needing sudo for the CLI install).
- **WhisperX: now installed and confirmed working** (2026-09-06) — isolated `uv` venv at
  `~/video-editor/.venv-whisperx`, Python 3.11 (not system Python 3.14 — torch/whisperx
  compatibility), `torch 2.8.0+cu128`. Per the `rough-cut` skill's own rule, never
  installed into system Python.
- **HyperFrames: confirmed working** via `npx --yes hyperframes` (v0.8.29) — no
  persistent install needed, npx handles it.
- **Higgsfield MCP: still not connected**, genuinely unresolved as of 2026-09-06. A
  `claude.ai higgsfield` connector exists at the session level (this Windows-side Claude
  Code session, OAuth via `https://mcp.higgsfield.ai`), but running `/mcp` here
  authenticated a *different* connector (Atlassian) instead by mistake, and it's still
  unconfirmed whether a session-level `claude.ai` connector would even carry over to
  the WSL-side Claude Code CLI, which is a separate installation with its own MCP
  config. Needs the user to run `/mcp` again and specifically pick "claude.ai
  higgsfield," then separately check inside a WSL `claude` session whether it appears
  there or needs its own `claude mcp add`. Only blocks Stage 3 (AI b-roll) for beats
  with no real footage coverage — doesn't block Stages 1, 2, 4, 5.
- The `watch` review plugin's install status was not independently re-verified this
  session — treat as unconfirmed, not resolved, until actually checked.
**Rebuild gotchas found fixing Sharon's pacing (v2, 2026-09-06) — apply to every
future HyperFrames/caption build on this machine:**
- **Never load GSAP from a CDN in a HyperFrames composition** — caused a hard
  `Navigation timeout of 10000 ms exceeded` in the headless-browser render.
  Self-host `gsap.min.js` in each composition's own `assets/` folder instead.
- **ASS `BorderStyle=3` (opaque box) takes its fill color from `OutlineColour`,
  NOT `BackColour`** — an easy wrong assumption that renders a solid black box
  instead of the intended brand color until corrected.
- **An alpha-capable `.mov` render turns black once composited/re-encoded to
  `yuv420p`** (alpha channel gets discarded, RGB defaults to black) — render as
  opaque `.mp4` instead when the final composite doesn't actually need
  transparency (e.g. a full-frame end card).
- **The downloaded `chrome-headless-shell` binary is still missing
  `libnspr4`/`libnss3`/`libnssutil3`** even after the `chromium-browser` apt
  install fixed the main chromium binary — worked around without needing
  another `sudo apt install` by pointing `LD_LIBRARY_PATH` at the libraries
  already bundled inside the installed chromium **snap** package
  (`/snap/chromium/<rev>/usr/lib/x86_64-linux-gnu` — revision number varies,
  check `snap list chromium` or `ls /snap/chromium/`).

- **`08-testimonial-story`** (one of 10 skills from `rediumvex/ai-video-generator-claude`,
  installed 2026-09-06 at `~/.claude/skills/01-viral-hook` through `10-podcast-visual`
  inside WSL) is a Seedance 2.0/Higgsfield prompt-engineering skill for testimonial-style
  AI video — directly relevant to Stage 3 (`ai-broll`) once Higgsfield actually connects,
  same target platform. Worth trying for any beat that genuinely needs AI-generated
  footage instead of real b-roll.

**Workspace scaffold — corrected 2026-09-06:** `CLAUDE.md` (pipeline contract), `brand.md`
(fully interviewed and corrected — see [[mopc-brand-facts]]), `assets/{fonts,logos,sfx}/`
(fonts and logos populated, sfx still empty), and all five pipeline skills in
`.claude/skills/{rough-cut,graphics,ai-broll,finishing-pass,export}/SKILL.md` (plus
`fish-audio-api`/`fish-audio-sdk` skills also present there, likely for the "alternative
voice-over" part of Sharon's still-open Sept task).
- **`styles/editorial/` is NOT a starter template anymore** — prior memory was stale. A
  real two-pass style analysis was completed against `V3 SENIOR VALET` (verified
  frame-by-frame, against its actual raw source, Gary & Lynn's interview) — see
  [[mopc-footage-and-style]] for the load-bearing findings.
- **`projects/` has an active job**: `river-john-pickleball-park` (Sharon Myra's
  testimonial — directly the one flagged open in femudesign's Sept 1–5 task list).
  Stage 1 (rough cut) complete as of 2026-09-04, transcribed via the ffmpeg
  whisper.cpp fallback filter (pre-dates the WhisperX install — segment-level timestamps
  only, not word-level forced alignment; consider re-cutting with WhisperX for tighter
  trims). Stage 2 (graphics) build started 2026-09-06 — see [[mopc-footage-and-style]]
  for the agreed plan.

**Workflow, 2026-09-06: upload each completed stage's output to Drive as it finishes.**
Destination: `MOPC Working (Amy) → Video Pipeline Outputs → <project-name>` (created this
session; mirrors the WSL `projects/` structure, one Drive subfolder per project).
**Don't push video files through the Drive API/MCP tools directly** — even a ~28MB clip
is impractically large as inline base64 there. Instead copy the WSL output file to the
Drive-for-Desktop-synced path on the Windows side, `G:\My Drive\MOPC Working
(Amy)\Video Pipeline Outputs\<project-name>\`, and let Drive for Desktop handle the
actual upload. Verify no duplicate folder got created (check via `search_files` by
parentId) if the local sync might not have caught up yet with a just-created API folder.

**Decision recorded 2026-09-05/06:** the WSL pipeline is the exclusive tool for MOPC
video work going forward. The `video-use` and `video-editing-skill` tools installed the
same day on the Windows side are unrelated to MOPC — fine to keep for other/non-MOPC
video work, but don't use them for anything in this project.

**HyperFrames/chromium environment gotchas (found building Sharon's Stage 2, 2026-09-06)
— apply to every future graphics/b-roll build on this machine:**
- **WSL had neither `unzip` nor a working headless-Chrome runtime by default.**
  HyperFrames' own downloader needs `unzip`; the browser itself needs
  `libnspr4`/`libnss3`/etc. Fixed once via `sudo apt-get install -y unzip
  chromium-browser` (apt pulls the full shared-library chain automatically — more
  reliable than installing individual libs). Should not recur now that it's installed,
  but if a fresh WSL instance is ever used, redo this first.
- **The MOPC logo SVG (`assets/logos/MOPC_Logo_Colour.svg`) will not rasterize via an
  `<img>` tag in this chromium-browser** — comes out as a stuck "broken image"
  placeholder regardless of whether it's a file path, base64 data-URI, or
  width/height-fixed. Root cause: this gradient-heavy Illustrator-exported SVG doesn't
  survive chromium's `<img>` decode path here. **Fix: inline the raw `<svg>` markup
  directly into the DOM** (native vector rendering, skips the `<img>` decode step
  entirely). Verify visually, not just by pixel-count or file-exists checks — the
  placeholder icon itself has nonzero non-transparent pixels, so a naive check can pass
  on the broken output.
- **Don't trust a rendered "transparent" WebM/VP9 overlay without checking for an
  actual alpha channel** (`ffprobe` pixel format) — one render came back `yuv420p`
  (no alpha) despite looking transparent in preview. Render transparent overlays as a
  PNG sequence instead, which guarantees RGBA.
- A non-fatal `[Browser:ERROR]` about a malformed `<path>` `d` attribute logged during
  one render (likely an SVG gradient-def parsing quirk) — didn't affect the visible
  output on inspection, but worth knowing if the same logo SVG misbehaves elsewhere.

**More gotchas found building Stage 3 (b-roll splice), 2026-09-06:**
- **`G:\` (Google Drive for Desktop) is not reachable from inside WSL at all** —
  `/mnt/g` doesn't exist, and a full WSL restart didn't fix it (Drive's virtual-drive
  filter likely isn't enumerable by WSL2's automount the way a real partition is).
  Manual `sudo mount -t drvfs G: /mnt/g` would probably work but needs sudo. Workaround
  used successfully: copy just the specific needed source files from the Windows side
  via `Copy-Item 'G:\...' '\\wsl.localhost\Ubuntu\home\diaba\...'` rather than mounting
  anything — fine for a handful of files, don't try to bulk-copy everything this way.
  The actual Windows path to femudesign's RAW footage:
  `G:\.shortcut-targets-by-id\1uhJdtOHGNbD0DsHKm8UKuczi1VcLG0q4\MOPC Network\Marketing\Videos Photos\RAW\` (a shared, not-owned folder — doesn't appear under the friendly `G:\My Drive\MOPC Network\...` path at all, only under this hidden shortcut-target path).
- **A reframe filter chain (4K 16:9 → 1080×1920 sharp-center + blur-fill) can leave a
  stray non-1:1 sample aspect ratio** that silently breaks FFmpeg's `concat` filter
  later when splicing against a base that's SAR 1:1. Fix: explicit `setsar=1` right
  after the overlay step.
- **WSL's `/tmp` can get cleared mid-session** (looked like a tmpfs reset) — caused a
  review-frame extraction to silently fail until traced to a missing directory. Don't
  assume a `/tmp` path from earlier in a long session still exists; recreate it or use
  a path inside the project instead.
- **The fast/default `mpdecimate`-based duplicate-frame check can false-positive
  alarmingly close to the documented ~25% bug threshold (hit 24.6% once) on ordinary
  locked-off interview footage**, because it catches perceptually-similar frames, not
  exact duplicates. Confirm with a strict exact-match re-check before concluding the
  real composite bug is present — the real number that time was 0.78%, well under the
  clean 3% bar.
- **`footage.md`'s Sharon b-roll summary undersold her footage** — it only mentioned
  the truck/dashboard branding shots, missing a full technician-install sequence
  (clips 2948–2958: exterior antenna mount, ladder carry, rooftop mount, and
  technician-with-Sharon at the doorway). Corrected in `footage.md` directly,
  2026-09-06 — a reminder that a "full review" note can still undersell footage in its
  written summary even when every clip really was watched.

**Caption-burning gotchas found building Stage 4, 2026-09-06 — apply to every future
caption pass on this machine:**
- **Don't use FFmpeg's `subtitles=file.srt:force_style=...` for plain SRT input on this
  machine — write a proper hand-authored `.ass` file instead.** Root cause never fully
  isolated, but reliably reproduced: SRT-to-ASS auto-conversion plus `force_style`
  overrides caused captions to render then silently vanish entirely off-canvas once a
  custom `MarginV` was added (worked fine with no `MarginV`, or a small one like 100;
  broke completely at 500/640 — not a clean linear threshold, and `original_size=WxH`
  did NOT fix it). Also caused wildly oversized auto-wrapped text (a short one-line
  caption wrapped into 4 lines) — strongly suggests a PlayResX/PlayResY scaling
  mismatch in the SRT→ASS shim that `force_style` can't reliably override.
  **The fix that worked**: write a real `.ass` file with an explicit `[Script Info]`
  block declaring `PlayResX`/`PlayResY` matching the actual video resolution exactly,
  a proper `[V4+ Styles]` line (not force_style overrides) for font/size/color/margin,
  and manual `\N` line breaks in each `[Events]` Dialogue line instead of relying on
  auto-wrap. Use the `ass=file.ass` filter, not `subtitles=`.
- **ASS timestamps are `H:MM:SS.CS` — centiseconds, exactly 2 decimal digits, never
  3.** A single line accidentally written as `0:00:49.995` (3 digits) caused that
  caption to stay stuck on screen for several extra seconds, bleeding into the next
  scene (in this case, into the end card) — not a parse error, a silent wrong-duration
  bug. Always use exactly 2 digits after the decimal point.
- **Fontconfig didn't resolve the brand's variable font (`Montserrat[wght].ttf`) via
  the `subtitles` filter's `fontsdir=` option** — silently fell back to DejaVu Sans
  despite `fc-scan` on the raw file correctly showing "Montserrat" at multiple named
  weights. `fontsdir` builds an isolated/temporary fontconfig lookup that doesn't
  handle this variable font's named instances the same way the real system cache does.
  **Fix: actually install the font** — `cp *.ttf ~/.local/share/fonts/ && fc-cache -f`
  — then reference it as a normal system font (no `fontsdir` needed). Verify with
  `fc-match Montserrat` before trusting any render; check the ffmpeg log's
  `fontselect:` line names the right file, not a system fallback.
- **Frame-accurate review requires care with `-ss` seeking**: `-ss` placed BEFORE `-i`
  does input seeking and resets output timestamps near zero — fine for grabbing a
  preview frame from an already-fully-rendered file (minor keyframe-seek imprecision
  only), but fatal for testing a filter chain against a short trimmed clip, since a
  filter like `subtitles=`/`ass=` still matches against the ORIGINAL absolute
  timestamps in the caption file, which will never be reached in a short seeked clip.
  Use `-t N` (output duration limit, native timestamps from 0) for filter-chain tests
  instead of `-ss N -t M` before `-i`.
- **Git Bash's MSYS layer auto-converts Unix-looking bare path arguments** (e.g.
  `~/foo` or `/home/diaba/foo` passed directly as a `bash` argument to `wsl.exe`) into
  Windows paths before `wsl.exe` ever sees them, silently breaking the command. Always
  wrap the actual WSL-side command inside a quoted `bash -lc "..."` string — paths
  inside quotes aren't touched by MSYS's conversion. Prefer writing any nontrivial
  script via the Write tool to a local file and copying it in via
  `Copy-Item ... '\\wsl.localhost\Ubuntu\...'` (PowerShell, not Git Bash's `cp`, which
  mangles the same `//wsl.localhost` UNC paths) rather than fighting heredoc/escaping
  across the Bash-tool → wsl.exe → inner-bash quoting boundary.

**Grade + assembly gotchas found doing Sharon's v2 re-edit, 2026-09-06 — apply to every
future cut:**
- **The MOPC raw interview footage is backlit/hazy with a lifted black floor** — it needs
  a real grade, not a token `eq`. Working chain (tune per clip): `format=yuv420p,
  colorlevels=rimin=0.075:gimin=0.085:bimin=0.105:romax=0.98, eq=contrast=1.17:
  saturation=1.34:gamma=0.97, colorbalance=rm=0.05:gm=-0.01:bm=-0.06:rs=0.02:bs=-0.03,
  unsharp=5:5:0.45` then a global polish pass `colortemperature=temperature=5500:mix=0.30`
  + mild `eq`. Over-correcting (romax<0.8 + gamma<0.9) pushes skin murky green — back off.
- **Accurate seek on `interview-sharon.mxf` (h264-in-MXF): `-ss` BEFORE `-i` yields a
  BLACK clip** (decoder never catches a frame for the whole trim). Must use coarse
  `-ss <t-N>` before `-i` + fine `-ss <N>` after `-i`. Single-frame grabs with `-ss`
  before `-i` are fine; continuous filtered trims are not.
- **`bc` prints `.5`, not `0.5`; ffmpeg rejects `-ss .5` as "Invalid duration".** Use
  integer coarse seeks, or `printf`/`awk` to force a leading zero.
- **`rough-cut.mp4`'s audio was already clipping** (+0.1 dBTP, exported hot). Always end
  the finishing pass with `loudnorm=I=-14:TP=-2` **plus** `alimiter=limit=0.79:level=disabled`
  — loudnorm alone still overshot to +1.6 dBTP after the endcard concat re-encode.
- **9:16 sharp-band reframe for this style**: crop a ~0.831-ratio portrait region from the
  4K (talking head `crop=1579:1900:1170:90`), `scale=1080:1300`, overlay at y=180 over a
  `gblur=sigma=44` fill of the same source. One band geometry for the whole reel.
- **Deliverable bitrate**: femudesign's 9x16 exports are low (~2.2Mbps / 15MB for ~58s).
  Match that — `crf 23 -maxrate 4200k` gave ~17MB, and SendUserFile caps at 30MB anyway.
- **HyperFrames renders reused as-is from `build_v2`**: `hookcard-render/` (176 PNGs,
  ~5.9s outline title), `watermark-v2-render/` (1481 PNGs), `v2-work/endcard_with_audio_v2.mp4`
  (3s light-bg end card). No need to re-render these for a re-cut of the same length.

**Raw footage source** (not yet copied into any job's `raw/`): Google Drive, MOPC
Network → Marketing → Videos/Photos → RAW, containing `Interviews/`, `B-rolls/`,
`Drone/`. Confirmed inventory as of 2026-09-05:
- **Interviews/** — 8 large `.MXF` files, one per subject: Sharon (Pickleball, also has a
  duplicate "Copy of ... - Copy" file — dedupe before ingest), Chris (Pharmacy), Brad
  (split across 2 files, "1of2"/"2of2"), Jeff, Carly, Gary & Lynn (Residential), plus one
  unlabeled `437_2922.MXF` whose subject isn't identified — confirm before use.
- **B-rolls/** — organized into per-person subfolders matching the interview subjects
  (Chris, Jeff, Gary & Lynn, Carly, Sharon, Brad) plus a `Lions Club (No Interview)`
  subfolder (B-roll only, no matching interview). **`B-rolls.zip` at this folder's top
  level is 0 bytes — broken/empty, don't rely on it; use the per-person subfolders.**
- **Drone/** — 23 DJI `.MP4` clips, all from a single shoot day (2026-06-29, filenames
  `DJI_20260629*`), sequentially numbered 0060–0081.

**Correction to prior memory:** femudesign (or a prior editor) has already produced
**finished cuts outside this WSL pipeline**, sitting in `Videos/Photos → EDITED`:
`V1 ― THE SWITCH.mp4`, `V2 ― LOCAL PHARMACY BUSINESS.mp4`, `V3 ― SENIOR VALET - LOCAL
SUPPORT.mp4` (plus a shorter `MOPC_V3_SeniorValet_FULL_9x16_Reel.mp4` re-export) under
`Testimonials Videos`, and `MOPC_General_FINAL.mp4` + `Copy of V4_MOPC_voz_off.mp4`
("voz off" = Spanish for voiceover — femudesign appears to be a Spanish-speaking agency,
consistent with the Spanish-language GA4 dashboard exports in Reports) under
`General Video`. These are the **source interviews these V1/V2/V3 cuts were made from**
— see [[mopc-reel-production-spec]] for the shot-by-shot plan to re-cut them into the
nine short-form reels (R1.1–R3.3). "No video has been edited yet" only ever meant *within
the new WSL pipeline* — pre-existing femudesign cuts already exist and may be useful
reference or reusable source, not a contradiction of the build-first instruction.
