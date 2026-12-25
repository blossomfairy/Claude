"""Boxing Week 30% off reel, v3: stop-motion on a blush-pink seamless paper sweep.
Facts (chatters.ca homepage, checked 2026-12-24): Redken, Biolage, Matrix, Goldwell, DesignMe banners "30% OFF*",
"LIMITED TIME OFFER", footer "*Exclusions apply"; regular sizes only (1 L not discounted, none shown); no prices, no date.
Set: procedural paper sweep (no stock). Animation on twos (15 poses/s), every landing on the 145 bpm grid of
Adobe Stock 1536842257. usage: python3 build_video.py [OUT.mp4] [--stills t1,t2,...]
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
CUT = f"{S}/bw/cut"
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 145                     # track tempo: 32 beats = 13.24 s loop
TX = 459                         # centre of the usable width (right 15 % kept clear)
INK = (112, 18, 36)              # wine ink for type
RED = (200, 39, 54)              # chatters.ca banner red, sampled
SHADOW = (96, 34, 46)            # shadows are a deep rose, never grey, on pink paper
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "goldwell": 19.5, "designme": 20.0}
ORDER = ["redken", "biolage", "matrix", "goldwell", "designme"]
LINES = {
    "redken": ("Redken All Soft", "for dry, brittle hair"),
    "biolage": ("Biolage Color Last", "for colour-treated hair"),
    "matrix": ("Matrix Mega Sleek", "smoothing, for frizzy hair"),
    "goldwell": ("Goldwell Color Brilliance", "for fine to medium hair"),
    "designme": ("DesignMe Puff.Me", "whip it up"),
}
# sticker spot on each pack (fraction of width, height) over small print only, and its tilt (deg)
SPOT = {"redken": (.54, .83, -11), "biolage": (.50, .79, 9), "matrix": (.50, .83, -8),
        "goldwell": (.48, .80, 12), "designme": (.52, .80, -10)}

F = lambda t: round(t * FPS)  # noqa: E731
BEAT = lambda k: F(k * B)      # noqa: E731
HOOK, PROD0, LINE0, CTA, END = 0, 8, 28, 36, 46   # in beats
NF = BEAT(END)


def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def plate(cove, spread, seed):
    """Seamless paper sweep: wall falls off toward the top, bright cove, floor rolls off to the front."""
    y = np.arange(H, dtype=np.float32)[:, None]
    x = np.arange(W, dtype=np.float32)[None, :]
    wall_top, wall, cv, floor = (np.array(c, np.float32) for c in
                                 ((222, 156, 158), (238, 186, 185), (249, 215, 210), (243, 201, 198)))
    t1 = smooth(0, cove - spread, y)[..., None]
    col = np.broadcast_to(wall_top + (wall - wall_top) * t1, (H, W, 3)).copy()
    col = col + (cv - col) * smooth(cove - spread, cove, y)[..., None]
    col = col + (floor - col) * smooth(cove, cove + spread * 2.2, y)[..., None]
    # soft key from upper left + gentle vignette
    r = np.sqrt(((x - 300) / 900) ** 2 + ((y - cove * .8) / 1300) ** 2)
    col *= (1.05 - .09 * np.clip(r, 0, 1.4))[..., None]
    rng = np.random.default_rng(seed)
    mott = Image.fromarray(np.uint8(128 + rng.normal(0, 30, (H // 40, W // 40)))).resize((W, H), Image.BICUBIC)
    col *= (1 + (np.asarray(mott, np.float32)[..., None] - 128) / 128 * .012)
    grain = np.asarray(Image.fromarray(np.uint8(np.clip(128 + rng.normal(0, 22, (H, W)), 0, 255)))
                       .filter(ImageFilter.GaussianBlur(.6)), np.float32)[..., None] - 128
    col += grain * .09
    return np.clip(col, 0, 255)


PLATE_CLOSE = plate(1230, 260, 1)
PLATE_WIDE = plate(1040, 200, 2)
_cuts = {}
_txt = {}


def cut(n, h):
    key = (n, h)
    if key not in _cuts:
        im = Image.open(f"{CUT}/{n}.png").convert("RGBA")
        im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
        a = np.asarray(im, np.float32)
        # pink bounce from the paper, stronger toward the base; light falloff on the right edge
        yy = np.linspace(0, 1, im.height)[:, None, None]
        xx = np.linspace(0, 1, im.width)[None, :, None]
        bounce = .04 + .10 * yy ** 2
        a[..., :3] = a[..., :3] * (1 - bounce) + a[..., :3] * np.array([1.0, .80, .82]) * bounce
        a[..., :3] *= 1 - .07 * smooth(.6, 1, xx)
        _cuts[key] = Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")
    return _cuts[key]


def blob(w, h, blur, alpha, center=(0, 0)):
    pad = int(blur * 3 + 2)
    x0, y0 = int(center[0] - w / 2 - pad), int(center[1] - h / 2 - pad)
    lay = Image.new("L", (int(w + 2 * pad + 2), int(h + 2 * pad + 2)), 0)
    lx, ly = center[0] - x0, center[1] - y0
    ImageDraw.Draw(lay).ellipse((lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2), fill=int(alpha))
    return lay.filter(ImageFilter.GaussianBlur(blur)), (x0, y0)


def multiply_shadow(arr, mask_xy, colour=SHADOW):
    mask, (x, y) = mask_xy
    m = np.asarray(mask, np.float32)[..., None] / 255
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + mask.width), min(H, y + mask.height)
    if x1 <= x0 or y1 <= y0:
        return
    c = np.array(colour, np.float32) / 255
    arr[y0:y1, x0:x1] *= 1 - m[y0 - y:y1 - y, x0 - x:x1 - x] * (1 - c)


def make_sticker(d, star=False):
    """Printed round price sticker: white die-cut edge, red print, white ring + type, paper tooth, faint gloss."""
    s = d * 3
    im = Image.new("RGBA", (s, s), (255, 255, 255, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse((0, 0, s - 1, s - 1), fill=(250, 247, 244, 255))
    m = s * .055
    dr.ellipse((m, m, s - m, s - m), fill=RED + (255,))
    m2 = s * .105
    dr.ellipse((m2, m2, s - m2, s - m2), outline=(252, 240, 236, 255), width=max(2, round(s * .012)))
    f1 = ht.sans(round(s * .285), "ExtraBold")
    f2 = ht.sans(round(s * .165), "ExtraBold")
    dr.text((s / 2, s * .52), "30%", font=f1, fill=(255, 250, 247, 255), anchor="ms")
    dr.text((s / 2 + (s * .03 if star else 0), s * .70), "OFF*" if star else "OFF", font=f2,
            fill=(255, 250, 247, 255), anchor="ms")
    im = im.resize((d, d), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    rng = np.random.default_rng(d)
    tooth = np.asarray(Image.fromarray(np.uint8(np.clip(128 + rng.normal(0, 40, (d, d)), 0, 255)))
                       .filter(ImageFilter.GaussianBlur(.7)), np.float32)[..., None] - 128
    a[..., :3] *= 1 + tooth / 128 * .05
    yy, xx = np.mgrid[0:d, 0:d] / d
    gloss = .07 * np.exp(-(((xx - .3) ** 2 + (yy - .25) ** 2) / .05)) - .05 * smooth(.4, 1, (xx + yy) / 2)
    a[..., :3] = a[..., :3] * (1 + gloss[..., None])
    rr = np.sqrt((xx - .5) ** 2 + (yy - .5) ** 2) * 2
    a[..., :3] *= (1 - .10 * smooth(.9, 1, rr))[..., None]   # die-cut edge catches a little shade
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")


_stk = {}


def sticker(d, star=False):
    if (d, star) not in _stk:
        _stk[(d, star)] = make_sticker(d, star)
    return _stk[(d, star)]


def slap_pose(p):
    """Sticker poses on twos around the impact pose p == 0: (scale, extra tilt, lift px)."""
    return {-2: (1.32, 9, 26), -1: (1.12, 4, 10), 0: (.95, -1, 0), 1: (1.02, 0, 0)}.get(p, (1, 0, 0))


def put_sticker(arr_img, d, cx, cy, rot, p, star=False, shadow_surface=SHADOW):
    if p < -2:
        return
    sc, dr_, lift = slap_pose(p)
    st = sticker(d, star)
    sz = max(8, round(d * sc))
    st = st.resize((sz, sz), Image.LANCZOS).rotate(rot + dr_, Image.BICUBIC, expand=True)
    x, y = round(cx - st.width / 2), round(cy - st.height / 2 - lift)
    off, bl = 3 + lift * .9, 2.2 + lift * .5
    pad = int(bl * 3 + 2)
    sh = Image.new("L", (st.width + 2 * pad, st.height + 2 * pad), 0)
    sh.paste(st.getchannel("A").point(lambda v: v * (.45 if lift else .55)), (pad, pad))
    multiply_shadow(arr_img, (sh.filter(ImageFilter.GaussianBlur(bl)),
                              (x + round(off * .6) - pad, y + round(off) - pad)), shadow_surface)
    return st, (x, y)


def drop_pose(p):
    """Product poses on twos around touchdown p == 0: (lift px fraction of h, sx, sy)."""
    return {-3: (1.15, .97, 1.05), -2: (.48, .975, 1.04), -1: (.14, .985, 1.03), 0: (0, 1.035, .935),
            1: (0, .99, 1.02)}.get(p, (0, 1, 1))


class Frame:
    def __init__(self, plate_arr, seed):
        self.a = plate_arr.copy()
        self.top = []       # RGBA layers composited after shadows: (img, xy)
        rng = np.random.default_rng(seed)
        self.flicker = 1 + rng.normal(0, .0045)   # stop-motion exposure flicker per pose

    def product(self, n, h, cx, base, p, tilt=0.0, sticker_p=None, sticker_d=None):
        if p < -3:
            return
        lift, sx, sy = drop_pose(p)
        im = cut(n, h)
        w = im.width
        im = im.resize((max(4, round(w * sx)), max(4, round(h * sy))), Image.LANCZOS)
        if p in (0, 1) and tilt:
            im = im.rotate(tilt if p == 0 else -tilt * .4, Image.BICUBIC, expand=True)
        z = lift * h
        # contact shadow: tight occlusion line + soft pool cast back-right (key from upper left)
        k = 1 / (1 + z / 180)
        multiply_shadow(self.a, blob(w * (.96 + .25 * (1 - k)), w * .075 * (2 - k), 3 + 10 * (1 - k), 210 * k ** 2,
                                     center=(cx, base - 2)))
        multiply_shadow(self.a, blob(w * 1.5, w * .30, 26, 95 * k, center=(cx + w * .22, base - w * .07)))
        x, y = round(cx - im.width / 2), round(base - im.height - z)
        if sticker_p is not None and sticker_p >= -2:
            # sticker shadow lands on the pack, so draw the pack into the frame now
            self._paste(im, (x, y))
            fx, fy, rot = SPOT[n]
            put = put_sticker(self.a, sticker_d, x + fx * im.width, y + fy * im.height, rot, sticker_p,
                              shadow_surface=(70, 40, 40))
            if put:
                self._paste(*put)
        else:
            self._paste(im, (x, y))

    def _paste(self, im, xy):
        x, y = xy
        a = np.asarray(im, np.float32)
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + im.width), min(H, y + im.height)
        if x1 <= x0 or y1 <= y0:
            return
        src = a[y0 - y:y1 - y, x0 - x:x1 - x]
        al = src[..., 3:] / 255
        self.a[y0:y1, x0:x1] = self.a[y0:y1, x0:x1] * (1 - al) + src[..., :3] * al

    def text(self, s, fnt, y, fill=INK, x=TX, pop=99, anchor="ms"):
        """Type pops in on twos (pose 0 slightly big, then settles). Soft white glow, no boxes."""
        if pop < 0:
            return
        sc = {0: 1.08, 1: .985}.get(pop, 1)
        key = (s, fnt.path, fnt.size, y, x, fill, sc, anchor)
        if key not in _txt:
            lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
            ImageDraw.Draw(lay).text((x, y), s, font=fnt, fill=fill + (255,), anchor=anchor)
            if sc != 1:   # scale the rendered type about its centre (keeps the variable-font weight)
                bb = lay.getbbox()
                c = lay.crop(bb)
                c = c.resize((round(c.width * sc), round(c.height * sc)), Image.LANCZOS)
                lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
                lay.paste(c, (round((bb[0] + bb[2] - c.width) / 2), round((bb[1] + bb[3] - c.height) / 2)))
            glow = Image.new("RGBA", (W, H), (255, 255, 255, 0))
            glow.putalpha(lay.getchannel("A").point(lambda v: v * .55).filter(ImageFilter.GaussianBlur(9)))
            bb = glow.getbbox()
            _txt[key] = (glow.crop(bb), lay.crop(bb), bb[:2])
        glow, lay, xy = _txt[key]
        self._paste(glow, xy)
        self._paste(lay, xy)

    def logo(self, width, y, pop=99):
        if pop < 0:
            return
        lg = ht.logo("black", width * {0: 1.06}.get(pop, 1))
        lg = Image.fromarray(np.uint8(np.asarray(lg, np.float32) * [1, 1, 1, 1]), "RGBA")
        ink = Image.new("RGBA", lg.size, INK + (0,))
        ink.putalpha(lg.getchannel("A"))
        pos = (round(TX - lg.width / 2), round(y))
        glow = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        gl = Image.new("L", (W, H), 0)
        gl.paste(lg.getchannel("A").point(lambda v: v * .6), pos)
        glow.putalpha(gl.filter(ImageFilter.GaussianBlur(10)))
        self._paste(glow, (0, 0))
        self._paste(ink, pos)

    def out(self):
        return np.uint8(np.clip(self.a * self.flicker, 0, 255))


def pose(f, beat, lead=0):
    """Pose index on twos relative to the frame of `beat` (negative before it)."""
    return math.floor((f - BEAT(beat)) / 2) - lead


# ---- layout -----------------------------------------------------------------------------------------------
CLOSE_K, CLOSE_BASE = 46, 1400          # px per cm in the product close-ups; pack base y (72.9 %)
WIDE_K, WIDE_BASE, GAP = 26.5, 1185, 14
_ws = {n: round(Image.open(f"{CUT}/{n}.png").width * round(CM[n] * WIDE_K) / Image.open(f"{CUT}/{n}.png").height)
       for n in ORDER}
_x = TX - (sum(_ws.values()) + GAP * 4) / 2
LINE_X = {}
for n in ORDER:
    LINE_X[n] = _x + _ws[n] / 2
    _x += _ws[n] + GAP
TILT = {"redken": .8, "biolage": -.7, "matrix": .9, "goldwell": -.8, "designme": .7}
BRANDS = [("Redken", 2), ("Biolage", 2.5), ("Matrix", 3), ("Goldwell", 3.5), ("DesignMe", 4)]


def render(f):
    seed = f // 2
    if f < BEAT(PROD0) - 4:                                    # hook
        fr = Frame(PLATE_CLOSE, seed)
        fr.text("Boxing Week", ht.serif(132), 420)
        d = 560
        put = put_sticker(fr.a, d, TX, 850, -7, 99, star=True)
        fr._paste(*put)
        fr.text("SALON FAVOURITES", ht.sans(40, "SemiBold"), 1230, pop=pose(f, 1.5))
        fy = ht.sans(44, "Bold")
        for i, (b, k) in enumerate(BRANDS):
            p = pose(f, k)
            if p < 0:
                continue
            yy, xs = (1310, [-235, 0, 215][i]) if i < 3 else (1378, [-125, 120][i - 3])
            fr.text(b, fy, yy, fill=RED, x=TX + xs, pop=p)
        fr.text("LIMITED TIME OFFER", ht.sans(40, "ExtraBold"), 1458, pop=pose(f, 5))
        fr.text("*Exclusions apply", ht.sans(26, "Medium"), 1500, pop=pose(f, 5))
        return fr.out()
    if f < BEAT(LINE0) - 6:                                    # one pack per shot
        i = max(j for j in range(5) if j == 0 or f >= BEAT(PROD0 + 4 * j) - 4)
        n = ORDER[i]
        b0 = PROD0 + 4 * i
        fr = Frame(PLATE_CLOSE, seed)
        h = round(CM[n] * CLOSE_K)
        sp = pose(f, b0 + 2)
        fr.product(n, h, TX, CLOSE_BASE, pose(f, b0), TILT[n], sticker_p=sp if sp >= -2 else None,
                   sticker_d=min(205, round(cut(n, h).width * .80)))
        t1, t2 = LINES[n]
        p = pose(f, b0 + 1)
        fr.text(t1, ht.serif(86 if len(t1) < 20 else 74), 282, pop=p)
        fr.text(t2, ht.sans(38, "Medium"), 346, pop=p)
        return fr.out()
    fr = Frame(PLATE_WIDE, seed)                               # line-up + CTA
    cta = pose(f, CTA)
    for j, n in enumerate(ORDER):
        h = round(CM[n] * WIDE_K)
        sp = pose(f, 32.5 + j * .5)
        fr.product(n, h, LINE_X[n], WIDE_BASE, pose(f, LINE0 + j), TILT[n] * .6,
                   sticker_p=sp if sp >= -2 else None, sticker_d=round(min(_ws[n] * .86, 118)))
    if cta < 0:
        p = pose(f, LINE0 + 4.5)
        fr.text("Boxing Week", ht.serif(104), 360, pop=p)
        fr.text("30% OFF*", ht.sans(92, "ExtraBold"), 476, fill=RED, pop=p)
        fr.text("LIMITED TIME OFFER", ht.sans(36, "ExtraBold"), 532, pop=p)
    else:
        fr.logo(.44, 262, pop=cta)
        fr.text("Shop at chatters.ca", ht.serif(82), 470, pop=cta)
        fr.text("30% OFF* · LIMITED TIME OFFER", ht.sans(34, "ExtraBold"), 532, fill=RED, pop=cta)
        fr.text("Chatters Lawson Heights · 306-931-3010", ht.sans(34, "SemiBold"), 1282, pop=cta - 1)
        fr.text("Lawson Heights Mall, Saskatoon", ht.sans(30, "Medium"), 1330, pop=cta - 1)
        fr.text("Limited time offer. Exclusions apply.", ht.sans(26, "Medium"), 1390, pop=cta - 2)
    return fr.out()


def main():
    args = sys.argv[1:]
    if "--stills" in args:
        ts = [float(v) for v in args[args.index("--stills") + 1].split(",")]
        for t in ts:
            Image.fromarray(render(F(t))).save(f"{S}/bw/v3_{t:05.2f}.png")
        return
    out = args[0] if args else f"{D}/CHATTERS_bw_v3_SILENT.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-colorspace", "bt709", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(NF):
        p.stdin.write(render(f).tobytes())
    p.stdin.close()
    p.wait()
    print(out, NF, "frames", NF / FPS, "s; CTA at", BEAT(CTA) / FPS)


if __name__ == "__main__":
    main()
