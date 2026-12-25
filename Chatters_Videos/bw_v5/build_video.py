"""Boxing Week 30% off reel, v5 "colour-block editorial".
Each product on its own full-frame colour field sampled from its pack (wall + deeper floor tone), magazine layout in
the house serif/script, colour fields slide between shots, a five-column lineup reunites them, CTA on a clean light
field with the black house logo. Facts: chatters.ca homepage banners 2026-12-24 ("30% OFF*", "LIMITED TIME OFFER",
"*Exclusions apply"); regular sizes only (1 L sizes are not discounted); no prices, no end date on screen.
usage: python3 build_video.py            -> CHATTERS_bw_v5_SILENT.mp4
       PREVIEW=0,4.2 python3 build_video.py -> stills in the scratchpad
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/sales/bw"
sys.path.insert(0, "/root/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
                   "chatters-house-style/skills/chatters-house-style/scripts")
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 99                       # track tempo (Adobe Stock 481021224, ~99 bpm)
INK = (28, 28, 30)
HORIZON = 1255                    # wall/floor seam
BASE = 1405                       # product base line (< 75 % of frame)
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "goldwell": 19.5, "designme": 20.0}
# wall / floor colours sampled from each pack, lifted to light editorial tones (Redken kept golden, never brown)
FIELD = {
    "redken": ((248, 226, 166), (238, 202, 118)),
    "biolage": ((252, 251, 251), (247, 170, 203)),
    "matrix": ((251, 168, 82), (241, 136, 50)),
    "goldwell": ((232, 221, 243), (213, 197, 232)),
    "designme": ((246, 182, 210), (236, 156, 193)),
}
INFO = {
    "redken": ("Redken", "All Soft Shampoo", "for dry, brittle hair"),
    "biolage": ("Biolage", "Color Last Shampoo", "for colour-treated hair"),
    "matrix": ("Matrix", "Mega Sleek Shampoo", "smoothing, for frizzy hair"),
    "goldwell": ("Goldwell", "Color Brilliance Shampoo", "for fine to medium hair"),
    "designme": ("DesignMe", "Puff.Me Volumizing Mousse", "whip it up"),
}
ORDER = ["redken", "biolage", "matrix", "goldwell", "designme"]
ONSCREEN = []


# ---------- elements: cropped RGBA arrays placed on the canvas ----------
class El:
    def __init__(self, img, t_in=0.0, rise=22, dur=.45):
        bb = img.getbbox()
        self.x, self.y = bb[0], bb[1]
        self.a = np.asarray(img.crop(bb), np.float32) / 255
        self.t_in, self.rise, self.dur = t_in, rise, dur


def text_el(text, fnt, xy, anchor="ls", fill=INK, glow=True, t_in=0.0, rise=22):
    ONSCREEN.append(text)
    img = ht.canvas()
    if glow:  # dark ink with a soft WHITE glow (no dark smudges on light fields)
        g = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        ImageDraw.Draw(g).text(xy, text, font=fnt, fill=(255, 255, 255, 120), anchor=anchor)
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=fill + (255,), anchor=anchor)
    return El(img, t_in, rise)


def tracked(text, size, weight, x, y, anchor="l", spacing=.22, t_in=0.0, fill=INK):
    """Letter-spaced sans caps (magazine kicker)."""
    ONSCREEN.append(text)
    f = ht.sans(size, weight)
    sp = size * spacing
    wd = sum(f.getlength(c) for c in text) + sp * (len(text) - 1)
    x0 = x - wd / 2 if anchor == "m" else x
    img = ht.canvas()
    d = ImageDraw.Draw(img)
    for c in text:
        d.text((x0, y), c, font=f, fill=fill + (255,), anchor="ls")
        x0 += f.getlength(c) + sp
    return El(img, t_in)


def comp(dst, el, a, dx=0.0, dy=0.0):
    if a <= 0:
        return
    x, y = int(round(el.x + dx)), int(round(el.y + dy))
    h, w = el.a.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = el.a[y0 - y:y1 - y, x0 - x:x1 - x]
    al = s[..., 3:4] * a
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - al) + s[..., :3] * 255 * al


def ease(p):
    p = min(max(p, 0.0), 1.0)
    return p * p * (3 - 2 * p)


def ease_out(p):
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


# ---------- set: wall + floor colour field ----------
def field(wall, floor, horizon=HORIZON):
    y = np.arange(H, dtype=np.float32)[:, None, None]
    x = np.arange(W, dtype=np.float32)[None, :, None]
    wall, floor = np.array(wall, np.float32), np.array(floor, np.float32)
    k = np.clip((y - horizon + 4) / 8, 0, 1)                    # soft seam
    base = wall * (1 - k) + floor * k
    # gentle studio light: brighter top-left, soft falloff to edges, floor darkens toward camera a touch
    r = np.sqrt(((x - 380) / 900) ** 2 + ((y - 620) / 1300) ** 2)
    light = 1.035 - .07 * np.clip(r, 0, 1.2)
    light = light - .03 * np.clip((y - horizon) / (H - horizon), 0, 1) * k
    return np.clip(base * light + (255 - base) * .0, 0, 255)


CUTS = {}


def product(n, h):
    im = Image.open(f"{S}/cut/{n}.png").convert("RGBA")
    if n == "redken":  # gentle exposure lift so the gold pack reads golden, not brown, on the gold field
        a_ = np.asarray(im, np.float32)
        rgb = 255 * (a_[..., :3] / 255) ** .84
        lum = rgb.mean(2, keepdims=True)
        a_[..., :3] = np.clip(lum + (rgb - lum) * 1.10, 0, 255)
        im = Image.fromarray(np.uint8(a_), "RGBA")
    return im.resize((round(im.width * h / im.height), round(h)), Image.LANCZOS)


def product_el(n, cx, h, wall, floor, base=BASE, t_in=0.0, rise=0, soft=1.0):
    """Product with an elegant soft shadow tinted from the field (never black) + a soft contact shadow."""
    im = product(n, h)
    x, y = round(cx - im.width / 2), round(base - im.height)
    lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    a = im.getchannel("A")
    # cast shadow on the wall: offset right/down, wide feather, colour = darker wall tone
    tone = tuple(int(c * .62) for c in wall)
    sh = Image.new("L", (W, H), 0)
    sh.paste(a.point(lambda v: int(v * .30 * soft)), (x + 34, y + 16))
    m = np.asarray(sh, np.float32)
    m[base + 6:] = 0                                            # shadow stays on the wall
    sh = Image.fromarray(np.uint8(m)).filter(ImageFilter.GaussianBlur(26))
    s1 = Image.new("RGBA", (W, H), tone + (0,))
    s1.putalpha(sh)
    lay.alpha_composite(s1)
    # contact shadow on the floor: soft ellipse following the base width
    ftone = tuple(int(c * .55) for c in floor)
    cs = Image.new("L", (W, H), 0)
    ImageDraw.Draw(cs).ellipse((x + im.width * .04, base - 9, x + im.width * 1.02 + 14, base + 13), fill=int(150 * soft))
    s2 = Image.new("RGBA", (W, H), ftone + (0,))
    s2.putalpha(cs.filter(ImageFilter.GaussianBlur(9)))
    lay.alpha_composite(s2)
    lay.alpha_composite(im, (x, y))
    e = El(lay, t_in, rise, dur=.55)
    e.cx, e.base = cx, base
    return e


# ---------- shots ----------
GOLD_BG = None


def shot_intro():
    cols = [FIELD[n][0] for n in ORDER]
    els = [text_el("Boxing Week", ht.script(124), (470, 470), "ms"),
           text_el("30% OFF*", ht.fit("30% OFF*", ht.serif, 270, 860), (470, 760), "ms"),
           tracked("REDKEN · BIOLAGE · MATRIX · GOLDWELL · DESIGNME", 25, "SemiBold", 470, 880, "m", .16),
           tracked("LIMITED TIME OFFER", 30, "SemiBold", 470, 1330, "m", .3)]

    def render(t, gold_grow=0.0):
        """Five pack-colour bands; at the hand-off the gold band grows to fill the frame."""
        f = np.empty((H, W, 3), np.float32)
        hb = H / 5
        top = hb + (H - hb) * gold_grow
        f[:int(top)] = GOLD_BG[:int(top)]
        for i in range(1, 5):
            y0 = int(top + (i - 1) * hb)
            if y0 < H:
                f[y0:min(H, int(y0 + hb))] = cols[i]
        a = max(0.0, 1 - gold_grow * 2.2)
        for e in els:
            comp(f, e, a, 0, -6 * t)
        return f
    return render


def shot_single(n):
    wall, floor = FIELD[n]
    bg = field(wall, floor)
    brand, name, sub = INFO[n]
    hpx = CM[n] * 46
    cx = 640
    prod = product_el(n, cx, hpx, wall, floor)
    left = 72
    els = [
        tracked("BOXING WEEK", 30, "SemiBold", left, 262, spacing=.34),
        text_el(brand, ht.fit(brand, ht.serif, 210, 800), (left - 6, 448), "ls", t_in=.08),
        text_el("30%", ht.serif(178), (left - 4, 1010), "ls", t_in=.30),
        tracked("OFF*", 40, "SemiBold", left + 2, 1068, spacing=.36, t_in=.38),
        text_el(name, ht.fit(name, lambda s: ht.sans(s, "SemiBold"), 34, cx - product(n, hpx).width / 2 - left - 44), (left, 1150), "ls", t_in=.50, rise=14),
        text_el(sub, ht.fit(sub, ht.script, 64, cx - product(n, hpx).width / 2 - left - 44), (left - 2, 1226), "ls", t_in=.58, rise=14),
    ]

    def render(t):
        f = bg.copy()
        z = 1 + .022 * ease(t / 2.6)                           # slow push on the product only
        if abs(z - 1) > 1e-3:
            hh, ww = prod.a.shape[:2]
            im = Image.fromarray(np.uint8(prod.a * 255), "RGBA").resize((round(ww * z), round(hh * z)), Image.BILINEAR)
            tmp = El.__new__(El)
            tmp.a = np.asarray(im, np.float32) / 255
            tmp.x = prod.cx - (prod.cx - prod.x) * z
            tmp.y = prod.base - (prod.base - prod.y) * z + 0
            comp(f, tmp, 1)
        else:
            comp(f, prod, 1)
        for e in els:
            p = ease_out((t - e.t_in) / e.dur)
            comp(f, e, p, 0, e.rise * (1 - p))
        return f
    return render


def shot_lineup():
    wall = (249, 248, 250)
    floor = (236, 234, 240)
    bg = field(wall, floor, horizon=1330)
    k = 29.0
    ws = [product(n, CM[n] * k).width for n in ORDER]
    gap = 16
    total = sum(ws) + gap * 4
    x0 = 470 - total / 2
    cols, prods = [], []
    x = x0
    for i, n in enumerate(ORDER):
        cx = x + ws[i] / 2
        c = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        cw = ws[i] + gap - 2
        ImageDraw.Draw(c).rectangle((cx - cw / 2, 560, cx + cw / 2, 1325), fill=FIELD[n][0] + (255,))
        ImageDraw.Draw(c).rectangle((cx - cw / 2, 1325, cx + cw / 2, 1398), fill=FIELD[n][1] + (255,))
        cols.append(El(c, .10 * i, 0))
        p = product_el(n, cx, CM[n] * k, FIELD[n][0], FIELD[n][1], base=1380, t_in=.25 + .12 * i, rise=40, soft=.8)
        prods.append(p)
        x += ws[i] + gap
    els = [text_el("Boxing Week", ht.script(110), (470, 330), "ms"),
           text_el("All five, 30% off*", ht.fit("All five, 30% off*", ht.serif, 112, 800), (470, 470), "ms", t_in=.12),
           tracked("LIMITED TIME OFFER · EXCLUSIONS APPLY", 22, "SemiBold", 470, 1440, "m", .2, t_in=.9)]

    def render(t):
        f = bg.copy()
        for c in cols:  # colour columns rise from the floor, staggered
            p = ease_out((t - c.t_in) / .6)
            if p <= 0:
                continue
            hh = c.a.shape[0]
            vis = int(hh * p)
            tmp = El.__new__(El)
            tmp.a, tmp.x, tmp.y = c.a[hh - vis:], c.x, c.y + hh - vis
            comp(f, tmp, 1)
        for p_ in prods:
            p = ease_out((t - p_.t_in) / p_.dur)
            comp(f, p_, p, 0, p_.rise * (1 - p))
        for e in els:
            p = ease_out((t - e.t_in) / e.dur)
            comp(f, e, p, 0, e.rise * (1 - p))
        return f
    return render


def shot_cta():
    wall = (250, 250, 251)
    bg = field(wall, (243, 242, 245), horizon=1700)
    cx = 470
    lg = ht.logo("black", .60)
    lim = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    lim.alpha_composite(lg, (round(cx - lg.width / 2), 400))
    stripe = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    sw, sy = 64, 1010
    for i, n in enumerate(ORDER):
        x = cx - sw * 2.5 + sw * i
        ImageDraw.Draw(stripe).rectangle((x, sy, x + sw - 6, sy + 10), fill=FIELD[n][1] + (255,))
    els = [El(lim, 0, 14),
           text_el("30% off*", ht.serif(96), (cx, 790), "ms", t_in=.15),
           text_el("Shop at chatters.ca", ht.fit("Shop at chatters.ca", ht.script, 118, 760), (cx, 940), "ms", t_in=.28),
           El(stripe, .4, 0),
           text_el("Chatters Lawson Heights", ht.sans(44, "Bold"), (cx, 1120), "ms", t_in=.5, rise=14),
           text_el("306-931-3010", ht.sans(44, "SemiBold"), (cx, 1185), "ms", t_in=.56, rise=14),
           text_el("Lawson Heights Mall, Saskatoon", ht.sans(32, "Medium"), (cx, 1245), "ms", t_in=.62, rise=14),
           text_el("Limited time offer. Exclusions apply.", ht.sans(28, "Medium"), (cx, 1380), "ms", t_in=.75, rise=10,
                   fill=(70, 70, 74))]

    def render(t):
        f = bg.copy()
        for e in els:
            p = ease_out((t - e.t_in) / e.dur)
            comp(f, e, p, 0, e.rise * (1 - p))
        return f
    return render


# ---------- timeline (seconds) ----------
INTRO = 5 * B                      # 3.03 s
SING = 4 * B                       # 2.42 s each
LINE = 5 * B
CTA_AT = INTRO + 5 * SING + LINE   # 18.18 s
END = CTA_AT + 7 * B               # 22.42 s
TR = .5                            # slide duration

GOLD_BG = field(*FIELD["redken"])
shots = [("intro", 0, INTRO, shot_intro())]
t = INTRO
for n in ORDER:
    shots.append((n, t, t + SING, shot_single(n)))
    t += SING
shots.append(("lineup", t, t + LINE, shot_lineup()))
shots.append(("cta", CTA_AT, END, shot_cta()))


def frame(T):
    for i, (name, a, b, r) in enumerate(shots):
        if a <= T < b or (i == len(shots) - 1 and T >= a):
            break
    lt = T - a
    if name == "intro":
        return r(lt)
    prev = shots[i - 1]
    if prev[0] == "intro":                     # gold band grows to fill, then Redken builds on it
        if lt < TR:
            g = ease(lt / TR)
            return prev[3](T - prev[1], g)
        return r(lt - TR + .05)
    if lt < TR:                                # colour field slides in from the right; old one parallaxes left
        e = ease(lt / TR)
        old = prev[3](T - prev[1])
        new = r(lt)
        if name == "cta":                      # last hand-off: clean field wipes up from below
            off = int(round(H * (1 - e)))
            out = np.empty_like(old)
            so = int(round(H * .25 * e))
            out[:off] = old[so:so + off] if so + off <= H else old[:off]
            out[off:] = new[:H - off]
            return out
        off = int(round(W * (1 - e)))
        so = int(round(W * .3 * e))
        out = np.empty_like(old)
        out[:, :off] = old[:, so:so + off]
        out[:, off:] = new[:, :W - off]
        # soft edge shadow on the incoming field (tinted, feathered)
        return out
    return r(lt)


GRAIN = [np.random.default_rng(i).normal(0, 1.8, (H, W, 1)).astype(np.float32) for i in range(6)]
PREV = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]
if PREV:
    for v in PREV:
        Image.fromarray(np.uint8(np.clip(frame(v), 0, 255))).save(f"{S}/v5_prev_{v:.2f}.png")
    sys.exit()

out = f"{D}/CHATTERS_bw_v5_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
N = round(END * FPS)
for i in range(N):
    arr = np.clip(frame(i / FPS) + GRAIN[i % 6], 0, 255).astype(np.uint8)
    ff.stdin.write(arr.tobytes())
ff.stdin.close()
ff.wait()
with open(f"{D}/onscreen.txt", "w") as fh:
    fh.write("\n".join(dict.fromkeys(ONSCREEN)) + "\n")
print(f"bw_v5: {N / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
