"""bw_v4 — "5 Boxing Week restocks" countdown (5 -> 1, not a sales ranking), 30% off Redken, Biolage, Matrix, Goldwell, DesignMe
(chatters.ca homepage banners "30% OFF* Limited time offer", *Exclusions apply; regular sizes only, 1 L not on sale,
none shown). No prices, no end date. Set: Adobe Stock 137784968 (white mosaic tile + marble vanity, make_plate.py).
Each product: big numeral + its pack sub-line as the hair-need hook. Track 506617443 at 112 bpm -> beat grid B = 60/112.
PREVIEW=0,5.5 renders stills only."""
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad"
CUT = f"{S}/sales/bw/cut"
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 112
TX = 465            # text/product centre: right ~15 % (IG buttons) stays clear
INK, GREY, RED = (28, 28, 31), (92, 92, 97), (178, 34, 40)
WALL = (208, 226, 215)
FRONT_EDGE = 1558   # marble front lip (make_plate.py)
def tinted():
    """Soft sage on the tile wall only (sets it apart from boxing30's white marble); the marble stays neutral."""
    a = np.asarray(Image.open(f"{S}/v4/plate.png").convert("RGB"), np.float32)
    k = np.clip((1165 - np.arange(H, dtype=np.float32)) / 30, 0, 1)[:, None, None]
    return Image.fromarray(np.uint8(a * (1 - k) + a * np.array(TINT, np.float32) * k))


TINT = (.835, .905, .855)
PLATE = tinted()
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "goldwell": 19.5, "designme": 20.0}  # real heights, cm
CUTS = {}


def cut(n):
    if n not in CUTS:
        im = Image.open(f"{CUT}/{n}.png").convert("RGBA")
        a = np.asarray(im, np.float32).copy()
        g = np.clip((np.arange(im.height) / im.height - .9) / .1, 0, 1)[:, None, None] * .08
        a[..., :3] = a[..., :3] * np.array([.978, .985, .995]) * (1 - g)  # match the cool vanity light
        CUTS[n] = Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")
    return CUTS[n]


def place(layer, n, x0, base, h):
    im = cut(n)
    im = im.resize((round(im.width * h / im.height), round(h)), Image.LANCZOS)
    x, y = round(x0), round(base - im.height)
    ref = im.transpose(Image.FLIP_TOP_BOTTOM)  # faint reflection in the polished marble
    fade = np.clip(1 - np.arange(im.height) / (im.height * .22), 0, 1)[:, None] * .16
    ref.putalpha(Image.fromarray(np.uint8(np.asarray(ref.getchannel("A")) * fade)))
    ref = ref.filter(ImageFilter.GaussianBlur(3))
    rl = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    rl.alpha_composite(ref, (x, base - 2))
    ra = np.asarray(rl.getchannel("A")).copy()
    ra[FRONT_EDGE:] = 0
    rl.putalpha(Image.fromarray(ra))
    layer.alpha_composite(rl)
    al = np.asarray(im.getchannel("A")) > 100  # contact shadow along the real bottom contour
    sh = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sh)
    for c in range(0, im.width, 2):
        rows = np.where(al[:, c])[0]
        if len(rows):
            k = max(0.0, 1 - (im.height - 1 - rows.max()) / 25)
            if k > 0:
                d.line((x + c, y + rows.max() - 4, x + c, y + rows.max() + 4), fill=int(150 * k), width=3)
    amb = Image.new("L", (W, H), 0)  # wide soft ambient shadow
    ImageDraw.Draw(amb).ellipse((x + im.width * .05, base - 10, x + im.width * .95, base + 16), fill=60)
    sh = Image.fromarray(np.maximum(np.asarray(sh.filter(ImageFilter.GaussianBlur(4))),
                                    np.asarray(amb.filter(ImageFilter.GaussianBlur(14)))))
    blk = Image.new("RGBA", (W, H), (40, 44, 52, 0))
    blk.putalpha(sh)
    layer.alpha_composite(blk)
    layer.alpha_composite(im, (x, y))


# ---------- countdown order (5 -> 1) and the shelf line-up (left -> right = 5 .. 1) ----------
SOLOS = [  # (cut, numeral, brand, name, pack sub-line)
    ("designme", "5", "DESIGNME", "Puff.Me Volumizing Mousse", "whip it up"),
    ("goldwell", "4", "GOLDWELL", "Color Brilliance Shampoo", "for fine to medium hair"),
    ("matrix", "3", "MATRIX", "Mega Sleek Shampoo", "smoothing, for frizzy hair"),
    ("biolage", "2", "BIOLAGE", "Color Last Shampoo", "for colour-treated hair"),
    ("redken", "1", "REDKEN", "All Soft Shampoo", "for dry, brittle hair"),
]
K, BASE = 25.0, 1345
GAP = 16


def _gx():
    ws = [cut(n).width * CM[n] * K / cut(n).height for n, *_ in SOLOS]
    x = TX - (sum(ws) + GAP * 4) / 2
    out = {}
    for (n, *_), w in zip(SOLOS, ws):
        out[n] = x
        x += w + GAP
    return out


GX = _gx()


def group(nudge, only=None):
    layer = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    for n, *_ in SOLOS:
        if only is None or n in only:
            place(layer, n, GX[n] + nudge[n][0], BASE + nudge[n][1], CM[n] * K)
    return layer


def solo(n):
    layer = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    px, _, k = LAY[n]
    h = CM[n] * k
    im = cut(n)
    place(layer, n, px - im.width * h / im.height / 2, 1420, h)
    return layer


# ---------- text: dark ink, soft white glow on the light tile ----------
def ov(rows, grow=45, cx=TX):
    txt = ht.canvas()
    for y, s, f, *c in rows:
        ht.shadow_text(txt, (cx, int(H * y)), s, f, *(c or [INK]), blur=3, alpha=0)
    m = txt.getchannel("A").filter(ImageFilter.MaxFilter(grow)).filter(ImageFilter.GaussianBlur(24))
    lift = Image.new("RGBA", (W, H), WALL + (255,))
    lift.putalpha(m.point(lambda v: int(min(255, v * 1.1) * .85)))
    lift.alpha_composite(txt)
    return lift


MAXW = int(W * .70)
# solo layouts alternate: (product centre, numeral centre, px per cm); the middle one is a closer shot
LAY = {"designme": (610, 262, 33.0), "goldwell": (300, 660, 33.0), "matrix": (610, 250, 41.0),
       "biolage": (300, 660, 33.0), "redken": (610, 250, 38.0)}


def sans(s, size, wt="SemiBold"):
    return ht.fit(s, lambda z: ht.sans(z, wt), size, MAXW)


rnd = np.random.default_rng(4)
NUDGE = {n: (int(rnd.integers(-3, 4)), int(rnd.integers(-2, 3))) for n, *_ in SOLOS}
HOOK, PER, OUTRO, CTA_B, TOTAL_B = 6, 5, 3, 34, 44
START = {"goldwell", "matrix", "biolage"}      # on the vanity at frame 0
LAND = [("designme", 1), ("redken", 2)]        # these two are set down on beats 1 and 2
SHOTS = [(0, HOOK, "hook", 0)]
for i, s in enumerate(SOLOS):
    SHOTS.append((HOOK + PER * i, HOOK + PER * (i + 1), s[0], 10 + i))
SHOTS.append((HOOK + PER * 5, TOTAL_B, NUDGE, 40))
CTA_AT, TOTAL = CTA_B * B, TOTAL_B * B
BRANDS = "Redken  ·  Biolage  ·  Matrix  ·  Goldwell  ·  DesignMe"

O = [(0, HOOK * B - .05, ov([(.165, "5", ht.serif(250)),
                            (.236, "Boxing Week restocks", ht.fit("Boxing Week restocks", ht.script, 96, MAXW)),
                            (.287, "ALL 30% OFF*", sans("ALL 30% OFF*", 80, "Bold"), RED)]), False),
     (3 * B, HOOK * B - .05, ov([(.33, "which one is yours?", sans("which one is yours?", 40), INK)]), True)]
for i, (n, num, brand, name, sub) in enumerate(SOLOS):
    a = (HOOK + PER * i) * B
    b = a + PER * B - .04
    O.append((a, b, ov([(.5, num, ht.serif(470), RED)], 61, LAY[n][1]), False))
    O.append((a, b, ov([(.218, name, ht.fit(name, ht.serif, 70, MAXW)),
                        (.256, f"{brand}  ·  30% OFF", sans(f"{brand}  ·  30% OFF", 34), GREY)]), False))
    O.append((a + .3, b, ov([(.16, sub, ht.fit(sub, ht.script, 96, MAXW))]), True))
O.append(((HOOK + PER * 5) * B + .05, CTA_AT - .04,
          ov([(.19, "Restock your shelf,", ht.fit("Restock your shelf,", ht.serif, 108, MAXW)),
              (.245, "for less.", ht.fit("for less.", ht.script, 104, MAXW))]), True))


def cta():
    img = ov([(.15, "30% off*", ht.fit("30% off*", ht.serif, 150, MAXW)),
              (.199, "your favourite brands", ht.fit("your favourite brands", ht.script, 86, MAXW)),
              (.236, BRANDS, sans(BRANDS, 33), GREY),
              (.274, "Shop at chatters.ca", sans("Shop at chatters.ca", 50, "Bold")),
              (.304, "Chatters Lawson Heights  ·  306-931-3010", sans("Chatters Lawson Heights  ·  306-931-3010", 34), GREY),
              (.328, "Lawson Heights Mall, Saskatoon", sans("Lawson Heights Mall, Saskatoon", 30), GREY)])
    lg = ht.logo("black", 0.2)
    img.alpha_composite(lg, (TX - lg.width // 2, int(H * .345)))
    img.alpha_composite(ov([(.402, "*Limited time offer. Exclusions apply.", sans("*Limited time offer. Exclusions apply.", 28), GREY)]))
    return img


O.append((CTA_AT, TOTAL + 1, cta(), True))


def alpha(t, a, b, fin, f=.16):
    if t < a or t > b:
        return 0.0
    return max(0.0, min(1.0, (t - a) / f if fin else 1.0, (b - t) / f if b < TOTAL else 1.0))


def over(fr, o, a):
    if a <= 0:
        return
    if a < 1:
        o = o.copy()
        o.putalpha(o.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(o)


def view(img, z, dx, dy, cx=TX, cy=H * .6):
    w, h = W / z, H / z
    x0, y0 = cx - w * cx / W + dx, cy - h * cy / H + dy
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def drift(t, seed):
    return (3.0 * math.sin(t * 1.5 + seed) + 1.6 * math.sin(t * 2.9 + seed * 2.3),
            2.2 * math.sin(t * 1.2 + seed * .7) + 1.2 * math.sin(t * 2.5 + seed))


def shift(img, dx, dy):
    """Whole-pixel move that may run off the frame."""
    o = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    o.paste(img, (round(dx), round(dy)))
    return o


GRAIN = [np.random.default_rng(i).normal(0, 2.2, (H, W, 1)).astype(np.float32) for i in range(6)]
PREV = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]
def render(k):
    """Shot k -> its own segment file; returns the frame count."""
    a, b, what, seed = SHOTS[k]
    total = 0
    out = f"{S}/v4/seg{k}.mp4"
    ff = None if PREV else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
        stdin=subprocess.PIPE)
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    if PREV and not any(f0 <= v * FPS < f1 for v in PREV):
        return 0
    hook = what == "hook"
    layer = group(NUDGE, START) if hook else group(what) if isinstance(what, dict) else solo(what)
    drops = [(group(NUDGE, {n}), bt * B) for n, bt in LAND] if hook else []
    for i in range(f1 - f0):
        t = (f0 + i) / FPS
        if PREV and not any(abs(t - v) < .5 / FPS for v in PREV):
            continue
        p = i / max(1, f1 - f0 - 1)
        e = p * p * (3 - 2 * p)
        if hook or isinstance(what, dict):
            zp, zl = 1.02 + .010 * e, 1.02 + .022 * e
        else:
            zp, zl = 1.024 + .014 * e, 1.022 + .032 * e
        dx, dy = drift(t, seed)
        fr = view(PLATE, zp, dx, dy).convert("RGBA")
        slide = 0
        if isinstance(what, str) and not hook:   # each product glides in from its own side
            q = min(1, i / 10)
            slide = (1 - q) ** 3 * (1 if LAY[what][0] > 500 else -1) * 260
        prod = view(layer, zl, dx * 1.15, dy * 1.15)
        fr.alpha_composite(shift(prod, slide, 0) if abs(slide) >= 1 else prod)
        for dl, land in drops:                   # set down from above, soft settle
            q = (t - land + .22) / .22
            if q <= 0:
                continue
            up = 0 if q >= 1 else (1 - q * q) * 330
            lay = dl
            if q < 1:
                lay = dl.copy()
                lay.putalpha(dl.getchannel("A").point(lambda v, k=min(1, q * 2.5): int(v * k)))
            fr.alpha_composite(shift(view(lay, zl, dx * 1.15, dy * 1.15), 0, -up))
        for oa, ob, im, fin in O:
            over(fr, im, alpha(t, oa, ob, fin))
        arr = np.clip(np.asarray(fr.convert("RGB"), np.float32) + GRAIN[(f0 + i) % 6], 0, 255).astype(np.uint8)
        if PREV:
            Image.fromarray(arr).save(f"{S}/v4/prev_{t:.2f}.png")
            continue
        ff.stdin.write(arr.tobytes())
        total += 1
    if ff:
        ff.stdin.close()
        ff.wait()
    return total


with ProcessPoolExecutor(min(len(SHOTS), os.cpu_count() or 1)) as ex:
    n = sum(ex.map(render, range(len(SHOTS))))
if not PREV:
    with open(f"{S}/v4/segs.txt", "w") as fh:
        fh.writelines(f"file 'seg{k}.mp4'\n" for k in range(len(SHOTS)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/v4/segs.txt", "-c", "copy",
                    "-movflags", "+faststart", f"{D}/CHATTERS_bw_v4_SILENT.mp4"], check=True)
print(f"bw_v4: {len(SHOTS)} shots, {n / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
