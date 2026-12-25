"""Boxing Week 30% off reel: Redken, Biolage, Matrix, Goldwell, DesignMe (chatters.ca homepage banners
"30% off* Limited time offer", prices verified 2026-12-24 on the regular sizes shown; the 1 L sizes are NOT discounted,
so none appear). No prices on screen, no end date (none published). Built on the steals75 set: real Lawson Heights
"happy" wall + station counter, official chatters.ca packshots (cut-outs in the scratchpad only), scaled by real height.
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
CUT = os.environ.get("CUT_DIR", f"{S}/bw/cut")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
TX = 470            # text/product centre: keeps the right ~15 % (IG buttons) free
INK, GREY = (30, 30, 32), (88, 88, 92)
WALL = (242, 243, 245)
FRONT_EDGE = 1440   # table front lip (make_plate.py); reflections stop here
PLATE = Image.open(f"{S}/bw/plate_bokeh.png").convert("RGB")  # make_plate.py (stock 303402011)
CM = {  # real pack heights (cm), estimated from pack sizes
    "redken": 19.5,    # All Soft Shampoo 300 ml
    "biolage": 21.0,   # Color Last Shampoo 400 ml
    "matrix": 19.0,    # Mega Sleek Shampoo 300 ml
    "goldwell": 19.5,  # Dualsenses Color Brilliance Shampoo 300 ml
    "designme": 20.0,  # Puff.Me Volumizing Mousse 250 ml can
}
CUTS = {}


def cut(n):
    if n not in CUTS:
        im = Image.open(f"{CUT}/{n}.png").convert("RGBA")
        rgb = np.asarray(im, np.float32)
        g = np.clip((np.arange(im.height) / im.height - .9) / .1, 0, 1)[:, None, None] * .10  # base falloff
        rgb[..., :3] = rgb[..., :3] * np.array([.975, .982, .995]) * (1 - g)
        CUTS[n] = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)), "RGBA")
    return CUTS[n]


def place(layer, n, x0, base, h):
    """x0 = left edge; h = pixel height (from real cm)."""
    im = cut(n)
    im = im.resize((round(im.width * h / im.height), round(h)), Image.LANCZOS)
    x, y = round(x0), round(base - im.height)
    # reflection in the laminate
    ref = im.transpose(Image.FLIP_TOP_BOTTOM)
    fade = np.clip(1 - np.arange(im.height) / (im.height * .3), 0, 1)[:, None] * .26
    ref.putalpha(Image.fromarray(np.uint8(np.asarray(ref.getchannel("A")) * fade)))
    ref = ref.filter(ImageFilter.GaussianBlur(2.5))
    rl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rl.alpha_composite(ref, (x, base - 2))
    ra = np.asarray(rl.getchannel("A")).copy()
    ra[FRONT_EDGE:] = 0
    rl.putalpha(Image.fromarray(ra))
    layer.alpha_composite(rl)
    # contact shadow following the real bottom contour
    al = np.asarray(im.getchannel("A")) > 100
    sh = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sh)
    for c in range(0, im.width, 2):
        rows = np.where(al[:, c])[0]
        if len(rows):
            k = max(0.0, 1 - (im.height - 1 - rows.max()) / 25)
            if k > 0:
                d.line((x + c, y + rows.max() - 4, x + c, y + rows.max() + 5), fill=int(190 * k), width=3)
    blk = Image.new("RGBA", (W, H), (18, 18, 20, 0))
    blk.putalpha(sh.filter(ImageFilter.GaussianBlur(5)))
    layer.alpha_composite(blk)
    layer.alpha_composite(im, (x, y))


# ---------- group: 5 products, two shallow rows, interleaved so no label is hidden ----------
K = 20.0  # px per cm in the group shot
BACK_BASE, FRONT_BASE = 1236, 1348
GROUP = [("designme", "f"), ("redken", "b"), ("matrix", "f"), ("biolage", "b"), ("goldwell", "f")]  # left -> right


def _group_x():
    ws = [cut(n).width * CM[n] * K / cut(n).height for n, _ in GROUP]
    gaps = [-2, 2, 0, 2]
    span = sum(ws) + sum(gaps)
    x, out = TX - span / 2, {}
    for (n, _), w, g in zip(GROUP, ws, gaps + [0]):
        out[n] = x
        x += w + g
    return out


GX = _group_x()


def group(shown):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for row in ("b", "f"):
        for n, r in GROUP:
            if r == row and n in shown:
                place(layer, n, GX[n] + shown[n][0], (BACK_BASE if r == "b" else FRONT_BASE) + shown[n][1], CM[n] * K)
    return layer


def solo(n):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = cut(n)
    h = min(640, 700 * im.height / im.width)  # one px/cm for the shot, sized to the frame
    place(layer, n, TX - im.width * h / im.height / 2, 1300, h)
    return layer


# ---------- text: dark ink on the wall; only a tight, faint word-shaped lift behind it ----------
def ov(rows, grow=55):
    txt = ht.canvas()
    for y, s, f, *c in rows:
        ht.shadow_text(txt, (TX, int(H * y)), s, f, *(c or [INK]), blur=3, alpha=0)
    m = txt.getchannel("A").filter(ImageFilter.MaxFilter(grow)).filter(ImageFilter.GaussianBlur(26))
    lift = Image.new("RGBA", (W, H), WALL + (255,))
    lift.putalpha(m.point(lambda v: int(min(255, v * 1.15) * .9)))
    lift.alpha_composite(txt)
    return lift


MAXW = int(W * .72)


def sans(s, size, wt="SemiBold"):
    return ht.fit(s, lambda z: ht.sans(z, wt), size, MAXW)


SOLOS = [  # (cut, brand line, name, sub-line taken from the pack)
    ("redken", "REDKEN", "All Soft Shampoo", "for dry, brittle hair"),
    ("biolage", "BIOLAGE", "Color Last Shampoo", "for colour-treated hair"),
    ("matrix", "MATRIX", "Mega Sleek Shampoo", "smoothing, for frizzy hair"),
    ("goldwell", "GOLDWELL", "Color Brilliance Shampoo", "for fine to medium hair"),
    ("designme", "DESIGNME", "Puff.Me Volumizing Mousse", "whip it up"),
]
FIRST = ["designme", "redken", "biolage", "goldwell"]  # on the counter from frame 0; matrix lands on beat 2
rnd = np.random.default_rng(11)
NUDGE = {n: (int(rnd.integers(-4, 5)), int(rnd.integers(-2, 3))) for n, _ in GROUP}
ZERO = {n: (0, 0) for n, _ in GROUP}

SHOTS = [(0, 2, {n: NUDGE[n] for n in FIRST}, 0), (2, 4, dict(NUDGE), 0)]
for i, sol in enumerate(SOLOS):
    SHOTS.append((4 + 3 * i, 7 + 3 * i, sol[0], 20 + i))
SHOTS.append((19, 30, ZERO, 40))
CTA_AT, TOTAL = 22 * B, 30 * B
BRANDS = "Redken  ·  Biolage  ·  Matrix  ·  Goldwell  ·  DesignMe"

O = [(0, 4 * B - .05, ov([(.205, "30% off.", ht.serif(180)),
                          (.255, "Boxing Week faves", ht.fit("Boxing Week faves", ht.script, 92, MAXW))]), False),
     (1.5 * B, 4 * B - .05, ov([(.295, BRANDS, sans(BRANDS, 36))]), True)]
for i, (n, brand, name, sub) in enumerate(SOLOS):
    a = (4 + 3 * i) * B
    O.append((a, a + 3 * B - .04, ov([(.155, f"{brand}  ·  30% OFF", sans(f"{brand}  ·  30% OFF", 34), GREY),
                                      (.21, name, ht.fit(name, ht.serif, 100, MAXW))]), False))
    O.append((a + .45, a + 3 * B - .04, ov([(.258, sub, ht.fit(sub, ht.script, 80, MAXW))]), True))
O.append((19 * B + .05, CTA_AT - .04, ov([(.2, "Restock your shelf,", ht.fit("Restock your shelf,", ht.serif, 112, MAXW)),
                                          (.252, "for less.", ht.fit("for less.", ht.script, 104, MAXW))]), True))


def cta():
    img = ov([(.165, "30% off", ht.fit("30% off", ht.serif, 150, MAXW)),
              (.212, "your favourite brands", ht.fit("your favourite brands", ht.script, 88, MAXW)),
              (.249, BRANDS, sans(BRANDS, 34), GREY),
              (.284, "Shop at chatters.ca", sans("Shop at chatters.ca", 48, "Bold")),
              (.313, "Chatters Lawson Heights  ·  306-931-3010", sans("Chatters Lawson Heights  ·  306-931-3010", 34), GREY)])
    lg = ht.logo("black", 0.22)
    img.alpha_composite(lg, (TX - lg.width // 2, int(H * .334)))
    img.alpha_composite(ov([(.378, "Limited time offer. Exclusions apply.", sans("Limited time offer. Exclusions apply.", 28), GREY)]))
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


def view(img, z, dx, dy, cx=TX, cy=H * .55):
    w, h = W / z, H / z
    x0, y0 = cx - w * cx / W + dx, cy - h * cy / H + dy
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def drift(t, seed):
    return (3.5 * math.sin(t * 1.7 + seed) + 2.0 * math.sin(t * 3.1 + seed * 2.3),
            2.6 * math.sin(t * 1.3 + seed * .7) + 1.4 * math.sin(t * 2.7 + seed))


GRAIN = [np.random.default_rng(i).normal(0, 2.4, (H, W, 1)).astype(np.float32) for i in range(6)]
PREV = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]  # e.g. PREVIEW=0,5.5 -> stills only
out = f"{S}/bw/_preview.mp4" if PREV else f"{D}/CHATTERS_boxing30_SILENT.mp4"
ff = None if PREV else subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
hook_end = round(4 * B * FPS)
for a, b, what, seed in SHOTS:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    if PREV and not any(f0 <= v * FPS < f1 for v in PREV):
        continue
    layer = group(what) if isinstance(what, dict) else solo(what)
    for i in range(f1 - f0):
        t = (f0 + i) / FPS
        if PREV and not any(abs(t - v) < .5 / FPS for v in PREV):
            continue
        if f0 < hook_end:  # hook = one locked-off shot (stop-motion landing): camera on global time
            p = t / (4 * B)
            zp, zl = 1.02 + .012 * p, 1.02 + .02 * p
        else:
            p = i / max(1, f1 - f0 - 1)
            e = p * p * (3 - 2 * p) if b - a <= 3 else p
            zp, zl = 1.022 + .016 * e, 1.02 + .035 * e
        dx, dy = drift(t, seed if f0 >= hook_end else 0)
        fr = view(PLATE, zp, dx, dy).convert("RGBA")
        fr.alpha_composite(view(layer, zl, dx * 1.15, dy * 1.15))
        for oa, ob, im, fin in O:
            over(fr, im, alpha(t, oa, ob, fin))
        arr = np.clip(np.asarray(fr.convert("RGB"), np.float32) + GRAIN[(f0 + i) % 6], 0, 255).astype(np.uint8)
        if PREV:
            Image.fromarray(arr).save(f"{S}/bw/prev_{t:.2f}.png")
            continue
        ff.stdin.write(arr.tobytes())
        total += 1
if ff:
    ff.stdin.close()
    ff.wait()
print(f"boxing30: {len(SHOTS)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
