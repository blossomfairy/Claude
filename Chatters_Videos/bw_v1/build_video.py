"""Boxing Week 30% off reel, v1: "the website banner comes to life".
Recreates the chatters.ca Boxing Week homepage banners (peach-to-cream gradient, red #C92434 "30% OFF*",
"LIMITED TIME OFFER", red bottom strip with sparkles) as a vertical motion piece. One brand per beat, on the
143.55 bpm grid of Adobe Stock 429390565. Products: official chatters.ca packshots (scratchpad only), true
relative scale from real heights (cm). Regular sizes only (the 1 L sizes are not on sale). No prices, no end date.
usage: build_video.py OUT.mp4 [--range a:b] | build_video.py SHEET.jpg --frames a,b,c
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
CUT = f"{S}/bw/cut"
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 143.5547            # one beat of the track
N = round(42 * B * FPS)      # 42 beats = 17.55 s
CTA = 32                     # beat of the CTA cut (music downbeat aligned here by mux_stock.py)
TX = 540                     # v1.2: everything centred on the true frame centre
RED = (201, 36, 52)          # sampled from the banner strip and numerals (median of red pixels)
INK, GREY = (34, 30, 31), (96, 84, 80)
PEACH, CREAM = np.array([249, 226, 228.]), np.array([255, 249, 246.])  # blush edge, cream-white centre (v1.1: no beige)
STRIP_Y = 1510                # strip = 21 % of the frame
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "designme": 20.0}
ORDER = ["redken", "biolage", "matrix", "designme"]   # homepage banner order (4 brands sold at Lawson Heights)
ROW_PX, HERO_PX, ROW_BASE = 28.0, 32.0, 1490
_ASP = {n: Image.open(f"{CUT}/{n}.png").size for n in CM}
_rown, _rowa, _gap = ["biolage", "redken", "designme", "matrix"], [4, 1.5, -1.5, -4], 30
_rw = [CM[n] * ROW_PX * _ASP[n][0] / _ASP[n][1] for n in _rown]
_x = TX - (sum(_rw) + _gap * 4) / 2
ROW = {}
for n, w_, a_ in zip(_rown, _rw, _rowa):
    ROW[n] = (_x + w_ / 2, a_)
    _x += w_ + _gap
HERO = (270, 1490, 9)
INFO = {
    "redken": ("REDKEN", ["All Soft", "Shampoo"], "300 ml", ["for dry,", "brittle hair"]),
    "biolage": ("BIOLAGE", ["Color Last", "Shampoo"], "400 ml", ["for colour-", "treated hair"]),
    "matrix": ("MATRIX", ["Mega Sleek", "Shampoo"], "300 ml", ["smoothing, for", "frizzy hair"]),
    "designme": ("DESIGNME", ["Puff.Me", "Volumizing Mousse"], "250 ml", ["whip it up"]),
}
BEAT0 = {n: 8 + 6 * i for i, n in enumerate(ORDER)}   # brand beats: 8, 14, 20, 26


# ---------- easing ----------
def cl(x):
    return min(1.0, max(0.0, x))


def prog(b, b0, b1):
    return cl((b - b0) / (b1 - b0))


def eio(x):
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def eo(x):
    return 1 - (1 - x) ** 3


def ei(x):
    return x ** 3


def eback(x, s=1.15):
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def lerp(a, b, t):
    return a + (b - a) * t


# ---------- type ----------
def tracked(layer, x, y, text, fnt, fill, track=0, anchor="ms", glow=False):
    """Draw text with letter spacing; x is the centre (anchor ms) or left (ls)."""
    widths = [fnt.getlength(c) for c in text]
    tw = sum(widths) + track * (len(text) - 1)
    x0 = x - tw / 2 if anchor == "ms" else x
    if glow:  # soft WHITE glow behind dark ink (never dark smudges on the light plate)
        g = Image.new("RGBA", layer.size, (255, 255, 255, 0))
        d = ImageDraw.Draw(g)
        cx = x0
        for c, w in zip(text, widths):
            d.text((cx, y), c, font=fnt, fill=(255, 255, 255, 150), anchor="ls")
            cx += w + track
        layer.alpha_composite(g.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(layer)
    cx = x0
    for c, w in zip(text, widths):
        d.text((cx, y), c, font=fnt, fill=fill + (255,), anchor="ls")
        cx += w + track
    return tw


def text_layer(lines):
    """lines: list of (x, y, text, font, fill, track, anchor, glow). Returns a full-frame RGBA + bbox."""
    L = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    for ln in lines:
        tracked(L, *ln)
    return L


def fade_layer(frame, L, a, dy=0, dx=0):
    if a <= 0:
        return
    if a < 1:
        L = L.copy()
        L.putalpha(L.getchannel("A").point(lambda v: int(v * a)))
    frame.alpha_composite(L, (int(round(dx)), int(round(dy)))) if (dx or dy) else frame.alpha_composite(L)


# ---------- the 30% OFF* lockup (banner language) ----------
BW_, BH_ = 860, 400
F30 = ht.sans(372, "Bold")
FPC = ht.sans(206, "Bold")
FOFF = ht.sans(118, "Bold")
FAST = ht.sans(54, "Bold")


def part(draw_fn):
    L = Image.new("RGBA", (BW_, BH_), (255, 255, 255, 0))
    draw_fn(ImageDraw.Draw(L))
    return L


BASE = 352                                   # numeral baseline inside the lockup
w3, w0 = F30.getlength("3"), F30.getlength("0")
X3 = 40
P3 = part(lambda d: d.text((X3, BASE), "3", font=F30, fill=RED + (255,), anchor="ls"))
P0 = part(lambda d: d.text((X3 + w3 - 8, BASE), "0", font=F30, fill=RED + (255,), anchor="ls"))
COL = P0.getbbox()[2] + 30                  # clear space right of the "0": % and OFF* left-align here
XP = COL - FPC.getbbox("%", anchor="ls")[0]
PPC = part(lambda d: d.text((XP, 196), "%", font=FPC, fill=RED + (255,), anchor="ls"))
PPC_C = (XP + FPC.getlength("%") / 2, 120)
XO = COL - FOFF.getbbox("OFF", anchor="ls")[0]
POFF = part(lambda d: (d.text((XO, BASE), "OFF", font=FOFF, fill=RED + (255,), anchor="ls"),
                       d.text((XO + FOFF.getlength("OFF") + 2, BASE - 72), "*", font=FAST, fill=RED + (255,), anchor="ls")))
_bb = [P.getbbox() for P in (P3, P0, PPC, POFF)]
LOCK_CX = (min(q[0] for q in _bb) + max(q[2] for q in _bb)) / 2
assert POFF.getbbox()[0] - P0.getbbox()[2] >= 24 and max(q[2] for q in _bb) < BW_ - 10


def lockup(b):
    """Builds the lockup for beat b (intro build-up, then complete)."""
    L = Image.new("RGBA", (BW_, BH_), (255, 255, 255, 0))
    # digits rise out of a mask line at the baseline, one after the other (already mostly up on frame 0)
    for P, b0 in ((P3, -1.0), (P0, -0.8)):
        k = eo(prog(b, b0, b0 + 1.2))
        if k <= 0:
            continue
        off = int(round((1 - k) * 330))
        sub = P.crop((0, 0, BW_, BASE + 14 - off)) if off else P
        L.alpha_composite(sub, (0, off))
    # % drops in with a little overshoot on beat 1
    k = prog(b, 1.0, 2.2)
    if k > 0:
        s = eback(k, 1.4)
        P = PPC.rotate(-14 * (1 - eo(k)), resample=Image.BICUBIC, center=PPC_C)
        if s != 1:
            Ps = P.resize((max(1, round(BW_ * s)), max(1, round(BH_ * s))), Image.BICUBIC)
            P = Image.new("RGBA", (BW_, BH_), (255, 255, 255, 0))
            P.alpha_composite(Ps, (int(round(PPC_C[0] - PPC_C[0] * s)), int(round(PPC_C[1] - PPC_C[1] * s))))
        if k < .25:
            P.putalpha(P.getchannel("A").point(lambda v: int(v * k / .25)))
        L.alpha_composite(P)
    # OFF* slides up out of its own mask on beat 2
    k = eo(prog(b, 2.0, 3.0))
    if k > 0:
        off = int(round((1 - k) * 130))
        sub = POFF.crop((0, 0, BW_, BASE + 14 - off)) if off else POFF
        L.alpha_composite(sub, (0, off))
    return L


def place_lockup(frame, b, cx, cy, s):
    L = lockup(b)
    if s != 1:
        L = L.resize((round(BW_ * s), round(BH_ * s)), Image.LANCZOS)
    # while only "30" is built it sits centred on its own, then glides to make room for % and OFF*
    cx += (LOCK_CX - (P3.getbbox()[0] + P0.getbbox()[2]) / 2) * s * (1 - eio(prog(b, 0.9, 2.6)))
    frame.alpha_composite(L, (int(round(cx - LOCK_CX * s)), int(round(cy - BH_ / 2 * s))))


# ---------- background: banner gradient with slow-moving light ----------
QW, QH = W // 4, H // 4
yy, xx = np.mgrid[0:QH, 0:QW].astype(np.float32)
xx, yy = xx / QW, yy / QH * (H / W)
rng = np.random.default_rng(7)
GRAIN = [rng.normal(0, 1.1, (H, W, 1)).astype(np.float32) for _ in range(4)]


def background(t):
    cx, cy = .45 + .03 * math.sin(t * .35), .62 + .04 * math.sin(t * .27 + 1)
    g = np.exp(-(((xx - cx) / .62) ** 2 + ((yy - cy) / .78) ** 2))
    # two soft diagonal beams, like the banner's light streaks, drifting very slowly
    d = (xx * .8 + yy * .6)
    beam = .10 * np.exp(-((d - (.55 + .06 * t / 20)) / .07) ** 2) + .07 * np.exp(-((d - (1.05 + .05 * t / 20)) / .10) ** 2)
    k = np.clip(g * .92 + beam, 0, 1.15)[..., None]
    img = PEACH + (CREAM - PEACH) * k
    im = Image.fromarray(np.uint8(np.clip(img, 0, 255))).resize((W, H), Image.BICUBIC)
    return np.asarray(im, np.float32)


# ---------- products ----------
_cut = {}


def cutout(n):
    if n not in _cut:
        im = Image.open(f"{CUT}/{n}.png").convert("RGBA")
        a = im.getchannel("A").filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1))  # kill rembg rim
        im.putalpha(a)
        _cut[n] = im
    return _cut[n]


def put_bottle(shadows, front, n, x, base, pxcm, ang, alpha=1.0):
    """Base-centre at (x, base); ang in degrees, + = top leans right (like the banner's left bottle)."""
    if alpha <= 0:
        return
    im = cutout(n)
    h = CM[n] * pxcm
    im = im.resize((max(1, round(im.width * h / im.height)), max(1, round(h))), Image.LANCZOS)
    S2 = int(h * 2 + 40)
    pad = Image.new("RGBA", (S2, S2), (255, 255, 255, 0))
    pad.alpha_composite(im, (S2 // 2 - im.width // 2, S2 // 2 - im.height))
    rot = pad.rotate(-ang, resample=Image.BICUBIC, center=(S2 / 2, S2 / 2))
    if alpha < 1:
        rot.putalpha(rot.getchannel("A").point(lambda v: int(v * alpha)))
    ox, oy = int(round(x - S2 / 2)), int(round(base - S2 / 2))
    # soft warm drop shadow, feathered (banner style), offset down-right
    sm = rot.getchannel("A").resize((S2 // 4, S2 // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    sm = sm.resize((S2, S2), Image.BILINEAR).point(lambda v: int(v * .26))
    sh = Image.new("RGBA", (S2, S2), (150, 60, 72, 0))
    sh.putalpha(sm)
    shadows.alpha_composite(sh, (ox + 18, oy + 14))
    front.alpha_composite(rot, (ox, oy))


Image.Image.alpha_composite_orig = Image.Image.alpha_composite


def _ac(self, im, dest=(0, 0), source=(0, 0)):
    if dest != (0, 0) and (dest[0] < 0 or dest[1] < 0 or dest[0] + im.width > self.width or dest[1] + im.height > self.height):
        x, y = dest
        l, t = max(0, -x), max(0, -y)
        r, b = min(im.width, self.width - x), min(im.height, self.height - y)
        if r > l and b > t:
            Image.Image.alpha_composite_orig(self, im.crop((l, t, r, b)), (x + l, y + t))
        return
    Image.Image.alpha_composite_orig(self, im, dest, source)


Image.Image.alpha_composite = _ac


def bottle_states(b):
    """Returns list of (name, x, base, pxcm, ang, alpha) for beat b."""
    out = []
    for n in ORDER:
        rx, ra = ROW[n]
        k0 = BEAT0[n]
        if n == "redken":
            # intro row -> hero (continuous move), then sinks behind the strip at beat 14
            if b < 7.6:
                rise = eo(prog(b, -0.6, 1.4))
                st = (rx, ROW_BASE + (1 - rise) * 60, ROW_PX, ra)
            else:
                k = eio(prog(b, 7.6, 9.2))
                st = (lerp(rx, HX[n], k), lerp(ROW_BASE, HERO[1], k), lerp(ROW_PX, HERO_PX, k), lerp(ra, HERO[2], k))
        elif n == "designme":
            if b < 7.4:
                rise = eo(prog(b, -0.3, 1.7))
                st = (rx, ROW_BASE + (1 - rise) * 60, ROW_PX, ra)
            elif b < k0 - 0.2:
                k = ei(prog(b, 7.4, 8.4))
                st = (rx, ROW_BASE + k * 700, ROW_PX, ra + 4 * k)
            elif b < CTA - 0.4:
                k = eback(prog(b, k0 - 0.2, k0 + 1.3), 1.0)
                st = (lerp(-340, HX[n], k), HERO[1], HERO_PX, lerp(26, HERO[2], k))
            else:
                k = eio(prog(b, CTA - 0.4, CTA + 1.2))
                st = (lerp(HX[n], rx, k), lerp(HERO[1], ROW_BASE, k), lerp(HERO_PX, ROW_PX, k), lerp(HERO[2], ra, k))
        else:
            i = ORDER.index(n)
            if b < 7.4:
                rise = eo(prog(b, -0.6 + .3 * i, 1.4 + .3 * i))
                st = (rx, ROW_BASE + (1 - rise) * 60, ROW_PX, ra)
            elif b < k0 - 0.2:
                k = ei(prog(b, 7.4 + .12 * i, 8.4 + .12 * i))
                st = (rx, ROW_BASE + k * 700, ROW_PX, ra + 4 * k)
            elif b < k0 + 5.4:
                k = eback(prog(b, k0 - 0.2, k0 + 1.3), 1.0)
                st = (lerp(-340, HX[n], k), HERO[1], HERO_PX, lerp(26, HERO[2], k))
            elif b < CTA - 0.2:
                k = ei(prog(b, k0 + 5.4, k0 + 6.4))
                st = (HX[n] - 30 * k, HERO[1] + k * 760, HERO_PX, HERO[2] + 5 * k)
            else:  # rise back into the family row for the CTA
                j = [m for m in ORDER if m != "designme"].index(n)
                k = eo(prog(b, CTA + .1 + .3 * j, CTA + 1.6 + .3 * j))
                st = (rx, ROW_BASE + (1 - k) * 700, ROW_PX, ra + 4 * (1 - k))
        if n == "redken" and b >= 13.4:
            k = ei(prog(b, 13.4, 14.4))
            if b < CTA - 0.2:
                st = (HX[n] - 30 * k, HERO[1] + k * 760, HERO_PX, HERO[2] + 5 * k)
            else:
                k = eo(prog(b, CTA + .1, CTA + 1.6))
                st = (ROW["redken"][0], ROW_BASE + (1 - k) * 700, ROW_PX, 4 * (1 - k))
        x, base, px, ang = st
        # idle life while a bottle is the hero: very small breathing tilt
        if base < 1560 and px > 30:
            ang += .5 * math.sin(b * B * 2.1 + ORDER.index(n))
            base += 3 * math.sin(b * B * 1.6 + ORDER.index(n))
        if base < STRIP_Y + 40 * px + 900 and x > -400:
            out.append((n, x, base, px, ang))
    return out


# ---------- sparkles (the banner's ✦) ----------
def sparkle(r):
    S4 = int(r * 2 + 4) * 4
    L = Image.new("L", (S4, S4), 0)
    t = np.linspace(0, 2 * np.pi, 160)
    pts = [(S4 / 2 + r * 4 * math.cos(a) ** 3, S4 / 2 + r * 4 * math.sin(a) ** 3) for a in t]
    ImageDraw.Draw(L).polygon(pts, fill=255)
    return L.resize((S4 // 4, S4 // 4), Image.LANCZOS)


def put_sparkle(frame, x, y, r, a=1.0):
    m = sparkle(r).point(lambda v: int(v * a))
    s = Image.new("RGBA", m.size, (255, 250, 240, 0))
    s.putalpha(m)
    frame.alpha_composite(s, (int(x - m.width / 2), int(y - m.height / 2)))


# ---------- static layers ----------
F_BRAND = ht.sans(64, "SemiBold")
F_LTO = ht.sans(50, "Bold")
F_STRIP = ht.sans(40, "Bold")
F_SMALL = ht.sans(28, "Medium")
F_SIZE = ht.sans(32, "Medium")

L_LTO = text_layer([(TX, 752, "LIMITED TIME OFFER", F_LTO, RED, 3, "ms", False)])
L_BOX = text_layer([(TX, 292, "BOXING WEEK", ht.serif(76), INK, 10, "ms", True)])
STRIP_A = text_layer([(TX, 1562, "SHOP AT CHATTERS.CA", F_STRIP, (255, 255, 255), 4, "ms", False),
                      (TX, 1604, "*Exclusions apply", F_SMALL, (255, 238, 230), 1, "ms", False)])
STRIP_B = text_layer([(TX, 1562, "LIMITED TIME OFFER", F_STRIP, (255, 255, 255), 4, "ms", False),
                      (TX, 1604, "*Exclusions apply", F_SMALL, (255, 238, 230), 1, "ms", False)])
SA_HALF = F_STRIP.getlength("SHOP AT CHATTERS.CA") / 2 + 4 * 9 + 44
SB_HALF = F_STRIP.getlength("LIMITED TIME OFFER") / 2 + 4 * 8 + 44

BRAND_L, COL_L = {}, {}
HX = {}


def ink_x(L):
    bb = L.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
    return (bb[0], bb[2]) if bb else None


def column(n, X):
    brand, name, size, sub = INFO[n]
    lines = []
    fn = ht.fit(name[0], ht.serif, 64, 355)
    lines.append([(X, 960, name[0], fn, INK, 0, "ls", True)])
    lines.append([(X, 960 + fn.size + 6, name[1], ht.fit(name[1], ht.serif, min(fn.size, 52), 355), INK, 0, "ls", True)])
    y = 960 + fn.size + 6 + 56
    lines.append([(X, y, size, F_SIZE, GREY, 2, "ls", True)])
    fs = ht.script(70)
    for i, s_ in enumerate(sub):
        lines.append([(X - 4, y + 104 + i * 66, s_, fs, RED, 0, "ls", False)])
    return [text_layer(l) for l in lines]


# centre the row on x=540 by its rendered ink bounds (lean + differing widths make the box-maths off by ~13 px)
_f = Image.new("RGBA", (W, H), (255, 255, 255, 0))
for n, (rx, ra) in ROW.items():
    put_bottle(_f.copy(), _f, n, rx, ROW_BASE, ROW_PX, ra)
_l, _r = ink_x(_f)
_dx = TX - (_l + _r) / 2
ROW = {n: (rx + _dx, ra) for n, (rx, ra) in ROW.items()}

for n in INFO:
    BRAND_L[n] = text_layer([(TX, 292, INFO[n][0], F_BRAND, INK, 12, "ms", True)])
    # centre the bottle + text pair as ONE group on x=540 (ink bounds, glow excluded)
    _f = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    put_bottle(_f.copy(), _f, n, HERO[0], HERO[1], HERO_PX, HERO[2])
    bl, br = ink_x(_f)
    cols = [ink_x(L) for L in column(n, 545)]
    cl_, cr_ = min(c[0] for c in cols), max(c[1] for c in cols)
    dx = round(TX - (min(bl, cl_) + max(br, cr_)) / 2)
    HX[n] = HERO[0] + dx
    COL_L[n] = column(n, 545 + dx)

LOGO = ht.logo("black", 0.38)
L_LOGO = Image.new("RGBA", (W, H), (255, 255, 255, 0))
g = Image.new("RGBA", (W, H), (255, 255, 255, 0))
g.paste((255, 255, 255, 150), (TX - LOGO.width // 2, 236), LOGO)
L_LOGO.alpha_composite(g.filter(ImageFilter.GaussianBlur(8)))
L_LOGO.alpha_composite(LOGO, (TX - LOGO.width // 2, 236))
CTA_L = [text_layer([(TX, 706, "Shop at chatters.ca", ht.sans(62, "Bold"), INK, 0, "ms", True)]),
         text_layer([(TX, 770, "Chatters Lawson Heights · 306-931-3010", ht.fit("Chatters Lawson Heights · 306-931-3010",
                      lambda s: ht.sans(s, "SemiBold"), 37, 790), INK, 0, "ms", True)]),
         text_layer([(TX, 824, "Lawson Heights Mall, Saskatoon", ht.serif(38), GREY, 0, "ms", True)])]


_g = np.linspace(0, 1, H - STRIP_Y)[:, None, None]
_sa = np.array(RED, np.float32) * (1 - .10 * _g) * np.ones((1, W, 1))
STRIP = Image.fromarray(np.uint8(_sa)).convert("RGBA")
_lw = ht.logo("white", 0.30)
STRIP.alpha_composite(_lw, (TX - _lw.width // 2, 1700 - STRIP_Y))


# ---------- frame ----------
def render(fi):
    t = fi / FPS
    b = t / B
    bg = background(t)
    frame = Image.fromarray(np.uint8(np.clip(bg, 0, 255))).convert("RGBA")

    # --- headline slot: BOXING WEEK -> brand names
    a_box = 1 - prog(b, 7.65, 8.05)
    fade_layer(frame, L_BOX, a_box, dy=-28 * eo(1 - a_box))
    for n in ORDER:
        k0 = BEAT0[n]
        end = (k0 + 5.65) if n != "designme" else CTA - 0.35
        ki = eo(prog(b, k0 - 0.15, k0 + .45))
        a = ki * (1 - prog(b, end, end + .4))
        if a > 0:
            fade_layer(frame, BRAND_L[n], a, dy=22 * (1 - ki) - 28 * eo(prog(b, end, end + .4)))

    # --- lockup: built in the intro, small accent on every brand downbeat, shrinks up for the CTA
    kc = eio(prog(b, CTA - 0.5, CTA + 0.9))
    pulse = 0
    for k0 in list(BEAT0.values())[1:]:
        x = b - k0
        if 0 <= x < 1.5:
            pulse = max(pulse, math.sin(math.pi * x / 1.5) * .025)
    s = lerp(1.0, 0.74, kc) + pulse
    place_lockup(frame, b, TX, lerp(522, 478, kc), s)

    a = eo(prog(b, 3.0, 4.0)) * (1 - prog(b, CTA - 0.6, CTA - 0.1))
    if a > 0:
        fade_layer(frame, L_LTO, a, dy=22 * (1 - a) if b < 5 else -10 * (1 - a))

    # --- products (shadows on the plate, bottles, then the strip in FRONT so bottles sink behind it)
    shadows = Image.new("RGBA", (W, H), (150, 60, 72, 0))
    front = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    for n, x, base, px, ang in bottle_states(b):
        put_bottle(shadows, front, n, x, base, px, ang)
    frame.alpha_composite(shadows)
    frame.alpha_composite(front)

    # --- product column
    for n in ORDER:
        k0 = BEAT0[n]
        end = (k0 + 5.3) if n != "designme" else CTA - 0.6
        aout = 1 - prog(b, end, end + .45)
        for i, L in enumerate(COL_L[n]):
            k = eo(prog(b, k0 + .1 + .2 * i, k0 + 1.1 + .2 * i))
            a = k * aout
            if a > 0:
                fade_layer(frame, L, a, dy=30 * (1 - k) - 14 * (1 - aout))

    # --- red strip (front)
    d = ImageDraw.Draw(frame)
    frame.alpha_composite(STRIP, (0, STRIP_Y))
    ka = 1 - prog(b, CTA - 0.3, CTA + 0.15)
    kb = prog(b, CTA - 0.05, CTA + 0.45)
    fade_layer(frame, STRIP_A, ka)
    fade_layer(frame, STRIP_B, kb)
    half = SA_HALF if ka >= kb else SB_HALF
    for j, sx in enumerate((TX - half, TX + half)):
        tw = .82 + .18 * math.sin(t * 3.1)  # both sides twinkle together (symmetric bounds)
        put_sparkle(frame, sx, 1549, 17 * tw, max(ka, kb) * .95)
        put_sparkle(frame, sx + (22 if j else -22), 1528, 7 * (1.8 - tw), max(ka, kb) * .8)

    # --- CTA
    fade_layer(frame, L_LOGO, eo(prog(b, CTA - .15, CTA + .55)), dy=22 * (1 - eo(prog(b, CTA - .15, CTA + .55))))
    for i, L in enumerate(CTA_L):
        k = eo(prog(b, CTA + .7 + .35 * i, CTA + 1.7 + .35 * i))
        fade_layer(frame, L, k, dy=26 * (1 - k))

    # --- slow camera push over the whole reel (anchored on the content centre)
    z = 1 + .03 * eio(min(1, t / (N / FPS)))
    if z > 1.0005:
        cw, ch = W / z, H / z
        ax, ay = TX, 900
        l, tp = ax - ax / z, ay - ay / z
        frame = frame.transform((W, H), Image.EXTENT, (l, tp, l + cw, tp + ch), Image.BICUBIC)
    arr = np.asarray(frame.convert("RGB"), np.float32) + GRAIN[fi % 4]
    return np.uint8(np.clip(arr, 0, 255))


def main():
    out = sys.argv[1]
    if "--frames" in sys.argv:
        fr = [int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
        ims = [Image.fromarray(render(f)).resize((360, 640), Image.LANCZOS) for f in fr]
        cols = 6
        sheet = Image.new("RGB", (360 * cols, 640 * math.ceil(len(ims) / cols)), (0, 0, 0))
        for i, im in enumerate(ims):
            ImageDraw.Draw(im).text((8, 8), f"{fr[i] / FPS:.2f}s", fill=(0, 0, 0))
            sheet.paste(im, ((i % cols) * 360, (i // cols) * 640))
        sheet.save(out, quality=88)
        return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    a, b = (int(x) for x in sys.argv[sys.argv.index("--range") + 1].split(":")) if "--range" in sys.argv else (0, N)
    for fi in range(a, b):
        p.stdin.write(render(fi).tobytes())
    p.stdin.close()
    p.wait()
    print(f"{out}: {N} frames, CTA at {CTA * B:.3f}s")


if __name__ == "__main__":
    main()
