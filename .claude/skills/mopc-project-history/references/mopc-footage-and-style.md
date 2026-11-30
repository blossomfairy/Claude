---
name: mopc-footage-and-style
description: "Verified findings from full frame/transcript review of MOPC's raw interview footage and two-pass style analysis of the shipped V1/V2/V3 reels — load-bearing for any reel-cutting work"
metadata: 
  node_type: memory
  type: project
  originSessionId: 7e65846a-0377-4160-963d-3071d45af11b
  modified: 2026-09-30T02:05:07.056Z
---

Full detail lives in the WSL pipeline itself — `~/video-editor/footage.md` (footage
review) and `~/video-editor/styles/editorial/style.md` (style analysis), both built
2026-09-04/05 via direct frame extraction + full transcript review, not filename
guessing. This memory is the load-bearing summary a future session needs without
re-reading both files in full. See [[mopc-video-editor-pipeline]] for pipeline status
and [[mopc-reel-production-spec]] for how this corrects the written creative brief.

**Why this matters:** MOPC will be the main project for a while — this is hard-won
production knowledge (which parts of 6 interviews are usable, what the actually-shipped
style really looks like vs. what the brief says) that would otherwise get re-derived
from scratch, or worse, contradicted by naively following the written brief.

## Cross-subject footage patterns (confirmed across all 6 interviews)

- **Every interview is directed, not spontaneous**: an off-camera interviewer feeds a
  line, the subject fumbles a rough first take, gets redirected, and only the **final
  clean repetition** is usable. Never use the interviewer's voice or a rough first
  attempt in a cut.
- **A cross-subject tagline is deliberately cultivated**: "reliable, affordable, and it
  keeps us connected" (or close variants) was drilled into all six subjects the same
  shoot day — confirmed by the interviewer explicitly relaying one subject's phrasing to
  the next. Treat as an approved secondary tagline.
- **Competitor names must never be cut in**, whether or not they were caught/redirected
  on the day (Bell was caught and redirected for Gary & Lynn; Eastlink was NOT caught in
  Brad's take and is live in the raw audio — don't use it just because it's there).
- **A recurring installer/technician** (bearded, capped, "Built By Us For Us" shirt)
  appears across Gary & Lynn's, Chris's, Brad's, Jeff's, and Lions Club footage —
  deliberate "face of installation" continuity. Reuse deliberately in future cuts.
- **B-roll arrival arc** repeats at Gary & Lynn's, Brad's, and Jeff's: exterior
  establishing → technician walk-up/handshake → install → subscriber reaction.
- Shoot run by a Halifax-based marketing agency against `MOPC_Reel_Cut_Plan`, not
  improvised. Off-camera interviewer heard on mic, likely named "Tony."

## Verified style (from real two-pass analysis of `V3 SENIOR VALET`, against its raw source)

This is a **graphics-light testimonial style** — three shot types (detail/establishing,
direct-to-camera interview, candid vérité install footage), **no motion graphics at
all** in the body. Confirmed elements:
- **Frame treatment (the core technique)**: source footage sharp in a fixed center band,
  the same footage blurred+scaled fills top/bottom as letterbox background — used
  continuously on every frame, not just as an occasional fallback.
- **Reframing happens too**, not just letterboxing — crops in tighter on individual
  speakers before the blur-fill is applied, using extra source resolution as headroom.
- Hard cuts only, no crossfades. No PiP anywhere. No graphic title cards — subject ID
  happens in-camera (e.g. a hand-lettered name sign), not a text overlay.
- **End card (~3s): light/neutral background** (NOT navy — contradicts the written Reel
  Cut Plan), centered MOPC colour logo, green (`#99C15C`) pill button, white text. Reel
  audience segment changes the CTA: consumer default is "Check your address."
  (Gary & Lynn / V3, Carly / V1); Chris's business piece (V2) uses "Get a Quote" instead
  — end-card CTA is not universal, it varies by audience.
- Persistent small MOPC colour logo, fixed top-right, present in every interview frame
  (a watermark, not a per-beat graphic).
- Captions: burned in, white text, **no background scrim** — relies on stroke/outline
  contrast, sits ~2/3 down within the safe zone. Montserrat-consistent (not
  pixel-confirmed).
- Measured pacing: ~1 cut every 2.3 seconds — fast, social-native rhythm.
- Colour grade in the edit is visibly more saturated than the flat/desaturated raw
  footage — a real grading pass happens in post.
- Still unconfirmed (no reference yet uses them): hook-card font weight, stat-reveal
  treatment, PiP geometry — need an "explainer" format reference to fill in, not a
  testimonial one.

## Per-subject facts worth knowing before cutting

- **Gary & Lynn (the Dows)**: private waterfront residence, 2nd-year subscribers,
  previous provider was Bell (named then redirected).
- **Carly Ross**: Bridgeville Community Club, treasurer. **Naming conflict, unresolved,
  needs client confirmation**: the building's own signage reads "Community Club"
  (confirmed twice), but Carly calls it "Community Hall" on camera both times.
- **Brad Hartlin**: Pictou Lodge. The surname was confirmed 2026-09-29 by CBC and CTV reopening coverage (June 2025). He co-owns the lodge
  with his brother **Mark** (per the press). The earlier "wife Lydia" note is unverified. They deliberately dropped "&
  Resort" from the name (unplugged-escape brand positioning, in tension with the
  connectivity pitch). Had Eastlink ~1 month before switching (not redirected, don't
  use). ASR hears the name as Hartland/Artland/Hart. Always print it as **Hartlin**. Edited 2026-09-29, see
  [[mopc-brad-v1-reel]].
- **Jeff Parker**: Parker's Barn (wedding/glamping venue, opened 2015). Previously had
  unreliable satellite that dropped "every Saturday," his highest-traffic day.
- **Chris McLean**: Guardian [C.G.] Fulton Pharmacy, River John — owner/pharmacist.
  Anecdote: a power surge took them offline, MOPC had a tech on-site within an hour.
  His piece (V2) shows an **unconfirmed product name "MOPC FibreMax"** and tagline "The
  Way Internet Should Be" (on a technician's shirt) — neither appears in the Brand Style
  Guide or any campaign doc reviewed. Flag to the client before reusing either.
- **Sharon Myra**: River John Pickleball Park, events committee. Courts built ~3 years
  ago via member donations + grants + a Legion land partnership. Uses a Wi-Fi-dependent
  scheduler app for tournament sign-ups — her strongest, most product-relevant quote is
  about needing Wi-Fi for real-time schedule changes.

## Active use: Sharon's Stage 2 graphics plan (agreed 2026-09-06)

Per the verified style above (not the written brief), Sharon's cut gets: a persistent
top-right watermark over the full talking-head spine, plus a light-bg end card with
"Check your address." (consumer CTA, matching Gary & Lynn/Carly's category — Sharon's a
community-club testimonial, not a paying-business account like Chris). **No graphics on
any of the 7 talking-head segments** — deliberate, matching the proven graphics-light
style, not an oversight.

**Stage 2 complete and visually verified, 2026-09-06.** Output:
`~/video-editor/projects/river-john-pickleball-park/outputs/stage2-graphics.mp4`
(40.04s, 1080×1920, H264/AAC). Duplicate-frame composite check: 0.00% (gate ≤8%). Two
real technical gotchas found and fixed during the build — see
[[mopc-video-editor-pipeline]] for the durable technical notes so the next graphics
build doesn't rediscover them.

**Stage 3 (b-roll) complete and visually verified, 2026-09-06.** A real 0.246s A/V sync
bug was found and fixed post-delivery (trim arithmetic error) — corrected output is
`outputs/stage3-broll-fixed.mp4` (55.03s, supersedes the earlier `stage3-broll.mp4`,
which is kept only for comparison, not for further use). 7 real b-roll insertions (no
Higgsfield/AI generation needed — real footage covered every beat), including a full
technician-install sequence (clips 2948-2958) that the original `footage.md` review had
undersold. Duplicate-frame check: 0.78% (clean).

**Stage 4 (captions) complete and visually verified, 2026-09-06.** Output:
`outputs/stage4-captions.mp4` (55.03s). Captions burned in via a hand-authored `.ass`
file (`captions/sharon.ass`) — the naive `subtitles=file.srt:force_style=...` approach
silently failed (see [[mopc-video-editor-pipeline]] for the technical gotchas). Music
and SFX explicitly deferred — no licensed track or SFX samples exist yet; per the
`finishing-pass` skill's own rule, never fabricate or auto-source either.

**Stage 5 (export) v1, 2026-09-06 — SUPERSEDED.** `Sharon_RiverJohnPickleballPark_FINAL.mp4`
(55.03s) shipped flat: near-zero grade (milky/hazy), too-wide framing, only ~10 cuts
(V3 has ~25), audio clipping (+1.8 dBTP). The 5-stage pipeline deferred grade/reframe/
rhythm stage-to-stage and never actually did them; every gate measured technical
integrity, not resemblance to V1/V2/V3.

**Re-edit v2, 2026-09-06/07 — CURRENT DELIVERABLE, promoted 2026-09-07 to the primary
filename `Sharon_RiverJohnPickleballPark_FINAL.mp4`** (50.18s, ~17MB at ~2.7Mbps to
match V3's low-bitrate export). In `outputs/` + Windows Downloads + Drive
(`Video Pipeline Outputs → river-john-pickleball-park`), all three. The old flat v1 was
moved aside to `…_FINAL_v1_flat.mp4` (WSL `outputs/retired/`, Downloads, Drive) — kept
for comparison, not for use. Full-quality CRF-17 master: `graphics-build/v3-work/v3_final.mp4`.
What changed vs v1:
- **Real grade** built to kill the backlit haze (chain in [[mopc-video-editor-pipeline]]).
  Fought the milky look the same way femudesign fights their flat raw.
- **Punched-in reframe** from the 4K MXF (v1 pulled from an already-downscaled crop = no
  headroom). Consistent 1080x1300 sharp band @ y=180, face upper third, à la V3's singles.
- **~21 hard cuts / 50s (~2.4s avg)** — matches V3's measured 25/57s. B-roll threaded:
  the paddle-tap celebration from clip 2932 as the FIRST b-roll beat (right after "I'm on
  the events committee" — user asked for this specifically 2026-09-07; the tap+smile is at
  clip-time ~0.7-2.8s, NOT the first second which is mid-rally), then a net rally (2936),
  Sharon+friend on phone under the scheduler line (2942, cropped low to kill a blown sky),
  MOPC technician at the clubhouse door (2957), branded truck (2968). Structure/timing
  reused from the never-promoted `build_v2.sh` 23-piece concat; only pixels + audio rebuilt.
  Latest build script: `v3p5.sh`.
- **Audio fixed**: rough-cut base was already clipping (+0.1 dBTP). `loudnorm` I=-14 +
  `alimiter` → -14.0 LUFS / -1.4 dBTP, matching V3 exactly.
- **Captions**: plain white bold Montserrat 53, soft shadow, ~2/3 down. Dropped the green
  Josefin "badge" style a prior pass had wrongly added (testimonial style forbids it).
- **Kept**: light end card + "Check your address.", persistent top-right watermark, the
  ~6s outline hook card ("HOW A LOCAL CLUB STAYS CONNECTED"), the 7-segment selection,
  the afforded→affordable fix.
- Build scripts: `build_v3.sh` / `v3p1..v3p3.sh` in WSL `~`; work dir `graphics-build/v3-work/`.
- **Still no music** (user's call — no licensed track). Reopen `v3-work` to bed one + re-export.
- v1 `Sharon_RiverJohnPickleballPark_FINAL.mp4` kept for comparison, not for use.

**Three platform cuts, 2026-09-07 — DELIVERED.** From the same 7 Sharon soundbites, per
a QC table the user confirmed. In WSL `~/video-editor/projects/Production_Workspace/Sharon/`
+ Drive (`MOPC Working (Amy) → Video Pipeline Outputs → river-john-pickleball-park →
Production_Workspace → Sharon`):
- **cut1_master.mp4** 57.7s — YT/Google Ads. Full arc, hook card "How a rural pickleball
  club stays connected", install arc woven through (venue sign → scheduler phone 2943 →
  antenna mount 2955 → tech+Sharon door 2958 → MOPC truck 2967).
- **cut2_reel.mp4** 18.4s — IG/FB. Scheduler-utility angle only (seg4+seg5), hook "Their
  whole pickleball season runs on one app."
- **cut3_community.mp4** 37.3s — local FB. Community angle (cold-opens on "It really is a
  real community"), skips the scheduler detail, install mini-arc for the "locally built"
  beat.
- All: 1080x1920 / 29.97, audio from MXF streams a:2+a:3 amerged, cuts snapped to
  `transcript/silences.txt` pauses, loudnorm -14 + limiter (Cut1 -2.4 / Cut2 -1.3 /
  Cut3 -2.7 dB — Cuts 1&3 slightly quiet, limiter was at 0.74), endcard CTA
  "Check your address at mopcnetwork.ca", 0 dup frames.
- **v1.2 polish, 2026-09-07 — CURRENT, overwritten in place.** Fixed:
  - Dark install shots (antenna 2955, wall-mount 2951, doorway 2958) re-graded with
    `curves=preset=lighter` layered on the house grade — tech now well-lit vs sky.
  - **Track 2 (router/ONT hero) gap closed**: `Carly_2844.MXF` (hand-off of a small
    MOPC-branded ONT/modem unit, "Built By Us For Us" shirt visible, ~22-24s into the
    clip) copied from Carly's b-roll folder into Sharon's `broll/`. Inserted before
    seg7 in cut1 (replacing BV_truck), and replacing the duplicate BV_mini_a+BV_mini_b
    pair in cut3 (also shortens cut3 by ~2s and removes a near-duplicate shot — a
    quality win, not just a gap-filler).
  - Captions: fontsize 53→45, tracking tightened (Spacing -1), moved to true lower-third
    (MarginV 730→560), lighter outline/shadow (Outline 3→2, Shadow 2→1).
  - **Audio — hit a real bug, now fixed**: single-pass `loudnorm` + `alimiter` is
    unreliable on this concat-of-many-short-clips content — cut3 shipped at **-24.2
    LUFS** (unusably quiet) despite targeting -13. Root cause: loudnorm's linear mode
    silently falls back to "dynamic" normalization when the required gain would clip
    given true peak, and its gating heuristic doesn't handle abrupt speech/silence
    concat boundaries well. **Fix that actually worked**: measure `mean_volume` via
    `volumedetect` (dead-simple average level, no gating), then apply a flat `volume=NdB`
    gain + `alimiter` to match cut1's level directly — sidesteps loudnorm's EBU-gating
    quirks entirely. Also hit **`-v error` silently swallowing loudnorm/volumedetect's
    JSON/summary output** (both log at INFO level) — use `-hide_banner -nostats` instead
    of `-v error` whenever reading loudnorm or volumedetect text output.
  - Final: cut1 -13.1 LUFS/-1.1dBTP, cut2 -14.1/-0.4, cut3 mean-matched to cut1
    (-22.6 vs -22.3 dB mean_volume), all 0 duplicate frames.
- Build scripts: `build_sharon_3cuts.sh` / `fix_splits.sh` / `fix_broll_pieces.sh` /
  `normalize_pieces.sh` / `assemble_cuts.sh` in WSL `~`. Work dir `graphics-build/cuts-work/`.
- **Jeff + subject_2922 now transcribed** (WhisperX, word-level) in
  `~/video-editor/projects/_transcribe-inbox/out_jeff/` + `out_subject_2922/`. Jeff =
  Parker's Barn owner. Carly/Chris/Gary&Lynn already edited (V1/V2/V3); Brad still needs
  transcription.
- C: drive was 100% full mid-session; freed 80GB by deleting redundant `Footage Day 1`
  zips + a duplicate Sharon interview from Downloads. Drive-for-Desktop has no streaming
  mode (caches whole files to C:) — a "cloud-only" pipeline is not possible; pull raw into
  WSL once, process there, copy small exports back.

femudesign V3 9x16 reel measured this session (baseline to hit): 25 cuts / 57.7s,
-1.4 dBTP, -14.6 LUFS integrated, has a music bed ~-18dB. The style file's
"~1 cut every 2.3s" number is load-bearing — v1 missed it by half.

**Reclaimable scratch, not yet cleared (informational, per the export skill this is a
separate/optional step)**: `broll/` (copied source clips) ~7.2GB, `graphics-build/`
~261MB. `raw/` (23GB) and `outputs/` are explicitly off-limits to any space-reclaim
pass, per the skill's own rule.

**This is the first full pipeline run to completion (Stages 1-5) for MOPC** — treat the
gotchas accumulated across this memory file and [[mopc-video-editor-pipeline]] as the
baseline for the next interview (Chris, Carly, Gary & Lynn, Jeff, or Brad).

## Jeff — rendered & delivered (2026-09-07)
Verified independently: primary mic pair also 0:a:2/0:a:3 for Jeff (same as Sharon: -33dB mean/-1.2dB max vs -36dB boom pair and -91dB dead channels). Source is 4K, 23.976fps (24000/1001) native — NOT 29.97; output kept at native fps rather than converting.
Venue: **Parker's Barn** (+ "the Dome") — confirmed from his shirt graphic on close QC read; ASR had mangled this as "Farmer's burn" initially, caught and corrected before delivery (2nd near-miss: first correction pass guessed "Farmer's Barn" from a low-res frame, still wrong — only a full-res QC frame caught the real name).
Delivered 3 cuts to `Production_Workspace/Jeff/`: master 56.56s / reel 16.93s / spotlight 34.45s, all -14 LUFS (±0.07dB)/-1.5dBTP via same two-pass loudnorm dynamic-fallback bug + direct gain+limiter fix as Sharon (pattern recurs reliably whenever pre-normalization gain need is large — measure output_i after any loudnorm apply, don't trust the pass-2 json alone).
Watermark: reused Sharon's static rasterized logo (`endcard-v3/logo_raw.png`), not the animated GSAP watermark pipeline (that one is pre-rendered to Sharon's specific cut lengths, would need re-rendering per-cut to reuse — flagged, not done).
B-roll seek gotcha: several Jeff b-roll source clips are very short (2878.MXF=2.34s, 2849=3.84s, 2853=3.50s) — naive seek offsets exceeded clip length and silently produced empty output files under `set -e` bash scripts; fixed by checking source duration before picking `-ss` offsets. Worth checking clip durations first for any subject's b-roll before writing extraction seeks.
