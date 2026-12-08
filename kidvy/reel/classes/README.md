# Kidvy live online classes reel (kidvy.com)

9:16 1080x1920, 30 fps, 17.5 s, FR + EN. Same format as the Pickup reel v2 (`../build_v2.py`): 120 BPM, a cut on every beat, lift at 8 s, end card at 14 s.

```
node kidvy/reel/classes/assets_classes.js
python3 -I kidvy/reel/classes/qc_copy.py
python3 -I kidvy/reel/classes/build_classes.py segs
```

- Sources: 9 Adobe Stock 4K originals in `stock_src/AdobeStock_<id>.mov` (git-ignored; licence them again at size 2160 to rebuild). Crops are native 9:16 windows (1215x2160 -> 1080x1920), downscaled only.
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
Masters are about 10 Mbps (22 MB). The Drive copies were re-encoded to 3.3 Mbps (7 MB, SSIM 0.989) to fit the Drive connector's upload limit.
