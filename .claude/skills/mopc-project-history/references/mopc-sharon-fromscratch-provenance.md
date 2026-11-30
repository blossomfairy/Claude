---
name: mopc-sharon-fromscratch-provenance
description: "sharon_58s_fromscratch_v2.mp4 (user-declared best Sharon edit, 2026-09-08) is femudesign's own Sep28 Sharon reel trimmed by 6.4s, not a pipeline build; plus measured V1/V2/V3 master stats"
metadata:
  type: project
---

**femudesign already shipped a finished Sharon reel**: `MOPC Network → Marketing → Social Media →
September → 28 → MOPC_Reel_Sep28.mp4` (65.2s, 1080x1920, 23.976fps, 11 Mbps, dated 2026-09-03).
Purple-pill captions, natural grade, tech-install b-roll, light endcard with green
"Check your address." pill. WSL copy: `river-john-pickleball-park/reference-study/Sep28_Sharon.mp4`
(+ whisperx word JSON `Sep28_Sharon.json`).

**`sharon_58s_fromscratch_v2.mp4`** (Drive `Production_Workspace/Sharon/`, 2026-09-08 17:23, the
one the user called "the best") is NOT built from raw. It is Sep28 0–52.65s + 59.15–65.23s
(dropped the redundant "Players use the Wi-Fi… scheduler" line and its Sharon+friend phone
b-roll), re-encoded CRF15 → 58.8s. Verified 2026-09-08 by scene-cut timestamps matching Sep28
to within 0.04s and frame-for-frame contact sheets. Every other 09-08 render in that folder
(v2…v18, hyperedit, carlychris, natural) was a pipeline rebuild the user rejected.

**Why:** any future "review/improve Sharon vs V1/V2/V3" must start from the fact that the base is
femudesign's own work — house style is inherited, not achieved. The one editorial change added a
same-subject jump cut at 52.7s (tight → wide framing, no b-roll mask).

**Measured 2026-09-08 (scene>0.3, ebur128), masters in `EDITED/Testimonials Videos`:**
V1 55.5s/28 cuts/-10.7 LUFS/+1.3 dBTP (clips); V2 58.8s/19/-16.6/+0.1; V3 (16:9 master)
57.7s/25/-13.6/0.0; all 29.97fps, 64–78 Mbps mezzanine. Sharon v2: 58.8s/13 cuts/-15.0/-4.0,
23.976fps. Sep28: 65.2s/15/-14.9/-1.2. See [[mopc-footage-and-style]], [[mopc-fabricated-review-pattern]].

**v19 house-match build (2026-09-08, delivered):** `sharon_58s_v19_housematch.mp4` in Drive
`Production_Workspace/Sharon/` + Downloads. Single encode from Sep28 source (trim 0–52.65 +
59.15–end) with 7 graded raw b-roll inserts (2927/2936/2929/2948/2960/2931/2942, 1.3–1.55s each,
last one masks the 52.65 splice), V1-style hook card 0.3–3.2s, 300px logo bug top-right,
purple-pill captions on inserts. Result 58.7s / 26 cuts / -14.9 LUFS / -1.2 dBTP.
Build: `graphics-build/v19-work/` in WSL, scripts `build_v19.sh` + `mkpngs.py` in the 09-08
session scratchpad. Gotchas: raw-to-Sep28 grade = `eq=contrast=1.8:brightness=0.12:saturation=2.0`
(fitted numerically to femudesign's graded 2955 shot); `assets/fonts/Nunito-Bold.ttf` is a
VARIABLE font that defaults to ExtraLight in PIL — call `set_variation_by_name('Bold')`;
2942 needs `transpose=2`; Windows python rewrites scripts with CRLF, `sed -i 's/\r$//'` before wsl.
