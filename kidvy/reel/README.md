# Kidvy Pickup reel (9:16, 17.5 s, FR + EN)

| Version | File (out/, git-ignored) | Picture |
|---|---|---|
| v2 people (lead) | `kidvy_pickup_reel_9x16_{fr,en}_v2_people.mp4` | Licensed Adobe Stock people (client Drive > Media > Adobe_Stock) + app cards |
| v1 graphics | `kidvy_pickup_reel_9x16_{fr,en}_v1.mp4` | Motion graphics only |

## Build
1. `node kidvy/reel/assets.js && node kidvy/reel/assets_v2.js` (app panels, supers, pill, end card).
2. v2: put `AdobeStock_<id>.mov` in `kidvy/reel/stock_src/` (ids in `build_v2.py` EDL), then `python3 -I kidvy/reel/build_v2.py segs`.
3. v1: `python3 -I kidvy/reel/build.py`.

## v2 cut (120 BPM, cuts on beats, lift on the hug at 8.0 s)
| s | Clip @ in | Super FR / EN |
|---|---|---|
| 0-2 | 678770640 @0.4 girl runs to dad | logo + Fin de journée à l’école. / End of the school day. |
| 2-4 | 624086363 @6.0 waiting line · 424171310 @2.5 walkie | Noms criés. Longue attente. / Shouted names. Long waits. |
| 4-6 | 283680613 @2.0 parent's phone + card « Je suis là » → « L’école est avisée… » | Le parent signale son arrivée. / The parent checks in. |
| 6-8 | 1831479379 @2.0 teacher + chip « En route » | La classe est avisée. / The class is notified. |
| 8-10 | 678770640 @2.4 hug | Retrouvailles, sans la cohue. / Reunited, minus the crowd. |
| 10-12 | 678770640 @7.0 both faces + pill « Remis au parent » | — |
| 12-14 | 753350890 @7.0 her smile, hand in hand | L’esprit tranquille. Pour l’école et les parents. |
| 14-17.5 | end card | Le ramassage, plus simple et plus calme. · Demandez une démo · kidvy.com/pickup |

Research basis (2026-12-05): person on screen in the first 3 s (Emplifi, 10,110 Reels: +3.6 % 3-s / +10.1 % 10-s retention); people in everyday situations and brand + message in the first 5 s (Meta × Toluna, secondhand); 2+ shots in the first 5 s (Google ABCD); eye contact only in the hook, actors look at the phone/tablet/child in app beats (eye-tracking studies); short joy bursts (JMR 2012).

## QC (both languages)
| Check | Result |
|---|---|
| Spec | 1080x1920, 30 fps CFR, H.264 yuv420p bt709, AAC 320k 48 kHz, faststart, 17.5 s |
| Loudness | -14.0 LUFS, LRA 3.0, -1.7 dBTP; 128k re-encode of the export -2.6 dBTP |
| Text/app info | all inside Meta Reels box x 65-1015 / y 269-1248 (measured bbox 70-991 / 290-1240) |
| freezedetect n=0.003 d=1.5 | 0 |
| Claims grep (instant, free/gratuit, real-time, GPS, push, SMS, price, download, competitors) | 0 hits in on-screen copy |
| Crops | native 9:16 windows of the 4K frame, downscaled, no padding, no blur |

## Open items
1. Music = original synthesized bed (no licence needed); not mood-judged or client-approved.
2. No voice-over (Kokoro model not in this environment; the paid talent's VO is still pending).
3. kidvy.com/pickup returned 404 on 2026-10-21: confirm it is live before release.
4. Stock casting: the waiting line, walkie and teacher are different people from the hero dad/girl. 1831479379 carries a Topaz upscale tag: check Adobe's "Generated with AI" label before paid use. Owner to confirm the stock children (brief §9).
5. 4:5 and 16:9 versions not built.
