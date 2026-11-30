---
name: mopc-motion-reel
description: "Footage-free MOPC Network kinetic-type reel from one JSON spec (9:16/16:9/1:1): outage notice, holiday hours, promo, Stream MSC card, referral. Use for 'MOPC motion reel', 'no footage'."
---

# MOPC motion reel

Text-only animated reel in MOPC house style (`mopc-house-style`): navy/purple cards, white type,
green used **only** for the CTA, Sep28-style light end card with the colour logo and
"Check your address." Ported from `chatters-motion-reel/scripts/motion.py`, but self-contained
(PIL + ffmpeg; no external engine).

## Step 0: facts before type (mandatory)
- Every date, hour, price, channel or feature comes from MOPC or a primary source. Put the
  source and date in the spec's `_sources`. Unsourced = `[TBC]` placeholder, never a guess.
- **Pricing promos need client sign-off** before render-for-post: residential FibreFirst 1.0 Gbps
  $65/mo vs Business Pro 150 $79.95/mo were mixed up before; there is no "FibreFirst Pro"
  (mopc-brand-facts). No speed/coverage promises: availability varies by address.
- **Outage notices:** only confirmed scope, area and ETA from MOPC ops; no cause speculation.
- **Stream MSC cards:** use the user-supplied wording (memory note mopc-tv-stream-msc): live channels,
  streaming apps and on-demand through Stream MSC, featuring the TiVo experience; TiVo universal
  search + voice remote. No channel counts or prices unless MOPC supplies them.
- **Referral:** reward terms only from MOPC's current offer (not in memory: unverified).
- Phone 1-833-727-2256 (user-supplied 2026-11-30, memory note mopc-phone-number).
- Say "subscribers", never "customers"; never name a competitor (Starlink only with dated sourced claims, user 2026-11-30).

## Build
```bash
python3 scripts/mopc_motion.py spec.json --out /path/outside/repo [--formats 9x16,16x9,1x1] [--logo PATH] [--font PATH]
python3 ../mopc-house-style/scripts/mopc_house_check.py OUT_9x16.mp4 --format motion
```
Outputs per format: `<output>_<fmt>.mp4` (H.264 yuv420p CRF 18, AAC 192k, 30 fps, +faststart) and
`<output>_<fmt>_sheet.png` (last frame of each card). **Look at the sheet** before shipping.
Never render into the repo: pass `--out` to a scratch/work dir.

## Spec
```json
{"output": "name", "formats": ["9x16","16x9","1x1"], "sec_per_word": 0.5, "min_hold": 2.0,
 "music": "bed.wav" | "pad": true,
 "scenes": [{"bg": "navy|purple|light", "hold": null, "items": [
   {"kind": "pop|rise|pill", "text": "...", "y": 0.4, "size": 96, "at": 0.0,
    "color": "white", "pill": "purple", "fg": "white", "fine": false}]}],
 "end_card": {"cta": "Check your address.", "sub": null}, "end_hold": 3.0}
```
- `y` is 0..1 **inside the safe band**: 9:16 excludes top 250 / bottom 400 px (reel-production-spec).
  16:9 (90/120 px) and 1:1 (90/140 px) margins are our own conservative choice, not a MOPC source.
- Hold per card = max(min_hold, last `at` + 0.45 + words x sec_per_word); 0.5 s/word and the
  <= 10 words/card rule are carried over from the Chatters research (not re-measured for MOPC).
  Older audience: keep `sec_per_word` 0.5 and sizes >= 48 px.
- Text shrinks to fit a column 84 % of the short side (~900 px on 9:16). Sizes scale x0.8 off 9:16.
- Kinds: `pop` scale-in headline, `rise` slide-up line, `pill` slide-in label (purple pill by default;
  green pills are for the CTA only). `fine: true` items do not count toward the word budget.
- End card: light `#F0F1F4` bg, colour logo, green `#99C15C` pill with white text, 3 s default
  (house spec 2-4 s). Business audience: `"cta": "Get a Quote"`.
- Cuts between cards are hard cuts (house style).

## Font, logo, audio
- **Font:** Onest Bold (user directive 2026-09-28) searched in fc-list, `assets/fonts/Onest-Bold.ttf`,
  `~/video-editor/assets/fonts/`, `~/.fonts`. Not installed in this container (not on pip/apt), so it
  falls back to **Montserrat Bold** (2024 MOPC style-guide body font, OFL, found under
  `~/.claude/skills/**/Montserrat-wght.ttf`), then DejaVu Sans Bold. The run prints `[FALLBACK ...]`.
  To fix: copy femudesign's `MOPC Network/Branding/Font/Onest-Bold.ttf` into `assets/fonts/` (OFL font;
  get it from the client drive, not downloaded here).
- **Logo:** `--logo` or spec `logo`; default is `mopc_logo_keyed_from_sep28.png` from
  `mopc-post-designer/assets` (keyed off femudesign's Sep28 end card). Without it: navy text wordmark.
- **Audio:** `music` = licensed bed (looped, faded), else `pad: true` = synthetic chord pad
  **placeholder only** (not brand music; use `mopc-music-bed` for real beds), else a silent track,
  which `mopc_house_check.py` fails on purpose (silent sources were rejected before). Music and pad are
  two-pass loudnormed to -15 LUFS / -1.5 dBTP, then `alimiter=level=false`.

## Verified 2026-11-30
`examples/holiday_hours.json` rendered all 3 formats in 24 s: 1080x1920 / 1920x1080 / 1080x1080,
h264 yuv420p 30 fps, AAC, 17.35 s. House check `--format motion`: all PASS (-15.0 LUFS; end card
detected; mopc_qc grade/natural/bars/freeze PASS), TP -5.7 dBTP = WARN (steady pad, below the -3 band).

## Open
- Onest not available here: renders used the Montserrat fallback.
- The example's holiday dates/hours are placeholders `[TBC]`; MOPC must supply them.
- No VO path yet (Chatters `vo_style/` not ported); no MOPC-measured pacing benchmark for motion reels.
