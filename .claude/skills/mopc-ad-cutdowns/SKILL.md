---
name: mopc-ad-cutdowns
description: "Turn one MOPC master video into Google/YouTube/Meta deliverables: 16:9, 9:16, 1:1, 6 s bumper, 15 s, with logo+CTA in first 5 s and spec checks. Use for 'cut downs', 'all ratios', 'bumper'."
---

# MOPC ad cut-downs

This skill takes one approved master and produces every ratio and length the ad platforms need. Bumpers were planned for a `youtube-bumper-ads` skill that was never installed, so this skill plus `mopc-video-editor` covers them.

## Deliverables per campaign (user spec 2026-09-07)
| Cut | Size | Length | Rule |
|---|---|---|---|
| Vertical | 1080×1920 | ≤ 60 s (Reels/Shorts) | Hook in the first 3 s; safe zones top 250 px, bottom 400 px |
| Landscape | 1920×1080 | 15 / 30 s | **No pillarbox bars**: rebuild natively, don't pad (v1 pillarbox was rejected 10-05) |
| Square | 1080×1080 | 15 s | Captions inside the centre 80 % |
| Bumper | 16:9 + 9:16 | exactly ≤ 6.0 s | One line, logo + CTA visible |
| Google Video Ads (PMax/YouTube) | all three ratios | — | **CTA + logo in the first 5 s**, before the skip button |

For MOPC testimonials, the house style wins over generic specs (`mopc-house-style`): sharp centre band + blur fill, verbal hook + light text card.

## Reframing
- **16:9 → 9:16:** use dynamic crop, following the speaker (`crop=ih*9/16:ih:x(t)` with keyframed x), not a static centre crop. Use blur fill only when the subject would be lost.
- **9:16 → 16:9:** rebuild from the 16:9 source where it exists. If only vertical exists, use AI reframe/outpaint (Higgsfield `reframe` costs about 111 credits per clip) or keep it as a Short. Never use bars.
- **1:1:** crop from the 16:9 source, centred on the subject.

## Bumper recipe (6 s)
1. Pick one complete sentence of 2.5–4 s that stands alone (for example Jeff's "reliable", Brad's "they delivered"). Cut on pauses only.
2. Use 0–4.5 s for the line plus captions. Put the logo bug on from frame 1 and the CTA pill from 1.0 s.
3. Use 4.5–6.0 s for the end card (Onest Bold, green CTA, logo).
4. Add an audio fade of 0.1 s in and 0.3 s out. Finish at −15 LUFS / ≤ −1 dBTP.
5. Check honesty: the tagline lines from Jeff and Chris were interviewer-fed (10-08), so don't present them as spontaneous in paid ads without client OK.

## Checks (all must pass)
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -show_entries format=duration -of csv=p=0 OUT.mp4
ffmpeg -hide_banner -i OUT.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -12
```
- The size matches the table exactly, and the bumper duration is ≤ 6.0 s (YouTube rejects 6.01 s).
- Extract the 1 s and 4.9 s frames and confirm the logo and CTA are visible: `ffmpeg -ss 4.9 -i OUT.mp4 -frames:v 1 f.png`.
- Run `mopc_house_check.py` (from `mopc-house-style`) and `mopc_qc.py` (from `mopc-video-editor`).
- Copy must pass `mopc_claims_lint.py`: no unapproved price, speed or install-fee claims, and no competitor names (Starlink allowed with a dated source; never its logo).

## Delivery
- Save to the user's own Drive folder, `MOPC <Campaign> - <Mon YYYY>/`, never to femudesign's folder.
- Name files `<campaign>_<subject>_<ratio>_<len>s_v<N>.mp4`.
- Report in a table: file | size | duration | LUFS | checks PASS/FAIL.
