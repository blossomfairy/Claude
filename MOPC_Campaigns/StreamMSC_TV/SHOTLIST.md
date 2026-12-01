# Stream MSC TV Reels: shot list (2026-12-01)

All stock is new: none of these IDs appear in any earlier MOPC piece (user rule 2026-12-01: "never use same material, always new"). Adobe Stock free tier, licensed to the user's account 2026-12-01. Actors illustrate scenes only; never captioned or quoted as subscribers. No TV screen or programme content is visible in any frame.

Build: `python3 build_tv_reel.py STOCK_DIR OUT_DIR --font Onest[wght].ttf --logo mopc_logo_keyed_from_sep28.png --set reel|bumper`
Font: Onest variable (Google Fonts, OFL), weight 700. Logo: synced `mopc-post-designer/assets/mopc_logo_keyed_from_sep28.png`.
Music: Adobe Stock 481020793 "A Cup Of Warm Tea" (new; starts at 1.0 s to skip silence).

## "Winter night in" (14.7 s, 9:16)
| # | Adobe ID | In–out (s) | Caption | Why it fits |
|---|---|---|---|---|
| 1 | 518203434 | 9.5–13.7 | Long winter nights / in Pictou County. / What's on Stream MSC TV? | Red wooden houses in deep snow at sunset; reads as rural Maritime winter |
| 2 | 835039122 | 0.5–4.5 | Live channels, / streaming apps / and on-demand. | Thumb on a remote; cut before the TV lights up with programme content (~5 s) |
| 3 | 1231746635 | 2.0–6.2 | Featuring the TiVo experience, / with universal search / and a voice remote. | Family on a sofa under a blanket, lamp light, man holding the remote; screen out of shot |
| 4 | end card | 3.5 s | MOPC logo, Stream MSC TV, green "Check your address", mopcnetwork.ca, 1-833-727-2256 | New light end card (fade through white) |

## Bumper (6.0 s, 9:16)
| # | Adobe ID | In–out (s) | Caption | Why it fits |
|---|---|---|---|---|
| 1 | 1755752697 | 2.0–5.2 | Pictou County: / Stream MSC TV. / Live channels and / streaming apps. | Hug in Christmas sweaters, fairy lights, winter evening; no screen in shot |
| 2 | end card | 3.2 s | as above | |

## Checks
- Claims lint: 0 FAIL, 0 WARN. Copy uses only user-verified wording (live channels, streaming apps, on-demand, TiVo experience, universal search, voice remote). No price, no unverified features, no competitors.
- House check: exit 0 both; -14.1 LUFS, TP -1.4/-1.5 dBTP.
- mopc_qc "bars" seam flag on the bumper comes from the flat end card (182.6x on the card alone; footage alone 10.0x PASS): known graphic false positive.
- Captions sit above the bottom 35% (PC v4 / Tiki rule), not at y=1499.

## Rejected at preview
- 1086632943: TV screen shows streaming content (programme frame).
- 524986691: couple looks bored. 871731289: sunny Mediterranean. 583232123: illustrated/AI-looking cabin. 840059020: woman looks unimpressed. 754799010: young urban couple, no winter cue.
- 468986392, 830861455, 705964874, 705693110: already used in earlier MOPC pieces.
