"""bw_cart — "What's in your cart?": products land in a wire basket, real hands hold each one, styled counter for the CTA.
Built from the user's reference pictures (basket, raised hands, towel + brush counter); only licensed stock is used.
Stock: 165236463 basket, 1096138579 + 328489229 hands, 207967430 brush, 510862187 counter, 197101866 towels.
30% off Redken, Biolage, Matrix, DesignMe at chatters.ca, exclusions apply. Track 1536842251, 112 bpm.
Everything centred on x=540. PREVIEW=0,5 renders stills only."""
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad"
C = f"{S}/cart"
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS, CX = 1080, 1920, 30, 540
B = 60 / 112
INK, GREY, RED = (28, 28, 31), (84, 84, 90), (178, 34, 40)
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "designme": 20.0}
CLEAR = (255, 255, 255, 0)


def clean(n, px):
    """Trim the grey fringe left on the pack-shot edge."""
    im = Image.open(f"{S}/sales/bw/cut/{n}.png").convert("RGBA")
    a = Image.new("L", (im.width + 40, im.height + 40), 0)
    a.paste(im.getchannel("A").point(lambda v: 255 if v > 128 else 0), (20, 20))
    a = a.filter(ImageFilter.MinFilter(2 * px + 1)).filter(ImageFilter.GaussianBlur(1.1))
    im.putalpha(a.crop((20, 20, 20 + im.width, 20 + im.height)))
    return im.crop(im.getbbox())


CUT = {n: clean(n, 7 if n == "redken" else 4) for n in CM}


def new():
    return Image.new("RGBA", (W, H), CLEAR)


def paste(dst, im, x, y):
    lay = new()
    lay.paste(im, (round(x), round(y)))
    dst.alpha_composite(lay)


def tinted(alpha, col):
    o = Image.new("RGBA", alpha.size, col + (0,))
    o.putalpha(alpha)
    return o


def backdrop(top, bot):
    g = np.linspace(0, 1, H)[:, None, None]
    a = np.array(top) * (1 - g) + np.array(bot) * g
    yy, xx = np.mgrid[:H, :W]
    v = 1 + .025 * np.exp(-(((xx - 540) / 620) ** 2 + ((yy - 900) / 800) ** 2))[..., None]
    return Image.fromarray(np.uint8(np.clip(a * v, 0, 255)).repeat(1, 1) if a.shape[1] == W else
                           np.uint8(np.clip(np.broadcast_to(a, (H, W, 3)) * v, 0, 255))).convert("RGBA")


BLUSH = backdrop((247, 222, 226), (242, 208, 214))
PALE = backdrop((246, 243, 244), (236, 230, 233))

# ---------- basket ----------
BK = .70
_b = Image.open(f"{C}/basket_rot.png").convert("RGB")
_b = _b.resize((round(_b.width * BK), round(_b.height * BK)), Image.LANCZOS)
_a = np.asarray(_b, np.float32)
_a = np.clip((_a - 8) * 255 / 222, 0, 255)                   # paper white -> pure white, so it multiplies cleanly
BX, BY = CX - 978 * BK, 1130 - 700 * BK                      # basket centre in the source = (978, ~700)
_yy, _xx = np.mgrid[:_b.height, :_b.width] / BK
_dark = np.asarray(Image.fromarray(np.uint8((_a.mean(2) < 90) * 255)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(5))) > 0
_front = (_yy > 985) | ((_yy > 898) & _dark) | ((_yy > 905) & ((_xx < 470) | (_xx > 1395)))   # rim, handle hooks, front wires
_front = np.asarray(Image.fromarray(np.uint8(_front * 255)).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255


def full(arr):
    o = Image.new("RGB", (W, H), "white")
    o.paste(Image.fromarray(np.uint8(arr)), (round(BX), round(BY)))
    return o


BASK, BFRONT = full(_a), full(255 - (255 - _a) * _front)


def prod(n, h, ang=0.0):
    im = CUT[n].resize((round(CUT[n].width * h / CUT[n].height), round(h)), Image.LANCZOS)
    return im.rotate(ang, Image.BICUBIC, expand=True) if ang else im


PK = 29.0
IN = [("biolage", 455, 1290, 5, None), ("designme", 735, 1285, -7, 2),   # (pack, centre x, base y, tilt, beat it lands)
      ("redken", 335, 1345, 8, None), ("matrix", 610, 1350, -3, 1)]


def basket(t, bg):
    fr = bg.copy()
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).ellipse((210, 1385, 880, 1475), fill=95)
    fr.alpha_composite(tinted(sh.filter(ImageFilter.GaussianBlur(26)), (90, 60, 68)))
    knock = sum(7 * math.exp(-(t - b * B) * 9) * math.sin((t - b * B) * 34) for *_, b in IN if b and t > b * B)
    m = ImageChops.offset(BASK, 0, round(knock))
    fr = ImageChops.multiply(fr.convert("RGB"), m).convert("RGBA")
    for n, x, y, ang, b in IN:
        q = 1.0 if b is None else (t - b * B + .26) / .26
        if q <= 0:
            continue
        up = 0 if q >= 1 else (1 - q * q) * 900
        im = prod(n, CM[n] * PK, ang + (0 if q >= 1 else (1 - q) * 14))
        px, py = x - im.width / 2 + 38, y - im.height - up + knock
        s = tinted(im.getchannel("A").point(lambda v: int(v * .22)), (60, 40, 45)).filter(ImageFilter.GaussianBlur(9))
        paste(fr, s, px + 9, py + 8)
        paste(fr, im, px, py)
    return ImageChops.multiply(fr.convert("RGB"), ImageChops.offset(BFRONT, 0, round(knock))).convert("RGBA")


# ---------- hands ----------
def held(n, kind, mirror, k, at, pw, pcx, base, ang=0.0):
    """Product (width pw, centre pcx, bottom base, all in hand-photo pixels) behind the real fingers; photo scale k, offset at."""
    hd = Image.open(f"{C}/{kind}_hand.png")
    sw = hd.width
    pad = 700                                            # room above the photo for tall packs
    cv = Image.new("RGBA", (sw, hd.height + pad), CLEAR)
    if mirror:
        hd, pcx, ang = hd.transpose(Image.FLIP_LEFT_RIGHT), sw - pcx, -ang
    im = CUT[n].resize((pw, round(CUT[n].height * pw / CUT[n].width)), Image.LANCZOS)
    im = im.rotate(ang, Image.BICUBIC, expand=True) if ang else im
    p = cv.copy()
    p.paste(im, (round(pcx - im.width / 2), round(base + pad - im.height)))
    h = cv.copy()
    h.paste(hd, (0, pad))
    ha = h.getchannel("A")
    sh = ImageChops.offset(ha, 0, 14).filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .42))
    sh = ImageChops.multiply(sh, p.getchannel("A"))
    p.alpha_composite(tinted(sh, (45, 20, 20)))
    p.alpha_composite(h)
    p = p.resize((round(p.width * k), round(p.height * k)), Image.LANCZOS)
    x = at[0] - pcx * k
    return p, x, at[1] - (base + pad) * k


HANDS = {  # shot -> layers
    "redken": dict(kind="wrap", mirror=False, k=.80, at=(CX, 1655), pw=560, pcx=880, base=1800, ang=4),
    "biolage": dict(kind="hands2", mirror=False, k=.87, at=(CX, 1580), pw=300, pcx=1010, base=1066),
    "matrix": dict(kind="hands2", mirror=True, k=.87, at=(CX, 1580), pw=290, pcx=1010, base=1066),
    "designme": dict(kind="wrap", mirror=True, k=.68, at=(CX + 10, 1745), pw=420, pcx=880, base=1800, ang=4),
}


# ---------- counter ----------
def counter():
    im = Image.open(f"{C}/raw/counter.jpg").convert("RGB").crop((1950, 0, 4200, 4000)).resize((W, H), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    a = np.clip(a * np.array([.99, .995, 1.02]), 0, 255)       # neutral, not yellow
    fr = Image.fromarray(np.uint8(a)).convert("RGBA")

    def put(im, x, base, sh=70):
        a2 = im.getchannel("A")
        s = Image.new("L", (W, H), 0)
        ImageDraw.Draw(s).ellipse((x + im.width * .04, base - 16, x + im.width * .98, base + 16), fill=sh)
        fr.alpha_composite(tinted(s.filter(ImageFilter.GaussianBlur(11)), (50, 45, 50)))
        ref = im.transpose(Image.FLIP_TOP_BOTTOM)
        f = np.clip(1 - np.arange(im.height) / (im.height * .2), 0, 1)[:, None] * .13
        ref.putalpha(Image.fromarray(np.uint8(np.asarray(a2.transpose(Image.FLIP_TOP_BOTTOM)) * f)))
        paste(fr, ref.filter(ImageFilter.GaussianBlur(3)), x, base - 2)
        paste(fr, im, x, base - im.height)
    tw = Image.open(f"{S}/sales/bw/ct/towel_cut.png").convert("RGBA")
    tw = tw.crop(tw.getbbox())
    tw = tw.resize((470, round(tw.height * 470 / tw.width)), Image.LANCZOS)
    put(tw.filter(ImageFilter.GaussianBlur(1.2)), -130, 1475)
    k = 28.0
    order = [("designme", 1538), ("biolage", 1506), ("matrix", 1540), ("redken", 1532)]
    ims = [prod(n, CM[n] * k) for n, _ in order]
    x = CX - (sum(i.width for i in ims) - 3 * 12) / 2
    xs = []
    for i in ims:
        xs.append(x)
        x += i.width - 12
    for j in (1, 0, 3, 2):
        put(ims[j], xs[j], order[j][1])
    br = Image.open(f"{C}/brush_cut.png").convert("RGBA")
    br = br.resize((430, round(br.height * 430 / br.width)), Image.LANCZOS).rotate(-16, Image.BICUBIC, expand=True)
    br = br.crop(br.getbbox())
    put(br, 1080 - 395, 1690, 85)
    return fr


# ---------- text ----------
MAXW = int(W * .78)


def sans(s, z, wt="SemiBold"):
    return ht.fit(s, lambda v: ht.sans(v, wt), z, MAXW)


def ov(rows, glow=None):
    o = new()
    for y, s, f, *c in rows:
        one = ht.canvas()
        ht.shadow_text(one, (CX, int(H * y)), s, f, *(c or [INK]), blur=3, alpha=0)
        bb = one.getbbox()
        paste(o, one, CX - (bb[0] + bb[2]) / 2, 0)              # centre the visible ink, not the font box
    if glow:
        m = o.getchannel("A").filter(ImageFilter.MaxFilter(45)).filter(ImageFilter.GaussianBlur(26))
        g = tinted(m.point(lambda v: int(v * .8)), glow)
        g.alpha_composite(o)
        return g
    return o


ITEMS = [("redken", "Redken", "All Soft Shampoo", "for dry, brittle hair"),
         ("biolage", "Biolage", "Color Last Shampoo", "for colour-treated hair"),
         ("matrix", "Matrix", "Mega Sleek Shampoo", "smoothing, for frizzy hair"),
         ("designme", "DesignMe", "Puff.Me Volumizing Mousse", "whip it up")]
HOOK, PER, TOTAL_B = 7, 5, 37
CTA_B = HOOK + 4 * PER
CTA_AT = CTA_B * B
SHOTS = [(0, HOOK, "basket")] + [(HOOK + PER * i, HOOK + PER * (i + 1), it[0]) for i, it in enumerate(ITEMS)] + [(CTA_B, TOTAL_B, "counter")]
Q = "What's in your cart?"
TXT = {"basket": [(0, ov([(.17, Q, ht.fit(Q, ht.serif, 118, MAXW)), (.232, "Boxing Week", ht.fit("Boxing Week", ht.script, 104, MAXW))])),
                  (0, ov([(.292, "30% OFF*", sans("30% OFF*", 84, "Bold"), RED)]))]}
for n, brand, name, sub in ITEMS:
    TXT[n] = [(0, ov([(.125, brand, ht.fit(brand, ht.serif, 118, MAXW)), (.171, f"{name}  ·  30% OFF*", sans(f"{name}  ·  30% OFF*", 38), GREY)])),
              (.3, ov([(.215, sub, ht.fit(sub, ht.script, 84, MAXW))]))]


def cta():
    g = (250, 250, 250)
    o = ov([(.165, "30% off*", ht.fit("30% off*", ht.serif, 160, MAXW)),
            (.222, "fill your cart", ht.fit("fill your cart", ht.script, 96, MAXW)),
            (.27, "Shop at chatters.ca", sans("Shop at chatters.ca", 54, "Bold"), RED),
            (.303, "Redken  ·  Biolage  ·  Matrix  ·  DesignMe", sans("Redken  ·  Biolage  ·  Matrix  ·  DesignMe", 34)),
            (.333, "Chatters Lawson Heights  ·  306-931-3010", sans("Chatters Lawson Heights  ·  306-931-3010", 34)),
            (.358, "Lawson Heights Mall, Saskatoon", sans("Lawson Heights Mall, Saskatoon", 30)),
            (.422, "*Limited time offer. Exclusions apply.", sans("*Limited time offer. Exclusions apply.", 28), GREY)], g)
    lg = ht.logo("black", .22)
    bb = lg.getbbox()
    paste(o, lg, CX - (bb[0] + bb[2]) / 2, H * .373)
    return o


TXT["counter"] = [(.12, cta())]
GRAIN = [np.random.default_rng(i).normal(0, 2.0, (H, W, 1)).astype(np.float32) for i in range(6)]
PREV = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]


def view(im, z, dx=0, dy=0, cy=H * .62):
    w, h = W / z, H / z
    x0, y0 = min(max(CX - w / 2 + dx, 0), W - w), min(max(cy - h * .62 + dy, 0), H - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def render(k):
    a, b, what = SHOTS[k]
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    todo = [i for i in range(f1 - f0) if not PREV or any(abs((f0 + i) / FPS - v) < .5 / FPS for v in PREV)]
    if not todo:
        return 0
    ff = None if PREV else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-threads", "2",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-an", f"{C}/seg{k}.mp4"], stdin=subprocess.PIPE)
    still = counter() if what == "counter" else None
    hand = held(what, **HANDS[what]) if what in HANDS else None
    side = -1 if what in HANDS and (HANDS[what]["kind"] == "wrap") != HANDS[what]["mirror"] else 1
    bg = PALE if what in ("basket", "biolage", "designme") else BLUSH
    for i in todo:
        t = i / FPS
        e = i / max(1, f1 - f0 - 1)
        if what == "basket":
            fr = view(basket(t, bg), 1.0 + .025 * e)
        elif still:
            fr = view(still, 1.02 + .03 * e, 2 * math.sin(t * 1.4), 1.5 * math.sin(t * 1.1))
        else:                                            # the arm reaches in, then holds with a small natural sway
            im, x, y = hand
            q = min(1, t / .42)
            q = 1 - (1 - q) ** 3
            ang = (1 - q) * -7 * side + .7 * math.sin(t * 2.1) * q
            r = im.rotate(ang, Image.BICUBIC, center=(CX - x, 1500 - y))
            fr = bg.copy()
            s = tinted(r.getchannel("A").point(lambda v: int(v * .16)), (110, 60, 70)).resize((r.width // 4, r.height // 4)) \
                .filter(ImageFilter.GaussianBlur(9)).resize(r.size)
            s.putalpha(ImageChops.multiply(s.getchannel("A"), fade_low(r.size)))
            ox, oy = x + (1 - q) * 620 * side + 3 * math.sin(t * 1.7), y + (1 - q) * 160 + 5 * math.sin(t * 1.9 + 1)
            paste(fr, s, ox + 34, oy + 40)
            paste(fr, r, ox, oy)
        for st, im in TXT[what]:
            al = 1.0 if st == 0 else max(0, min(1, (t - st) / .18))
            if al > 0:
                fr.alpha_composite(im if al == 1 else tinted_alpha(im, al))
        arr = np.uint8(np.clip(np.asarray(fr.convert("RGB"), np.float32) + GRAIN[(f0 + i) % 6], 0, 255))
        if PREV:
            Image.fromarray(arr).save(f"{C}/prev_{(f0 + i) / FPS:05.2f}.png")
        else:
            ff.stdin.write(arr.tobytes())
    if ff:
        ff.stdin.close()
        ff.wait()
    return len(todo)


def fade_low(size):
    f = np.clip((size[1] - np.arange(size[1])) / 320, 0, 1)[:, None] * np.ones((1, size[0]))
    return Image.fromarray(np.uint8(f * 255))


def tinted_alpha(im, al):
    o = im.copy()
    o.putalpha(o.getchannel("A").point(lambda v: int(v * al)))
    return o


if __name__ == "__main__":
    with ProcessPoolExecutor(min(len(SHOTS), os.cpu_count() or 1)) as ex:
        n = sum(ex.map(render, range(len(SHOTS))))
    if not PREV:
        with open(f"{C}/segs.txt", "w") as fh:
            fh.writelines(f"file 'seg{k}.mp4'\n" for k in range(len(SHOTS)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{C}/segs.txt", "-c", "copy",
                        "-movflags", "+faststart", f"{D}/CHATTERS_bw_cart_SILENT.mp4"], check=True)
    print(f"bw_cart: {n / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
