"""Boxing Week 30% off reel, v5 "colour-block editorial".
Each product on its own full-frame colour field sampled from its pack (wall + deeper floor tone), magazine layout in
the house serif/script, colour fields slide between shots, a grouped line-up reunites them, CTA on a clean light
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
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "designme": 20.0}
# wall / floor colours sampled from each pack, lifted to light editorial tones (Redken kept golden, never brown)
FIELD = {
    "redken": ((248, 226, 166), (238, 202, 118)),
    "biolage": ((252, 251, 251), (247, 170, 203)),
    "matrix": ((251, 168, 82), (241, 136, 50)),
    "designme": ((246, 182, 210), (236, 156, 193)),
}
INFO = {
    "redken": ("Redken", "All Soft Shampoo", "for dry, brittle hair"),
    "biolage": ("Biolage", "Color Last Shampoo", "for colour-treated hair"),
    "matrix": ("Matrix", "Mega Sleek Shampoo", "smoothing, for frizzy hair"),
    "designme": ("DesignMe", "Puff.Me Volumizing Mousse", "whip it up"),
}
ORDER = ["redken", "biolage", "matrix", "designme"]   # four brands sold at Lawson Heights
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
    return centre_ink(El(img, t_in, rise), xy[0]) if anchor[0] == "m" else El(img, t_in, rise)


def centre_ink(e, cx):
    """Optical centring: put the visible ink (not the advance box) on cx."""
    c = np.where((e.a[..., 3] > .5).any(0))[0]
    e.x += round(cx - (e.x + (c.min() + c.max()) / 2))
    return e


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
    return centre_ink(El(img, t_in), x) if anchor == "m" else El(img, t_in)


def ink_x(els):
    xs = []
    for e in els:
        c = np.where((e.a[..., 3] > .5).any(0))[0]
        xs += [e.x + c.min(), e.x + c.max()]
    return min(xs), max(xs)


NO_EL = False                      # measuring: render the bare set


def comp(dst, el, a, dx=0.0, dy=0.0):
    if a <= 0 or NO_EL:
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
LIFT_G = float(os.environ.get("LIFT_G", ".93"))   # Redken exposure lift (1.0 = untouched packshot)
LIFT_S = float(os.environ.get("LIFT_S", "1.04"))


def product(n, h):
    im = Image.open(f"{S}/cut/{n}.png").convert("RGBA")
    if n == "redken" and LIFT_G != 1.0:  # gentle exposure lift so the gold pack reads golden, not brown, on the gold field
        a_ = np.asarray(im, np.float32)
        rgb = 255 * (a_[..., :3] / 255) ** LIFT_G
        lum = rgb.mean(2, keepdims=True)
        a_[..., :3] = np.clip(lum + (rgb - lum) * LIFT_S, 0, 255)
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
MIN_PX = 28                        # phone legibility floor for every line of text


def fitmin(text, maker, size, max_w):
    f = ht.fit(text, maker, size, max_w)
    assert f.size >= MIN_PX, (text, f.size)
    return f


HOOK_K = 32.0                      # px per cm in the hook; columns sized to each pack


def hook_columns():
    ws = [product(n, CM[n] * HOOK_K).width + 12 for n in ORDER]
    pad = (W - sum(ws)) / len(ws)        # full-width columns, equal padding -> packs evenly spaced, centred on 540
    xs, x = [], 0.0
    for w in ws:
        xs.append((x, x + w + pad))
        x += w + pad
    xs[-1] = (xs[-1][0], W)
    return xs


def shot_intro():
    """Editorial cover: four pack-colour columns (wall + floor), one pack standing in each, big offer above."""
    xs = hook_columns()
    cols = []
    for i, n in enumerate(ORDER):
        x0, x1 = xs[i]
        cols.append((round(x0), round(x1), field(*FIELD[n])))
    top_bg = field((243, 243, 246), (243, 243, 246))
    packs = [product_el(n, (xs[i][0] + xs[i][1]) / 2, CM[n] * HOOK_K, FIELD[n][0], FIELD[n][1], soft=.8)
             for i, n in enumerate(ORDER)]
    els = [text_el("Boxing Week", ht.script(128), (540, 290), "ms"),
           text_el("30% OFF*", fitmin("30% OFF*", ht.serif, 260, 840), (540, 530), "ms"),
           tracked("LIMITED TIME OFFER", 30, "SemiBold", 540, 625, "m", .3)]
    CTOP = 690

    def render(t, g=0.0):
        """g: hand-off progress; the gold Redken column widens and rises to fill the frame."""
        f = top_bg.copy()
        top = int(CTOP * (1 - g))
        x1g = round(cols[0][1] + (W - cols[0][1]) * g)
        sh = x1g - cols[0][1]
        f[top:, :x1g] = GOLD_BG[top:, :x1g]
        for x0, x1, bgc in cols[1:]:
            a, b = x0 + sh, min(W, x1 + sh)
            if a < W:
                f[CTOP:, a:b] = bgc[CTOP:, x0:x0 + b - a]
        a = max(0.0, 1 - g * 2.5)
        for i, p in enumerate(packs):
            comp(f, p, a, sh if i else 0, 0)
        for e in els:
            comp(f, e, a, 0, -5 * t)
        return f
    return render


def shot_single(n, fade_in=False):
    wall, floor = FIELD[n]
    bg = field(wall, floor)
    brand, name, sub = INFO[n]
    mf = ht.fit(brand, ht.serif, 200, 800)
    mast = text_el(brand, mf, (540, 420), "ms", t_in=.08)
    mast_bottom = mast.y + mast.a.shape[0]                    # includes descenders (g) and glow
    hpx = min(CM[n] * 44, BASE - (mast_bottom + 60))          # clear space between masthead and cap
    pw = product(n, hpx).width
    col = [text_el("30%", ht.serif(178), (0, 1000), "ls", t_in=.30),
           tracked("OFF*", 46, "SemiBold", 6, 1064, spacing=.32, t_in=.38),
           text_el(name, fitmin(name, lambda s: ht.sans(s, "SemiBold"), 36, 400), (4, 1150), "ls", t_in=.50, rise=14),
           text_el(sub, fitmin(sub, ht.script, 66, 400), (2, 1228), "ls", t_in=.58, rise=14)]
    tx0, tx1 = ink_x(col)
    gap = 60
    L = 540 - (tx1 - tx0 + gap + pw) / 2                      # text column + pack balanced as one group on 540
    for e in col:
        e.x += round(L - tx0)
    cx = L + (tx1 - tx0) + gap + pw / 2
    prod = product_el(n, cx, hpx, wall, floor)
    els = [tracked("BOXING WEEK", 30, "SemiBold", 540, 236, "m", .34), mast] + col

    def render(t):
        f = bg.copy()
        pa = ease_out(t / .4) if fade_in else 1.0
        z = 1 + .022 * ease(t / 2.6)                           # slow push on the product only
        hh, ww = prod.a.shape[:2]
        im = Image.fromarray(np.uint8(prod.a * 255), "RGBA").resize((round(ww * z), round(hh * z)), Image.BILINEAR)
        tmp = El.__new__(El)
        tmp.a = np.asarray(im, np.float32) / 255
        tmp.x = prod.cx - (prod.cx - prod.x) * z
        tmp.y = prod.base - (prod.base - prod.y) * z
        comp(f, tmp, pa, 0, 16 * (1 - pa))
        for e in els:
            p = ease_out((t - e.t_in) / e.dur)
            comp(f, e, p, 0, e.rise * (1 - p))
        return f
    return render


def shot_lineup():
    """Reunion: the four packs grouped in two rows on one pale lilac-white set (not the hook's columns)."""
    wall, floor = (247, 245, 250), (232, 228, 238)
    bg = field(wall, floor, horizon=1190)
    k = 34.0
    front = ["redken", "matrix", "designme"]
    back = ["biolage"]
    fw = {n: product(n, CM[n] * k).width for n in front}
    gap = 34
    total = sum(fw.values()) + gap * 2
    x = 540 - total / 2
    fx = {}
    for n in front:
        fx[n] = x + fw[n] / 2
        x += fw[n] + gap
    bx = {"biolage": (fx["redken"] + fx["matrix"]) / 2 + 8}
    items = []
    for i, n in enumerate(back):   # back row: a touch smaller, higher on the floor
        items.append(product_el(n, bx[n], CM[n] * k * .9, wall, floor, base=1250, t_in=.15 + .14 * i, rise=36, soft=.7))
    for i, n in enumerate(front):
        items.append(product_el(n, fx[n], CM[n] * k, wall, floor, base=1355, t_in=.30 + .12 * i, rise=40, soft=.85))
    sw = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    for i, n in enumerate(ORDER):
        x0 = 540 - (len(ORDER) * 46 - 6) / 2 + 46 * i
        ImageDraw.Draw(sw).rectangle((x0, 520, x0 + 40, 530), fill=FIELD[n][1] + (255,))
    els = [text_el("Boxing Week", ht.script(110), (540, 300), "ms"),
           text_el("All four, 30% off*", fitmin("All four, 30% off*", ht.serif, 116, 820), (540, 450), "ms", t_in=.12),
           El(sw, .25, 0),
           tracked("LIMITED TIME OFFER · EXCLUSIONS APPLY", 28, "SemiBold", 540, 1440, "m", .14, t_in=.9)]

    def render(t):
        f = bg.copy()
        for p_ in items:
            p = ease_out((t - p_.t_in) / p_.dur)
            comp(f, p_, p, 0, p_.rise * (1 - p))
        for e in els:
            p = ease_out((t - e.t_in) / e.dur)
            comp(f, e, p, 0, e.rise * (1 - p))
        return f
    return render


def shot_cta():
    wall, floor = (250, 250, 251), (238, 237, 241)
    bg = field(wall, floor, horizon=1330)
    cx = 540
    lg = ht.logo("black", .56)
    lim = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    lim.alpha_composite(lg, (round(cx - lg.width / 2), 250))
    k = 17.0
    ws = [product(n, CM[n] * k).width for n in ORDER]
    gap = 26
    x = cx - (sum(ws) + gap * (len(ORDER) - 1)) / 2
    packs = []
    for i, n in enumerate(ORDER):
        packs.append(product_el(n, x + ws[i] / 2, CM[n] * k, wall, floor, base=1430, t_in=.35 + .07 * i, rise=20, soft=.7))
        x += ws[i] + gap
    els = [El(lim, 0, 14),
           text_el("30% off*", fitmin("30% off*", ht.serif, 230, 800), (cx, 600), "ms", t_in=.10),
           text_el("Shop at chatters.ca", fitmin("Shop at chatters.ca", ht.script, 112, 760), (cx, 740), "ms", t_in=.22),
           text_el("Chatters Lawson Heights", ht.sans(44, "Bold"), (cx, 850), "ms", t_in=.5, rise=14),
           text_el("306-931-3010", ht.sans(44, "SemiBold"), (cx, 912), "ms", t_in=.56, rise=14),
           text_el("Lawson Heights Mall, Saskatoon", ht.sans(32, "Medium"), (cx, 968), "ms", t_in=.62, rise=14),
           text_el("Limited time offer. Exclusions apply.", ht.sans(28, "Medium"), (cx, 1026), "ms", t_in=.7, rise=10,
                   fill=(60, 60, 64))]

    def render(t):
        f = bg.copy()
        for e in els + packs:
            p = ease_out((t - e.t_in) / e.dur)
            comp(f, e, p, 0, e.rise * (1 - p))
        return f
    return render


# ---------- timeline (seconds) ----------
INTRO = 5 * B                      # 3.03 s
SING = 4 * B                       # 2.42 s each
LINE = 5 * B
CTA_AT = INTRO + len(ORDER) * SING + LINE   # 15.76 s
END = CTA_AT + 7 * B                        # 20.0 s
TR = .5                            # slide duration

GOLD_BG = field(*FIELD["redken"])
shots = [("intro", 0, INTRO, shot_intro())]
t = INTRO
for n in ORDER:
    shots.append((n, t, t + SING, shot_single(n, fade_in=(n == "redken"))))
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
        return r(lt - TR)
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
if os.environ.get("MEASURE"):      # ink bounds on settled rendered stills: pixels differing from the bare set by > 40
    for name, a, b, r in shots:
        T = b - .1
        full = frame(T)
        NO_EL = True
        bare = frame(T)
        NO_EL = False
        cols = np.where((np.abs(full - bare).max(2) > 40).any(0))[0]
        print(f"{name:9s} t={T:5.2f}  ink x {cols.min():4d}-{cols.max():4d}  margins L {cols.min():4d} R {W - 1 - cols.max():4d}"
              f"  diff {abs(cols.min() - (W - 1 - cols.max())):3d}")
        Image.fromarray(np.uint8(np.clip(full, 0, 255))).save(f"{S}/v5_meas_{name}.png")
    sys.exit()
if PREV:
    for v in PREV:
        Image.fromarray(np.uint8(np.clip(frame(v), 0, 255))).save(f"{S}/v5_prev_{v:.2f}.png")
    sys.exit()

N = round(END * FPS)
SEG = os.environ.get("SEG")                    # "f0:f1" renders one segment (parallel renders, concat -c copy)
f0, f1 = (int(v) for v in SEG.split(":")) if SEG else (0, N)
out = f"{S}/v5_seg_{f0}.mp4" if SEG else f"{D}/CHATTERS_bw_v5_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
for i in range(f0, f1):
    arr = np.clip(frame(i / FPS) + GRAIN[i % 6], 0, 255).astype(np.uint8)
    ff.stdin.write(arr.tobytes())
ff.stdin.close()
ff.wait()
with open(f"{D}/onscreen.txt", "w") as fh:
    fh.write("\n".join(dict.fromkeys(ONSCREEN)) + "\n")
print(f"bw_v5: frames {f0}-{f1} of {N} ({N / FPS:.2f}s), CTA at {CTA_AT:.2f}s -> {out}")
