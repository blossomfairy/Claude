"""Rose holiday shopping reel (no sale): holiday-shopping atmosphere from authentic, face-free Adobe Stock (free,
isGenTech=false, never captioned as clients/stylists) -> "...and something for you" -> Rose's real work (user upload
2026-12-20: back-view video + 2 photos; client's face cropped off the side photo) -> CTA "Book Rose". None of this stock was used in
earlier Chatters reels. Cuts on the Jingle Bells half-note pulse (92 BPM); CTA on the C resolution (beat 30).
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps

D = os.path.dirname(os.path.abspath(__file__))
CV = os.path.normpath(f"{D}/..")
SRC = f"{D}/src"
RAW = os.environ.get("STOCK_DIR", "/tmp/claude-0/s/092276988535/scratchpad/rose/raw")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.04:saturation=1.02:gamma=1.01"
VIDS = {  # file, crop (9:16, face-free)
    "snow": (f"{RAW}/AdobeStock_1847515300.mov", "crop=608:1080:656:0,"),     # snowy street at night, lights
    "legs": (f"{RAW}/AdobeStock_303612288.mov", "crop=608:1080:600:0,"),      # legs + shopping bags
    "walk": (f"{RAW}/AdobeStock_310566120.mov", "crop=608:1080:656:0,"),      # back view only (6.5 s on; she turns ~2-4 s)
    "give": (f"{RAW}/AdobeStock_356929370.mov", "crop=608:1080:720:0,"),      # midsection, gift boxes held out
    "gifts": (f"{RAW}/AdobeStock_176091431.mov", "crop=608:1080:656:0,"),     # gifts under a tree
    "tree": (f"{RAW}/AdobeStock_473202867.mov", "crop=608:1080:656:0,"),      # lit street tree at night
    "rose": (f"{SRC}/rose_video.mp4", ""),                                    # Rose: back view, autorotated 720x1280
}
SEG = [  # (beat_start, beat_end, source, t0)
    (0, 4, "snow", 3.0),
    (4, 6, "legs", 4.0),
    (6, 8, "walk", 6.5),
    (8, 10, "give", 3.0),
    (10, 13, "gifts", 1.0),
    (13, 15, "rose", 0.0),
    (15, 17, "back_close", 0),
    (17, 19, "rose", 2.4),
    (19, 21, "side", 0),
    (21, 24, "rose", 4.0),
    (24, 26, "tree", 1.0),
    (26, 30, "back", 0),
    (30, 38, "rose", 0.3),
]
CTA_AT, TOTAL = 30 * B, 38 * B
def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f):
    ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def sans(w):
    return lambda s: ht.sans(s, w)


def title(line, sub=None, sub_script=True, y=.20, size=116):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .05)), 140)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        f = ht.fit(sub, ht.script, 88, int(W * .84)) if sub_script else ht.fit(sub, sans("SemiBold"), 46, int(W * .84))
        txt(img, y + (.063 if sub_script else .052), sub, f)
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .42, H * .80, 150)
    rows = [("Holiday hair by Rose", .50, ht.fit("Holiday hair by Rose", ht.serif, 112, int(W * .84))),
            ("photos, parties, family dinners", .555, ht.fit("photos, parties, family dinners", ht.script, 86, int(W * .8))),
            ("Book Rose  ·  chatters.ca  ·  306-931-3010", .62,
             ht.fit("Book Rose  ·  chatters.ca  ·  306-931-3010", sans("Bold"), 48, int(W * .84))),
            ("Lawson Heights Mall, Saskatoon", .657, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.32)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .715) - lg.height // 2))
    return img


O = [(0.0, 4 * B - .05, title("Holiday shopping list?", "save one stop for you", y=.22), False),
     (4 * B + .1, 10 * B - .05, title("Gifts for everyone", y=.20), True),
     (10 * B + .1, 13 * B - .05, title("...and something for you", y=.20, size=100), True),
     (13 * B + .1, 24 * B - .05, title("Hair by Rose", "Chatters Lawson Heights", sub_script=False, y=.18), True),
     (24 * B + .1, 30 * B - .05, title("Ready for every photo", "this season", y=.20), True),
     (CTA_AT + .2, TOTAL + 1, cta(), True)]


def alpha(t, a, b, fin, f=.25):
    if t < a or t > b:
        return 0.0
    return max(0.0, min(1.0, (t - a) / f if fin else 1.0, (b - t) / f))


def over(fr, ov, a):
    if a <= 0:
        return
    if a < 1:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(ov)


def photo(name):
    im = ImageOps.exif_transpose(Image.open(f"{SRC}/rose_{'back' if name == 'back_close' else name}.jpg")).convert("RGB")
    w, h = im.size
    if name == "back_close":  # the curls, lower part of the back photo
        ch = round(h * .62); cw = round(ch * 9 / 16); x0 = (w - cw) // 2; y0 = h - ch
        return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    if name == "side":  # keep the right side: client's lips/chin/cheek (x < .25) fully cropped off
        ch = round(h * .9); cw = round(ch * 9 / 16); x0, y0 = w - cw, h - ch
        return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    cw = round(h * 9 / 16); x0 = (w - cw) // 2
    return im.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS)


def frames(src, t0, n):
    if src not in VIDS:
        f = photo(src)
        for _ in range(n):
            yield f
        return
    inp, vf = VIDS[src]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", inp, "-frames:v", str(n),
                          "-vf", f"fps={FPS},{vf}scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = Image.frombytes("RGB", (W, H), b)
        yield last
    p.stdout.close()
    p.wait()


def push(img, z):
    w, h = W / z, H / z
    return img.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))


out = f"{D}/CHATTERS_rose_holiday_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .03 if src in VIDS else .035
    for i, img in enumerate(frames(src, t0, f1 - f0)):
        p = i / max(1, f1 - f0 - 1)
        fr = push(img, 1.0 + zmax * p * p * (3 - 2 * p)).convert("RGBA")
        tt = (f0 + i) / FPS
        for oa, ob, im, fin in O:
            over(fr, im, alpha(tt, oa, ob, fin))
        ff.stdin.write(fr.convert("RGB").tobytes())
        total += 1
ff.stdin.close()
ff.wait()
print(f"rose_holiday: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
