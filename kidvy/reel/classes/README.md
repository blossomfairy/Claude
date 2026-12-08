# Kidvy live online classes reel (kidvy.com)

9:16 1080x1920, 1:1 1080x1080 and 16:9 1920x1080; 30 fps, 17.5 s, FR + EN. Same format as the Pickup reel v2 (`../build_v2.py`): 120 BPM, a cut on every beat, lift at 8 s, end card at 14 s.

```
node kidvy/reel/classes/assets_classes.js
python3 -I kidvy/reel/classes/qc_copy.py
python3 -I kidvy/reel/classes/build_classes.py 9x16 segs   # or 1x1 / 16x9
python3 -I kidvy/reel/classes/build_classes.py 9x16 15s segs   # 15 s cut-down
```

- Sources: 9 Adobe Stock 4K originals in `stock_src/AdobeStock_<id>.mov` (git-ignored; licence them again at size 2160 to rebuild). Each ratio is a native window of the full-height 4K frame (9:16 1215x2160, 1:1 2160x2160, 16:9 3840x2160), downscaled only; crop centres are clamped to what each window allows.
- Kidvy is online-only: every clip shows a live online lesson (a laptop, a tablet or a webcam). Stock people are not shown using a Kidvy app.
- Copy: every on-screen line comes from `site_copy_2026-12-08.txt` (kidvy.com EN `/` and FR `/fr/accueil`). `qc_copy.py` marks each line as verbatim or condensed and fails on claim words (free, instant, certified, price, GPS ...). Two FR check rows are condensed: "Identité vérifiée" and "Antécédents vérifiés".

| t (s) | clip | super (EN) |
|---|---|---|
| 0-2 | 383472399 boy on carpet, live teacher on laptop | logo + Live online classes. |
| 2-4 | 468752482 guitar, 500149513 drawing | Any subject, taught live. + Music / Art pill |
| 4-6 | 341048262 tutor on laptop, child writing | One-on-one or in small groups. |
| 6-8 | 435269869 instructor to webcam | Verified instructors + Identity-checked, Background-screened, Demo lesson |
| 8-10 | 373720038 live teacher on tablet | Real-time classes, not recorded videos. |
| 10-12 | 488741819 girl in a live lesson at home | Book and pay in one place. Around your schedule. |
| 12-14 | 403164993 siblings in class | For ages 5 to 17. |
| 14-17.5 | end card | hero line, Join the waitlist, kidvy.com, Launching in Canada, Spring 2027 |

QC (2026-12-08, both languages): 1080x1920, 30/1 CFR, H.264 High yuv420p bt709, AAC 320k 48 kHz, faststart; -14.1 LUFS, TP -2.6 dBTP; graphics bbox x 90-990, y 289-1236 (inside the Meta box x 65-1015, y 269-1248); freezedetect n=0.003 d=1.5 -> 0; copy check: 0 claim hits.
1:1 and 16:9 (same checks): supers at 80 % size inside a 5 % title-safe box (1:1 x/y 54-1026; 16:9 x 96-1824, y 54-1026); end cards laid out per ratio; -14.1 LUFS, TP -2.6; freeze 0.
15 s cut-down (`15s`, all three ratios): the 10-12 s 'Book and pay' beat (488741819) is dropped, ages moves to 10-12, end card 12-15 s. QC: 15.000 s, -14.1 LUFS, TP -1.8 dBTP, freeze 0, graphics inside the safe box.

## Music (2026-12-08): licensed Adobe Stock bed
- All 12 files now use **Adobe Stock 1124610755 "Inspiring Happy Background Music"** (free tier, licensed 2026-12-08): native 120 BPM, no stretch. Reel 0 = 80.99 s in the track (a downbeat in the build); the drum section at 88.99 s lands on the 8 s lift; last bar fades (15.5-17.5 s / 13-15 s). QC after AAC: -14.2 LUFS, TP -2.6 (17.5 s) / -2.8 (15 s) dBTP.
- Alternates, same fit + master (`fit_stock.py corporate|ukulele`): **413928220** "Inspiring Motivational Optimistic Upbeat Corporate" (150 BPM, 2 s = 5 beats, lift at track 30.43 s, jumps into its own final chord at 16.0 / 12.8 s); **481021357** "Upbeat Fun Ukulele Kids" (175 -> 180 BPM rubberband, +2.9 %; lift at 86.42 s, final strum at 16.0 / 13.33 s). Both -14 +-0.2 LUFS, TP <= -2.6.
- Originals: `music_src/` (git-ignored; never commit or redistribute the WAVs). Other licensed free tracks in there were measured and not used (tempo off the 2 s grid).
- Rebuild: delete `out/music_classes*_master.wav`, then `KIDVY_MUSIC=<happy|corporate|ukulele|synth> python3 -I build_classes.py ...`. Swap on finished files without re-rendering: `ffmpeg -i reel.mp4 -i bed.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -t <dur> -movflags +faststart out.mp4`.
Masters: 9:16 about 10 Mbps (22 MB), 1:1 11 MB, 16:9 17.6 MB. The Drive copies were re-encoded to about 3.2 Mbps (6.7-7 MB, SSIM 0.989-0.993) to fit the Drive connector's upload limit.
