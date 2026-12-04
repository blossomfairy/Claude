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

## Christmas Reels (2026-12-01): Christmas music, all-new stock
User: "more reels but use christmas music". None of these IDs or tracks were used before.
Build: `--set movie` / `--set local` (stock dir holds the clips + both music files).

### "Christmas movie night" (Stream MSC, 12.3 s). Music: Adobe Stock 519147383 "Joy To The World And Jingle Bells" (from 0.6 s)
| # | Adobe ID | In-out (s) | Caption | Why it fits |
|---|---|---|---|---|
| 1 | 530388727 | 6.0-10.4 | Christmas movie night / in Pictou County? | Red mug of cocoa with candy cane, tree bokeh |
| 2 | 471901149 | 2.0-7.2 | Stream MSC TV: / live channels, streaming apps / and on-demand. | Woman in Santa hat with cocoa, tree lights; 16:9 cropped at x=iw*0.52 to her profile; no screen in shot |
| 3 | end card | 3.5 s | Stream MSC TV + Check your address | |

### "Shop local" (internet, 13.7 s). Music: Adobe Stock 2244553682 "It's Christmas With You - Instrumental"
| # | Adobe ID | In-out (s) | Caption | Why it fits |
|---|---|---|---|---|
| 1 | 539522346 | 4.0-7.8 | Shopping local / this Christmas? | Woman in Santa hat and sweater wrapping a red gift |
| 2 | 865716964 | 2.0-5.6 | Your internet / can be local too. | Frosted trees along a river from above; rural Maritime look |
| 3 | 1181382428 | 4.0-8.0 | Owned by the / Municipality of Pictou County. / Local team. Local phone line. | Family hugging at home, Christmas decorations |
| 4 | end card | 3.5 s | Built by us. For us. + Check your address | |

Checks: claims lint 0 FAIL / 0 WARN (only "safe now" claims from the Starlink facts register: municipally owned, local team, local phone line). House check exit 0 both. Loudness -14.0 / -15.2 LUFS, TP -1.0 / -1.4 dBTP (alimiter added after loudnorm). mopc_qc "bars" flag on movie night comes from the shallow-focus cocoa shot (native 2160x4096, no padding): heuristic false positive; footage including shot 2 reads 12.6x PASS.
Rejected at preview: market/street clips (Paris, London, Italy, Harbin: not Pictou), 1785972914 (glam feathers), 609524648 (summer clothes, orange wall), 815284042 (city apartment), 1086632943 (TV screen visible).

## Caption placement pass (2026-12-01, user: "remove the text from human faces or areas it shouldn't cover")
Faces mapped per shot in render space with OpenCV Haar (frontal + profile, 4 fps, box expanded for hair/hat/chin); captions placed in the clear band and checked on frames.
| Reel | Shot | Change |
|---|---|---|
| Winter night in | 1231746635 family | Caption removed (no clear band between adults' faces and the sleeping child); its TiVo line moved onto the remote shot (835039122, now 0.2-4.6 s, two timed captions, still ends before the TV lights up) |
| Bumper | 1755752697 | Caption moved below the faces (y 1075) |
| Christmas movie night | 471901149 | Caption moved to the empty upper-left over the shelves (x 215, y 400, 44 px), clear of her profile even when she leans forward |
| Shop local | 539522346 | Caption on the sweater below her chin (y 908), clear of hands and gift |
| Shop local | 1181382428 | Caption above the family's heads (y 380) |

## "Stay sovereign" (Switch Kit dish Reel re-cut, 17.5 s), 2026-12-01
User: hook "Thinking about a foreign satellite dish?", add "Stay sovereign.", new audio, add images or video of a Starlink dish, keep the same shots otherwise. Build: `--set sovereign`.
| # | Source | In-out (s) | Caption | Notes |
|---|---|---|---|---|
| 1 | Adobe Stock 1093727994 (photo) | 3.4 s push-in | Thinking about a foreign / satellite dish? | Starlink-style flat dish on a foggy rooftop; no logo or wordmark visible |
| 2 | 705964874 | 0.0-2.8 | Stay sovereign. | PC v4 shot; caption over the snowy branches, clear of her face |
| 3 | 239313811 | 1.0-4.0 | Fibre is reaching roads / across Pictou County. | PC v4 shot |
| 4 | 488952206 | 1.0-4.2 | Check your address first. / Call 1-833-727-2256 | PC v4 shot (T13); caption on her sweater |
| 5 | 332597106 | 3.0-6.6 | We do the switch. / You connect with your loved ones. | PC v4 shot with its shadow lift; 2-line pill between chin and tablet |
| 6 | end card | 3.5 s | Built by us. For us. + Check your address | |
Music: Adobe Stock 692538272 "Santa's Magic Sleigh" (from 15 s). Loudness -14.2 LUFS, -1.1 dBTP; house check exit 0; claims lint 0 FAIL / 0 WARN.
Note: Only free Starlink-dish stock found: 1093727994 (rooftop) and 564983277 (urban wall). No snowy rural Starlink footage exists in free stock; a real winter photo of a dish on a Pictou County roof would read better. Starlink is not named, so no dated claim is needed; "foreign" is true (SpaceX is a U.S. company).

### "Stay sovereign" v2 (replaces the version above), 2026-12-01
User: keep the original cloud draft's shots and music ("You changed the music and the other shots"); put the dish in the window behind the woman; chose the snowy yard over the roof (the red house's roof is hidden by foreground branches).
Build: `MOPC_Campaigns/Switch_Kit/build_stock_spot.py STOCK OUT --vertical --set sovereign` (16.8 s).
- 705964874s.mov = 705964874.mov with the dish cutout (Adobe Stock 1093727994, background removed in Adobe Photoshop API, mat and cables trimmed, softened and lightened for distance) standing in the snow at x 30-346, y 745-935, left of the woman.
- 0-3 s hook "Thinking about a foreign satellite dish?", 3-4.8 s "Stay sovereign." (same shot continues), then the original shots 687746285, 705693110, 2067654915 and the original end card. Music: original 511566836 "Acoustic Guitar Happy".
- -14.1 LUFS, -1.7 dBTP; house check exit 0; claims lint 0 FAIL / 0 WARN.

### "Stay sovereign" v3, 2026-12-01
User: "redo satellite image, see attached reference" (dish half-buried in snow; dish on a snowy roof with icicles), "end card is wrong", "make the satellite not look out of place".
- Dish rebuilt: snow cap along the panel's top edges, icicles on its lower edges, mast standing in a small drift made from the scene's own snow, soft neutral cast shadow to the lower right; relit to the scene's cool snow colour, 18% haze toward the background, blurred to the background's focus, light grain. Overlay: `dish_overlay_v3.png` (scratchpad), composited into 705964874s.mov.
- End card: house-style card (`build_tv_reel.end_card`: logo, "Built by us. For us.", green "Check your address", mopcnetwork.ca, 1-833-727-2256), 3.0 s, replaces the old motion-render tail.
- 17.3 s; -14.0 LUFS, -1.7 dBTP; house check exit 0.
- v3b (same day): user-supplied DISHYtech time-lapse ("How Well Does Starlink Work in Snow", 2:00-2:30) added after "Stay sovereign." as a 2 s insert: 30 s sped 15x, cropped 608x1080 around the dishes (channel logo cropped out), caption "Stay sovereign." Total 19.3 s, -14.0 LUFS, house check exit 0. **Third-party YouTube footage: get DISHYtech's written permission before posting, or replace with licensed footage.**
- v3c (same day): user: "Stay sovereign" not on the satellite; only when the road appears; hook stays longer, also over the dish clip. Now: hook on the woman shot 0-4.8 s and on the blizzard clip 4.8-6.8 s (pill at y 620, above the dishes); "Stay sovereign." on the first 1.6 s of the road, then "Fibre is reaching roads across Pictou County." for 2.4 s. 20.3 s, -14.0 LUFS, house check exit 0.
- v3d (same day): user: change the fibre line to "FirstHome Wireless is reaching homes across Pictou County."; everything else unchanged. 20.3 s, -14.1 LUFS, -1.7 dBTP, house check exit 0, claims lint 0 FAIL.
