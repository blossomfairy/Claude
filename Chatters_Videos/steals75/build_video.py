"""Beauty Steals 75% off (online, chatters.ca/75-off, verified 2026-12-21) reel.
Set: the real Lawson Heights "happy" wall + grey station counter (make_plate.py). Products = official chatters.ca packshots
(in stock on 2026-12-21; cut out with rembg, kept in the scratchpad, never in the repo). No prices on screen.
Rhythm: stop-motion haul fills the counter (hook) -> 8 solo products, 3 beats each -> haul again, CTA on beat 30.
Camera: slow push with a little handheld drift, products dolly a touch faster than the wall (depth), light grain.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import subprocess

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
CUT = os.environ.get("CUT_DIR", f"{S}/steals_cut")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
INK, GREY = (30, 30, 32), (92, 92, 96)
PLATE = Image.open(f"{S}/steals_plate.png").convert("RGB")
CUTS = {}


def cut(n):
    if n not in CUTS:
        CUTS[n] = Image.open(f"{CUT}/{n}.png").convert("RGBA")
    return CUTS[n]


def place(layer, n, cx, base, h, wmax=10_000):
    im = cut(n)
    s = min(h / im.height, wmax / im.width)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = round(cx - im.width / 2), round(base - im.height)
    rgb = np.asarray(im, np.float32)
    g = np.clip((np.arange(im.height) / im.height - .9) / .1, 0, 1)[:, None, None] * .10  # bounce-light falloff at the base
    rgb[..., :3] = rgb[..., :3] * np.array([.975, .982, .995]) * (1 - g)
    im = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)), "RGBA")
    al = np.asarray(im.getchannel("A")) > 100
    sh = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sh)
    for cx_ in range(0, im.width, 2):  # contact shadow that follows the real bottom contour
        rows = np.where(al[:, cx_])[0]
        if len(rows):
            yb = y + rows.max()
            k = max(0.0, 1 - (base - yb) / 30)
            if k > 0:
                d.line((x + cx_, yb - 5, x + cx_, yb + 7), fill=int(170 * k), width=3)
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    soft = Image.new("L", (W, H), 0)
    ImageDraw.Draw(soft).ellipse((x - im.width * .08, base - 26, x + im.width * 1.08, base + 40), fill=75)
    sh = Image.fromarray(np.maximum(np.asarray(sh), np.asarray(soft.filter(ImageFilter.GaussianBlur(26)))))
    blk = Image.new("RGBA", (W, H), (20, 20, 22, 0))
    blk.putalpha(sh)
    layer.alpha_composite(blk)
    layer.alpha_composite(im, (x, y))


BACK_H, GAP = 475, 12
_bw = [round(cut(n).width * BACK_H / cut(n).height) for n in ("p5", "p3", "p14", "p22", "p13", "p25")]
_x = (W - sum(_bw) - GAP * 5) / 2
BACK = []  # back row packed and centred: (cut, x centre)
for n, w in zip(("p5", "p3", "p14", "p22", "p13", "p25"), _bw):
    BACK.append((n, _x + w / 2))
    _x += w + GAP
FRONT = [("p7", 290), ("p17", 790)]


def haul(shown):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for n, cx in BACK:
        if n in shown:
            place(layer, n, cx + shown[n][0], 1462 + shown[n][1], BACK_H)
    for n, cx in FRONT:
        if n in shown:
            place(layer, n, cx + shown[n][0], 1625 + shown[n][1], 400, 440)
    return layer


def solo(n):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    place(layer, n, W / 2, 1540, 900, 800)
    return layer


# ---------- text overlays (dark ink on the white wall, feathered white glow behind) ----------
def glow(img, y0, y1, a=238):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((-W * .12, y0, W * 1.12, y1), fill=a)
    g = Image.new("RGBA", (W, H), (242, 243, 245, 255))
    g.putalpha(m.filter(ImageFilter.GaussianBlur(45)))
    img.alpha_composite(g)


def line(img, y, s, f, col=INK):
    ht.shadow_text(img, (W // 2, int(H * y)), s, f, col, blur=3, alpha=0)


def ov(rows, glow_span=None):
    img = ht.canvas()
    if glow_span:
        glow(img, H * glow_span[0], H * glow_span[1])
    for y, s, f, *c in rows:
        line(img, y, s, f, *(c or [INK]))
    return img


def sans(s, size, wt="SemiBold", maxw=.84):
    return ht.fit(s, lambda z: ht.sans(z, wt), size, int(W * maxw))


SOLOS = [  # (cut, brand line, name, natural sub-line)
    ("p5", "INTELLIGENT NUTRIENTS", "Bell-curve Curl Cream", "for curls & waves"),
    ("p7", "ETHIQUE", "Repairing Shampoo Bar", "one bar, no bottle"),
    ("p14", "FANOLA", "No Yellow Mask", "the purple one, for blondes"),
    ("p22", "LAKMÉ TEKNIA", "Organic Balance Oil", "a few drops on the ends"),
    ("p3", "INTELLIGENT NUTRIENTS", "Pure Plenty Scalp Serum", "for your scalp routine"),
    ("p17", "ETHIQUE", "Purple Shampoo Bar", "for blonde & grey hair"),
    ("p13", "FANOLA", "Thermo-Protective Cream", "before the flat iron"),
    ("p25", "LAKMÉ TEKNIA", "Frizz Control Cream", "for frizz-prone hair"),
]
ORDER = ["p14", "p17", "p5", "p22", "p7", "p3", "p25", "p13"]  # stop-motion placement order in the hook
rnd = np.random.default_rng(11)
NUDGE = {n: (int(rnd.integers(-6, 7)), int(rnd.integers(-3, 4))) for n in ORDER}

SHOTS = []  # (beat_start, beat_end, layer_fn, cam_seed)
SHOTS.append((0, 1, {n: NUDGE[n] for n in ORDER[:2]}, 0))  # hook: two on the counter, then one lands every half beat
for k in range(1, 7):
    SHOTS.append((.5 + k * .5, 1 + k * .5, {n: NUDGE[n] for n in ORDER[:k + 2]}, k))
for i, sol in enumerate(SOLOS):
    SHOTS.append((4 + 3 * i, 7 + 3 * i, sol[0], 20 + i))
SHOTS.append((28, 38, {n: (0, 0) for n in ORDER}, 40))
CTA_AT, TOTAL = 30 * B, 38 * B

O = [(0, 4 * B - .05, ov([(.165, "75% off.", ht.serif(178))], (.04, .24)), False),
     (1 * B, 4 * B - .05, ov([(.222, "not a typo", ht.fit("not a typo", ht.script, 96, int(W * .8)))], (.16, .27)), True),
     (2 * B, 4 * B - .05, ov([(.268, "Beauty Steals  ·  online at chatters.ca", sans("Beauty Steals  ·  online at chatters.ca", 42))],
                             (.21, .30)), True)]
for i, (n, brand, name, sub) in enumerate(SOLOS):
    a = (4 + 3 * i) * B
    O.append((a, a + 3 * B - .04, ov([(.125, f"{brand}  ·  75% OFF", sans(f"{brand}  ·  75% OFF", 36), GREY),
                                      (.183, name, ht.fit(name, ht.serif, 104, int(W * .88)))], (.06, .24)), False))
    O.append((a + .45, a + 3 * B - .04, ov([(.235, sub, ht.fit(sub, ht.script, 84, int(W * .84)))], (.18, .28)), True))
O.append((28 * B + .05, CTA_AT - .04, ov([(.17, "Stocking stuffers,", ht.serif(118)),
                                          (.225, "sorted.", ht.fit("sorted.", ht.script, 110, int(W * .8)))], (.07, .28)), True))


def cta():
    img = ov([(.125, "Beauty Steals", ht.serif(136)),
              (.185, "75% off", ht.fit("75% off", ht.script, 118, int(W * .8))),
              (.242, "online at chatters.ca/75-off", sans("online at chatters.ca/75-off", 52, "Bold")),
              (.282, "Chatters Lawson Heights  ·  306-931-3010", sans("Chatters Lawson Heights  ·  306-931-3010", 40), GREY)],
             (.04, .42))
    lg = ht.logo("black", 0.30)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .345) - lg.height // 2))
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


def view(img, z, dx, dy, cx=W / 2, cy=H * .62):
    w, h = W / z, H / z
    x0, y0 = cx - w * cx / W + dx, cy - h * cy / H + dy
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def drift(t, seed):
    return (4.0 * math.sin(t * 1.7 + seed) + 2.2 * math.sin(t * 3.1 + seed * 2.3),
            3.0 * math.sin(t * 1.3 + seed * .7) + 1.6 * math.sin(t * 2.7 + seed))


GRAIN = [np.random.default_rng(i).normal(0, 2.4, (H, W, 1)).astype(np.float32) for i in range(6)]
PREV = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]  # e.g. PREVIEW=0,5.5 -> stills only
out = f"{S}/s75f/_preview.mp4" if PREV else f"{D}/CHATTERS_steals75_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
if PREV:
    ff.stdin.close()
total = 0
hook_end = round(4 * B * FPS)
for a, b, what, seed in SHOTS:
    layer = haul(what) if isinstance(what, dict) else solo(what)
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    for i in range(f1 - f0):
        t = (f0 + i) / FPS
        if PREV and not any(abs(t - v) < .5 / FPS for v in PREV):
            continue
        if f0 < hook_end:  # hook is one continuous locked-off shot (stop-motion): camera runs on global time
            p, zp, zl = t / (4 * B), 1.02, 1.02
            zp, zl = zp + .012 * p, zl + .02 * p
        else:
            p = i / max(1, f1 - f0 - 1)
            e = p * p * (3 - 2 * p) if b - a <= 3 else p
            zp, zl = 1.025 + .018 * e, 1.02 + .045 * e
        dx, dy = drift(t, seed if f0 >= hook_end else 0)
        fr = view(PLATE, zp, dx, dy).convert("RGBA")
        fr.alpha_composite(view(layer, zl, dx * 1.15, dy * 1.15))
        for oa, ob, im, fin in O:
            over(fr, im, alpha(t, oa, ob, fin))
        arr = np.asarray(fr.convert("RGB"), np.float32) + GRAIN[(f0 + i) % 6]
        if PREV:
            Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(f"{S}/s75f/prev_{t:.2f}.png")
            continue
        ff.stdin.write(np.clip(arr, 0, 255).astype(np.uint8).tobytes())
        total += 1
ff.stdin.close()
ff.wait()
print(f"steals75: {len(SHOTS)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
