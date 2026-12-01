---
name: mopc-house-style
description: "Measured MOPC Network video house style (Jeff v22 / Brad v4 testimonial reels) + mopc_house_check.py PASS/FAIL gate. Use for 'MOPC house style', 'check this MOPC video', 'is this on-brand'."
---

# MOPC house style (video)

One spec for every MOPC Network video. Numbers come from shipped, user-approved reels, not
from planning docs. **Rule of precedence:** shipped house style (Jeff v22, Brad v4, femudesign
Sep28) > user directives > written briefs (`MOPC_Reel_Cut_Plan`). Source notes live in
`mopc-project-history/references/` (cited by file stem below) and `mopc-testimonial-reel/SKILL.md`.

## Gate (run before anything ships)
```bash
python3 scripts/mopc_house_check.py OUT.mp4 --format testimonial   # or cutplan | motion | bumper
```
Exit 0 = all PASS. It checks container/loudness/end card itself, then runs
`mopc-video-editor/scripts/mopc_qc.py` (grade, natural, bars, freeze) when found
(`$MOPC_QC` or `~/.claude/skills/**/mopc-video-editor/scripts/mopc_qc.py`); `--no-qc` skips it.
Then eyeball the manual list it prints. The colour gate is `mopc-color-grade`, not this skill.

## Picture
- **Believability (user, 2026-11-30):** every shot must read as rural Pictou County in winter (landscape, houses, season, clothing, signage) and match its caption. Reels use native 9:16 footage, not 16:9 reframed. Stock actors illustrate scenes only, never captioned or quoted as subscribers.

| Element | House value | Source |
|---|---|---|
| Frame | 1080x1920 9:16, yuv420p, H.264 | reel-production-spec; Jeff v19 deliverable |
| Frame rate | 23.976 fps on raw FS7 builds (Jeff, Sharon); 30 fps also accepted | jeff-v19-housematch, sharon-provenance; spec says 30 |
| Crop | 9:16 crop from the 4K raw, never letterbox/pad. v21/v22: full-height 1215x2160 crops alternating two x positions (Jeff DOG x=1330 / CEN x=1660). v19 alternated WIDE `864:1536` / TIGHT `660:1173` | jeff-v19-housematch; video-editor "Rejected before" |
| Framing rule | Alternate framing every segment; identical framing reads as jump cuts | jeff-v19-housematch |
| Grade | Learned cube `mopc_femu_learned_v1.cube` on all FS7 S-Log3; guessed `eq` grades are rejected | mopc-color-grade; video-editor "Rejected before" |
| Logo bug | **None** in v21/v22 (end card only). v19 had a 300 px top-right bug: superseded | jeff-v19-housematch (v21 feedback) |
| Hook text | **None** on testimonials (v21 rule, kept in Brad v4). Cut-plan/ad reels keep a 2 s text hook before any brand mark | jeff-v19 (v21); testimonial-reel §v4; reel-production-spec |
| Safe area | No text in top 250 px or bottom 400 px | reel-production-spec |
| Third-party marks | No visible competitor/sports/brand logos (Coca-Cola fridge 2921, boom mic 2898, camera op 2878 rejected; Under Armour on Brad flagged) | reel-production-spec; brad-v1-reel; jeff-v19 |

## Captions (always burned in)
- **Font: Onest Bold** (user directive 2026-09-28; femudesign `Branding/Font/Onest-Bold.ttf`).
  v19 Jeff/Sharon used Nunito Bold: superseded. Montserrat (2024 guide / reel spec) is not used on video.
- Size 42, white, sentence case, purple pill RGB (120,80,157) (~brand purple `#794E9E`), radius 18,
  pad = text width + 56 px, line height + 26 px, **pill bottom edge y = 1499** (inside the 400 px
  bottom safe band). PNG overlays, not libass. Pills continue over b-roll inserts.
  Source: mopc-testimonial-reel §v4 (Amy 2026-10-26), jeff-v19-housematch.
- Max 2 lines, hand-chunked by clause, timed to word timings (tolerance 2 frames: `mopc_qc.py --captions`).
- Correct names in captions ("Barn", "Domes", "Hartlin", "Pictou", "the MOPC Network").

## Edit / pacing
| Rule | Value | Source |
|---|---|---|
| Length, testimonial | target 45-60 s incl. end card; shipped Jeff v22 62.5 s, Brad v4 58.35 s | testimonial-reel §8; jeff-v19; brad-v1 |
| Length, cut-plan reels (R1.1-R3.3) | 15 s / 30 s, never over 30 s | reel-production-spec |
| Cuts | Hard cuts only, no crossfades on picture. Cut **only on a verified pause**; keep the speaker's own sentence pause (~0.40-0.47 s; Brad median 0.48 s) at joins | footage-and-style; broll-gate; brad-v1 (v4) |
| Splices | Every mid-sentence splice is covered by a b-roll insert | testimonial-reel §4; brad-v1 |
| Audio edits | 5-frame audio crossfade at every boundary | broll-pacing-quality-gate |
| B-roll inserts | Jeff 1.25-1.5 s (v19) / 1.4-1.8 s (testimonial-reel); Brad 2.2-2.4 s ("a little longer than Jeff's") | jeff-v19; brad-v1; testimonial-reel |
| Cut rate (info) | shipped 0.23-0.46 cuts/s (Sep28 15/65.2 s ... Brad v1 33/72.5 s); different detectors, so INFO only | sharon-provenance; jeff-v19; brad-v1 |
| Install arc gate | Every narrative cut has all 4 b-roll tracks: (1) truck/tech arrival, (2) router/ONT hero, (3) install detail (belts, ladder, mounts), (4) resident using device / tech at door | broll-pacing-quality-gate |

## End card
femudesign's Sep28 card, lifted as-is: **light/neutral background** (not navy), centred MOPC colour
logo, green `#99C15C` pill, white Onest text **"Check your address."** (business pieces: "Get a Quote").
Start at Sep28 61.62 s (logo solid) with a 0.3 s alpha dissolve over the last frames; never the
white-flash fade-up. ~3.6-4.0 s (Jeff v19 3.97 s; spec 2-4 s). No phone line on it (Brad v4).
Sources: footage-and-style, jeff-v19 (v22), testimonial-reel §v4.

## Audio
| Item | Value | Source |
|---|---|---|
| Integrated | **-15.0 LUFS** (accept -16..-14). Shipped: Jeff -15.0/-15.1, Brad -15.0, Sharon v19 -14.9, Sep28 -14.9 | jeff-v19; brad-v1; sharon-provenance |
| True peak | -1 to -3 dBTP (Jeff -1.2, Brad -2.9); FAIL above -1 | same |
| Dialogue track | The subject's lav, chosen per interview by interviewer level (Jeff/Brad a:0; Sharon a:2/a:3) | jeff-v19 (v20); brad-v1; broll-gate |
| Music | Warm acoustic bed, pre-gain -22 LUFS, duck x0.36 under dialogue, swell after, ends ~0.5 s before picture. Never ship a silent source | jeff-v19; video-editor "Rejected before" |
| Limiter | `alimiter=limit=X:level=false` (default `level=true` defeats the TP ceiling) | jeff-v19 gotchas |

## Brand + compliance
- Colours: Navy `#284078` (ink), Green `#99C15C` (**CTA only**), Purple `#794E9E` (accent). brand-facts.
- Say **subscribers**, never "customers". Slogan "Built by us. For us." (period version). brand-facts.
- **Never name a competitor** in copy or a kept soundbite. brand-facts (radio rules). Exception (user,
  2026-11-30, per repo mopc-brand-facts): Starlink may be named with dated, sourced claims only; no Starlink marks.
- No speed figures, prices, plan tiers or coverage promises from interviewees; any price needs
  client sign-off ($65 FibreFirst 1.0 Gbps residential vs $79.95 Business Pro 150, unverified since). spec; brand-facts.
- No interviewer-fed taglines as testimony (Jeff/Chris "reliable, affordable..."). video-editor "Rejected before".
- Paid-use consent per interviewee is unconfirmed: check before ad spend. reel-production-spec; youtube-16x9-oct.
- YouTube: a 9:16 reel goes up as a Short; never pad to 16:9. youtube-16x9-oct.

## Conflicts resolved (shipped wins)
| Written brief says | Shipped / directive | Use |
|---|---|---|
| Captions Montserrat, dark scrim/outline | Purple pill, Onest Bold (v19 used Nunito) | Onest pill |
| End card navy bg | Light/neutral bg, green pill | Light |
| 30 fps | 23.976 fps on Jeff/Sharon | Either |
| -14 LUFS / -1.5 dBTP (broll gate), `mopc_qc` default -14.5 +/-1.5 | -15.0 LUFS shipped | -15 (inside qc tolerance) |
| Text hook in first 2 s | v21: no hook on testimonials | No hook (testimonials only) |
| Persistent top-right watermark (V1-V3, v19) | v21/v22: end card only | No bug |
| Headlines Josefin Sans caps | Onest is the only font femudesign ships | Onest for on-video text |

## Open / unverified
- The pill style was set on v19 and restated for v4 (2026-10-26); no v22 frame was re-measured here.
- End-card background: `#F0F1F4` measured from the last frame of `/home/user/Claude/MOPC_Videos/*.mp4`
  (2026-11-30); those renders' provenance is unverified, so treat the hex as approximate. Check = light >= 50 % + green pill.
- Safe areas and caption placement are not machine-checked; eyeball a contact sheet.
- Calibration 2026-11-30 on `/home/user/Claude/MOPC_Videos/*.mp4` (30 fps ad cuts, not testimonials; `--format cutplan`):
  both `v2_Not_Everything_Is_Reliable` files PASS (-15.1/-15.2 LUFS); A (33.7 s, -27.4 LUFS) and B (30.7 s, -25.4) FAIL
  length + loudness; C (15.6 s) FAILs loudness (-25.4). All pass end card + mopc_qc picture checks.
  Negative test: C's first 10 s FAILs the end-card check (foliage gives 4.8 % green but only 2 % light).
