"""$50 Blowout & Treatment ("Good Hair Days for $50") reel. Offer as shown on chatters.ca 2026-12-21: "Limited time
offer, $50 blowout & treatment, select stylists only"; no end date published, none invented. Stock: free,
isGenTech=false, no faces, never used before. Background: real Lawson Heights "happy" wall plate. F_funk bed, CTA on beat 10.
"""
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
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
    "reveal": (f"{RAW}/AdobeStock_2081940790.mov", ""),                     # glossy straight hair, back view
    "gloss": (f"{RAW}/AdobeStock_1677054804.mov", ""),                      # hand through shiny hair, back view
    "glossz": (f"{RAW}/AdobeStock_1677054804.mov", "crop=940:1671:140:110,"),  # same, cropped past the stylist's arm
}
# Background swap (user 2026-12-21: use the real Chatters Lawson Heights background): subject cut out
# (rembg u2net + u2net_human_seg, mask eased over time) and set on a soft-focus plate of the salon's own
# "happy" wall, rebuilt from the Lorne upload (lorne_perm_trend/src) by make_plate.py.
PLATE = Image.open(f"{S}/plate_blur.png").convert("RGB")
SWAP = {"reveal", "gloss", "glossz"}
SESS = {}


def swapbg(img, prev, ref=None):
    small = img.resize((540, 960), Image.BILINEAR)
    m = None
    for k in ("u2net", "u2net_human_seg"):
        SESS.setdefault(k, new_session(k))
        mk = remove(small, session=SESS[k], only_mask=True)
        m = mk if m is None else ImageChops.lighter(m, mk)
    if prev is not None:
        m = Image.blend(prev, m, .5)
    if ref is not None:  # cream sweater on beige wall: models drop the left shoulder; mirror the body below the hands
        m = ImageChops.lighter(m, ImageChops.multiply(ImageOps.mirror(m), ref))
    big = m.filter(ImageFilter.MinFilter(3)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))
    return Image.composite(img, PLATE, big), m


SEG = [  # (beat_start, beat_end, source, t0, speed); only hand-free / arm-free moments (review 2026-12-21)
    (0, 4, "glossz", 6.36, 1.0),
    (4, 7, "glossz", 0.9, 1.0),
    (7, 10, "reveal", 9.35, 0.42),  # 60 fps source slowed; starts after the hands leave
    (10, 16, "plate", 0, 1.0),      # CTA on the salon's own happy wall
]
CTA_AT, TOTAL = 10 * B, 16 * B
GLOW = (255, 255, 255)


def txt(img, y, s, f, glow=150):
    """Dark ink with a soft white glow: invisible on the white wall, lifts the type off hair. No boxes."""
    xy = (W // 2, int(H * y))
    g = Image.new("RGBA", img.size, GLOW + (0,))  # white base: no grey fringe from blurring transparent black
    ImageDraw.Draw(g).text(xy, s, font=f, fill=GLOW + (glow,), anchor="ms", stroke_width=10, stroke_fill=GLOW + (glow,))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=INK + (255,), anchor="ms")


def title(line, sub=None, y=.20, size=116, ssize=88):
    img = ht.canvas()
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        txt(img, y + .063, sub, ht.fit(sub, ht.script, ssize, int(W * .84)))
    return img


def big(num, sub, y=.40):
    img = ht.canvas()
    txt(img, y, num, ht.serif(330), 170)
    txt(img, y + .065, sub, ht.fit(sub, ht.script, 96, int(W * .84)))
    return img


def cta():
    img = ht.canvas()
    m = Image.new("L", (W, H), 0)  # white light falloff on the white wall (not a grey scrim): quiets the lettering
    ImageDraw.Draw(m).ellipse((-W * .15, H * .28, W * 1.15, H * .76), fill=205)
    wash = Image.new("RGBA", (W, H), (246, 246, 247, 255))
    wash.putalpha(m.filter(ImageFilter.GaussianBlur(90)))
    img.alpha_composite(wash)
    rows = [("$50", .40, ht.serif(240)),
            ("blowout & treatment", .46, ht.fit("blowout & treatment", ht.script, 100, int(W * .8))),
            ("Book at Chatters Lawson Heights", .535, ht.fit("Book at Chatters Lawson Heights", ht.sans, 52, int(W * .86))),
            ("306-931-3010  ·  Lawson Heights Mall, Saskatoon", .572, ht.sans(38, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("black", 0.32)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .64) - lg.height // 2))
    txt(img, .70, "Limited time offer. Select stylists only.", ht.sans(32, "SemiBold"))
    return img


O = [(0.0, 4 * B - .05, title("Holiday party this week?", "your hair is on the guest list", y=.07, size=100), False),
     (4 * B + .1, 7 * B - .05, title("Blowout + treatment", y=.10), True),
     (7 * B + .05, 10 * B - .05, title("$50", "Good Hair Days", y=.10, size=150), True),
     (CTA_AT + .25, TOTAL + 1, cta(), True)]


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


def frames(src, t0, n, spd=1.0):
    if src == "plate":
        for _ in range(n):
            yield PLATE
        return
    inp, vf = VIDS[src]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", inp, "-frames:v", str(n),
                          "-vf", f"setpts={1 / spd:.3f}*PTS,fps={FPS},{vf}scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    last, pm = None, None
    ref = None
    if src == "reveal":  # lower-body band (shoulders down) where the mirrored mask is used
        ref = Image.new("L", (540, 960), 0)
        ref.paste(255, (0, int(960 * .53), 540, 960))
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = Image.frombytes("RGB", (W, H), b)
            if src in SWAP:
                last, pm = swapbg(last, pm, ref)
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
for a, b, src, t0, spd in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .035
    if os.environ.get("PREVIEW"):
        for k, q in enumerate((.03, .5, .97)):
            fr = next(iter(frames(src, t0 + q * (b - a) * B * spd, 1, spd))).convert("RGBA")
            for oa, ob, im, fin in O:
                over(fr, im, alpha(a * B + q * (b - a) * B, oa, ob, fin))
            fr.convert("RGB").save(f"{S}/rev2/pv_{a:02d}_{k}.jpg", quality=85)
        continue
    for i, img in enumerate(frames(src, t0, f1 - f0, spd)):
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
