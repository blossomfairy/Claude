"""$50 Blowout & Treatment ("Good Hair Days for $50") reel. Offer as shown on chatters.ca 2026-12-21: "Limited time
offer, $50 blowout & treatment, select stylists only"; no end date published, none invented. Stock: free,
isGenTech=false, no faces, never used before. Background: real Lawson Heights "happy" wall plate. F_funk bed, CTA on beat 24.
"""
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter
from rembg import new_session, remove

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
RAW = os.environ.get("STOCK_DIR", f"{S}/raw")
PACKS = os.environ.get("PACKS_DIR", f"{S}/packs")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
INK = (34, 30, 28)
GRADE = "eq=contrast=1.04:saturation=1.02:gamma=1.01"
VIDS = {
    "copper": (f"{RAW}/AdobeStock_313935132.mov", "crop=608:1080:500:0,"),  # brushing glossy copper hair, soft white bg
    "reveal": (f"{RAW}/AdobeStock_2081940790.mov", ""),                     # glossy straight hair, back view
    "gloss": (f"{RAW}/AdobeStock_1677054804.mov", ""),                      # hand through shiny hair, back view
    "bubbles": (f"{RAW}/AdobeStock_1358036619.mov", ""),                    # two flutes, gold bokeh, black bg
}
# Background swap (user 2026-12-21: use the real Chatters Lawson Heights background): subject cut out
# (rembg u2net + u2net_human_seg, mask eased over time) and set on a soft-focus plate of the salon's own
# "happy" wall, rebuilt from the Lorne upload (lorne_perm_trend/src) by make_plate.py.
PLATE = Image.open(f"{S}/plate_blur.png").convert("RGB")
SWAP = {"reveal", "gloss"}
SESS = {}


def swapbg(img, prev):
    small = img.resize((540, 960), Image.BILINEAR)
    m = None
    for k in ("u2net", "u2net_human_seg"):
        SESS.setdefault(k, new_session(k))
        mk = remove(small, session=SESS[k], only_mask=True)
        m = mk if m is None else ImageChops.lighter(m, mk)
    if prev is not None:
        m = Image.blend(prev, m, .5)
    big = m.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.5))
    return Image.composite(img, PLATE, big), m


SEG = [  # (beat_start, beat_end, source, t0)
    (0, 3, "gloss", 0.5),
    (3, 5, "copper", 0.3), (5, 7, "copper", 4.3),
    (7, 10, "reveal", 0.8), (10, 14, "reveal", 5.0),
    (14, 17, "gloss", 3.0), (17, 20, "reveal", 2.6), (20, 24, "gloss", 5.6),
    (24, 32, "bubbles", 4.0),
]
CTA_AT, TOTAL = 24 * B, 32 * B


def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f, ink=False):
    if ink:
        ht.shadow_text(img, (W // 2, int(H * y)), s, f, INK, blur=4, alpha=0)
    else:
        ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def title(line, sub=None, y=.20, size=116, ssize=88):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .05)), 140)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        txt(img, y + .063, sub, ht.fit(sub, ht.script, ssize, int(W * .84)))
    return img


def big(num, sub, y=.40):
    img = ht.canvas()
    scrim(img, H * (y - .12), H * (y + .10), 150)
    txt(img, y, num, ht.serif(330))
    txt(img, y + .065, sub, ht.fit(sub, ht.script, 96, int(W * .84)))
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .36, H * .84, 170)
    rows = [("$50", .45, ht.serif(220)),
            ("blowout & treatment", .505, ht.fit("blowout & treatment", ht.script, 96, int(W * .8))),
            ("Book at Chatters Lawson Heights", .575, ht.fit("Book at Chatters Lawson Heights", ht.sans, 52, int(W * .86))),
            ("306-931-3010  ·  Lawson Heights Mall, Saskatoon", .612, ht.sans(38, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.32)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .68) - lg.height // 2))
    txt(img, .735, "Limited time offer. Select stylists only.", ht.sans(32, "SemiBold"))
    return img


O = [(0.0, 3 * B - .05, title("Holiday party this week?", "your hair is on the guest list", y=.22, size=104), False),
     (3 * B + .1, 7 * B - .05, title("Blowout + treatment", y=.18), True),
     (7 * B + .05, 14 * B - .05, big("$50", "Good Hair Days"), True),
     (14 * B + .1, 24 * B - .05, title("Treat yourself", "for the holidays", y=.20), True),
     (CTA_AT + .2, TOTAL + 1, cta(), True)]


def alpha(t, a, b, fin, f=.2):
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


def frames(src, t0, n):
    inp, vf = VIDS[src]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", inp, "-frames:v", str(n),
                          "-vf", f"fps={FPS},{vf}scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    last, pm = None, None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = Image.frombytes("RGB", (W, H), b)
            if src in SWAP:
                last, pm = swapbg(last, pm)
        yield last
    p.stdout.close()
    p.wait()


def push(img, z):
    w, h = W / z, H / z
    return img.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))


out = f"{D}/CHATTERS_blowout50_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .035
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
print(f"blowout50: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
