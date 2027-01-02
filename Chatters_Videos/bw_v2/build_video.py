"""Boxing Week 30% off reel, concept "on the station at Lawson Heights".
Set: real Lawson Heights station (make_plate.py, client and clutter retouched out, depth-blurred).
Products (Redken, Biolage, Matrix, DesignMe: the sale brands sold at Lawson Heights): official chatters.ca packshots of the regular sizes on sale (cut-outs stay in the scratchpad), true relative
scale from real heights, contact shadows, light matched to the photo. Camera: slow handheld phone push.
Facts: chatters.ca homepage banners 2026-12-24 "30% OFF* LIMITED TIME OFFER", "*Exclusions apply". No prices, no date.
usage: build_video.py OUT_SILENT.mp4|- [--sheet sheet.jpg] [--shots a:b]  (segments joined with ffmpeg concat -c copy)"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = "/tmp/claude-0/s/092276988535/scratchpad"
CUT = f"{S}/sales/bw/cut"
PLATE = f"{S}/a2/plate.png"
sys.path.insert(0, "/root/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
                   "chatters-house-style/skills/chatters-house-style/scripts")
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 86                      # track tempo (Adobe Stock 429391261, ~86 bpm)
INK = (34, 34, 38)
RED = (200, 20, 46)              # chatters.ca banner red
WHITE = ht.TITLE_WHITE
CM = {"redken": 19.5, "biolage": 21.0, "matrix": 19.0, "designme": 20.0}
plate = Image.open(PLATE).convert("RGB")
PW, PH = plate.size
BASE = 1400                      # front-row contact line on the counter (plate px)

_cuts = {}


def cut(n):
    """Packshot matched to the station light: slightly cooler, top-lit, a touch less contrast and saturation,
    softened alpha edge."""
    if n not in _cuts:
        im = Image.open(f"{CUT}/{n}.png").convert("RGBA")
        a = np.asarray(im, np.float32)
        h = a.shape[0]
        g = np.interp(np.arange(h), [0, .5 * h, .92 * h, h], [1.03, 1.0, .94, .86])[:, None, None]
        rgb = a[..., :3] * g * np.array([.975, .985, 1.0])
        lum = rgb.mean(2, keepdims=True)
        rgb = lum + (rgb - lum) * .93                       # a little less saturated, like the photo
        rgb = 128 + (rgb - 128) * .95 + 3                  # matte, slightly lifted blacks
        al = Image.fromarray(np.uint8(a[..., 3])).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.6))
        out = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))
        out.putalpha(al)
        _cuts[n] = out
    return _cuts[n]


def put(layer, n, cx, base, k, blur=0.0):
    """Stand pack n on the counter: centre x, contact line y, k = plate px per cm."""
    im = cut(n)
    h = round(CM[n] * k)
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    w = im.width
    al = np.asarray(im.getchannel("A"))
    bot = int(np.where(al[:, w // 2] > 200)[0].max())       # true bottom of the pack at its centre
    x, y = round(cx - w / 2), round(base + 2 - bot)         # sit 2 px into the counter line
    # faint reflection in the laminate
    ref = im.transpose(Image.FLIP_TOP_BOTTOM)
    ra = np.asarray(ref.getchannel("A"), np.float32) * np.clip(1 - np.arange(h) / (h * .16), 0, 1)[:, None] * .11
    ref.putalpha(Image.fromarray(np.uint8(ra)))
    ref = ref.filter(ImageFilter.GaussianBlur(2.5 + blur))
    rl = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    rl.alpha_composite(ref, (x, y + 2 * bot - h + 4 - (h - 1 - bot) * 0))
    layer.alpha_composite(rl)
    sh = Image.new("L", layer.size, 0)
    d = ImageDraw.Draw(sh)
    # broad soft shadow from the overhead light (falls slightly behind the pack)
    d.ellipse([cx - .66 * w, base - .09 * w, cx + .66 * w, base + .05 * w], fill=115)
    sh = sh.filter(ImageFilter.GaussianBlur(.09 * w))
    ao = Image.new("L", layer.size, 0)                      # ambient occlusion around the foot
    ImageDraw.Draw(ao).ellipse([cx - .53 * w, base - .03 * w, cx + .53 * w, base + .03 * w], fill=165)
    ao = ao.filter(ImageFilter.GaussianBlur(max(2, .025 * w)))
    tight = Image.new("L", layer.size, 0)                   # dark contact line touching the base
    ImageDraw.Draw(tight).ellipse([cx - .45 * w, base - .01 * w, cx + .45 * w, base + .012 * w], fill=235)
    tight = tight.filter(ImageFilter.GaussianBlur(max(1.5, .007 * w + blur * .6)))
    s = np.maximum(np.maximum(np.asarray(sh), np.asarray(ao)), np.asarray(tight))
    shadow = Image.new("RGBA", layer.size, (12, 12, 16, 0))
    shadow.putalpha(Image.fromarray(np.uint8(s)))
    layer.alpha_composite(shadow)
    if blur:
        pad = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
        pad.alpha_composite(im, (40, 40))
        # premultiplied blur so edges do not pick up dark/grey fringes
        p = np.asarray(pad, np.float32)
        al = p[..., 3:] / 255
        pm = Image.fromarray(np.uint8(p[..., :3] * al)).filter(ImageFilter.GaussianBlur(blur))
        ab = Image.fromarray(np.uint8(p[..., 3])).filter(ImageFilter.GaussianBlur(blur))
        abn = np.asarray(ab, np.float32)[..., None] / 255
        rgb = np.asarray(pm, np.float32) / np.maximum(abn, 1e-3)
        im = Image.fromarray(np.uint8(np.clip(np.dstack([rgb, abn * 255]), 0, 255)), "RGBA")
        x, y = x - 40, y - 40
    layer.alpha_composite(im, (x, y))


CX = 650                     # plate x that the camera centres on (frame x 540)


def centred(L, cx=CX):
    """Shift a product layer so the bottles' visible bounds are symmetric about the camera centre."""
    a = np.asarray(L.getchannel("A"))
    cols = np.where((a > 200).any(0))[0]
    dx = round(cx - (cols[0] + cols[-1] + 1) / 2)
    out = Image.new("RGBA", L.size, (0, 0, 0, 0))
    out.alpha_composite(L, (dx, 0)) if dx >= 0 else out.alpha_composite(L.crop((-dx, 0, L.width, L.height)), (0, 0))
    return out


def lineup():
    L = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    k = 30
    put(L, "biolage", 560, BASE - 70, k * .93, 1.4)      # back row, a little further from the lens
    put(L, "redken", 362, BASE, k)
    put(L, "matrix", 702, BASE, k)
    put(L, "designme", 884, BASE, k)
    return centred(L)


def hero(n, others, d=372):
    """Hero pack on the centre line; two soft packs further back, their outer edges d px either side of it."""
    L = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    for o, sgn in zip(others, (-1, 1)):
        im = cut(o)
        w = im.width * CM[o] * 20 / im.height
        put(L, o, CX + sgn * (d - w / 2), BASE - 150, 20, 7)
    put(L, n, CX, BASE - 10, 39)
    return L


# ---------------- text (frame space, static per shot) ----------------
def glow_text(img, xy, text, fnt, fill=None, anchor="ms"):
    """Top text over the grey tile: white with a soft dark shadow, legible across its full width."""
    ht.shadow_text(img, xy, text, fnt, WHITE, anchor=anchor, blur=7, alpha=140)


def _unused_glow(img, xy, text, fnt, fill, anchor="ms"):
    """Dark ink on the light wall: soft WHITE glow, never a dark smudge."""
    g = Image.new("RGBA", img.size, (255, 255, 255, 0))
    ImageDraw.Draw(g).text(xy, text, font=fnt, fill=(255, 255, 255, 150), anchor=anchor)
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=fill + (255,), anchor=anchor)


def white_text(img, xy, text, fnt, anchor="ms"):
    ht.shadow_text(img, xy, text, fnt, WHITE, anchor=anchor, blur=6, alpha=120)


TX = 540                     # true frame centre
MAXW = 860                   # text stays inside x 110-970


def f_sans(t, s, wgt="Bold"):
    return ht.fit(t, lambda z: ht.sans(z, wgt), s, MAXW)


def txt_hook():
    T = ht.canvas()
    glow_text(T, (TX - 4, 314), "Boxing Week", ht.script(108), INK)
    glow_text(T, (TX, 480), "30% OFF", f_sans("30% OFF", 200, "ExtraBold"), RED)
    white_text(T, (TX, 1318), "Redken · Biolage · Matrix · DesignMe", f_sans("Redken · Biolage · Matrix · DesignMe", 40, "SemiBold"))
    white_text(T, (TX, 1384), "Picks from our station at Lawson Heights", f_sans("Picks from our station at Lawson Heights", 34, "Medium"))
    return T


def txt_hero(q, name, sub):
    T = ht.canvas()
    glow_text(T, (TX, 300), q, ht.fit(q, ht.serif, 76, MAXW), INK)
    white_text(T, (TX, 1318), name, f_sans(name, 54, "Bold"))
    white_text(T, (TX, 1386), sub, f_sans(sub, 38, "SemiBold"))
    return T


def txt_cta():
    T = ht.canvas()
    lg = ht.logo("white", .44)
    pos = (TX - lg.width // 2, 236)
    gl = Image.new("RGBA", T.size, (0, 0, 0, 0))
    gl.paste((0, 0, 0, 120), pos, lg)
    T.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)))
    T.alpha_composite(lg, pos)
    glow_text(T, (TX, 436), "30% OFF", f_sans("30% OFF", 112, "ExtraBold"), RED)
    white_text(T, (TX, 1268), "Shop at chatters.ca", f_sans("Shop at chatters.ca", 66, "Bold"))
    white_text(T, (TX, 1328), "Chatters Lawson Heights · 306-931-3010", f_sans("Chatters Lawson Heights · 306-931-3010", 38, "SemiBold"))
    white_text(T, (TX, 1376), "Lawson Heights Mall, Saskatoon", f_sans("Lawson Heights Mall, Saskatoon", 34, "Medium"))
    white_text(T, (TX, 1426), "Limited time offer. Exclusions apply.", f_sans("Limited time offer. Exclusions apply.", 30, "Medium"))
    return T


# ---------------- shots ----------------
# (beats, product layer, text, camera: (cx0, cx1), (cy0, cy1), (z0, z1)), seed for the hand
SHOTS = [
    (6, lineup(), txt_hook(), (CX, CX), (1160, 1150), (1.00, 1.055), 1),
    (3, hero("redken", ["biolage", "designme"]), txt_hero("Dry, brittle hair?", "Redken All Soft Shampoo", "30% off · for dry, brittle hair"), (CX, CX), (1185, 1180), (1.0, 1.04), 2),
    (3, hero("biolage", ["redken", "matrix"]), txt_hero("Colour-treated hair?", "Biolage Color Last Shampoo", "30% off · for colour-treated hair"), (CX, CX), (1185, 1180), (1.0, 1.04), 3),
    (3, hero("matrix", ["designme", "biolage"]), txt_hero("Fighting frizz?", "Matrix Mega Sleek Shampoo", "30% off · smoothing, for frizzy hair"), (CX, CX), (1185, 1180), (1.0, 1.04), 4),
    (3, hero("designme", ["biolage", "redken"]), txt_hero("Want more volume?", "DesignMe Puff.Me Mousse", "30% off · whip it up"), (CX, CX), (1185, 1180), (1.0, 1.04), 6),
    (8, lineup(), txt_cta(), (CX, CX), (1240, 1236), (1.0, 1.035), 7),
]


def hand(t, seed):
    """Smooth phone-in-hand drift: a few slow sines, a few px and a fraction of a degree."""
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 2 * math.pi, 6)
    dx = 1.6 * math.sin(2 * math.pi * .31 * t + ph[0]) + .8 * math.sin(2 * math.pi * .73 * t + ph[1])   # small sideways sway keeps the centre
    dy = 3.0 * math.sin(2 * math.pi * .27 * t + ph[2]) + 1.6 * math.sin(2 * math.pi * .61 * t + ph[3])
    rot = .16 * math.sin(2 * math.pi * .22 * t + ph[4]) + .06 * math.sin(2 * math.pi * .53 * t + ph[5])
    return dx, dy, rot


def ease(u):
    return u * u * (3 - 2 * u) * .35 + u * .65


def affine(cx, cy, z, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    # frame (u,v) -> plate (x,y)
    a, b = c / z, s / z
    d, e = -s / z, c / z
    return (a, b, cx - a * W / 2 - b * H / 2, d, e, cy - d * W / 2 - e * H / 2)


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - .16 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .45) / (H * .75)) ** 2))[..., None]


def frame(shot, t_local, dur, gidx):
    beats, L, T, cxr, cyr, zr, seed = shot
    u = ease(min(1, t_local / dur))
    cx = cxr[0] + (cxr[1] - cxr[0]) * u
    cy = cyr[0] + (cyr[1] - cyr[0]) * u
    z = zr[0] + (zr[1] - zr[0]) * u
    dx, dy, rot = hand(t_local + seed * 3.1, seed)
    bg = plate.transform((W, H), Image.AFFINE, affine(cx + dx / z, cy + dy / z, z, rot), Image.BICUBIC)
    # products are nearer the lens than the wall: they move a little more with the hand and the push
    zp = z * (1 + .25 * (z - 1))
    fg = L.transform((W, H), Image.AFFINE, affine(cx + 1.25 * dx / zp, cy + 1.25 * dy / zp, zp, rot * 1.1), Image.BICUBIC)
    bg = bg.convert("RGBA")
    bg.alpha_composite(fg)
    a = np.asarray(bg.convert("RGB"), np.float32) * VIG
    a += np.random.default_rng(gidx).normal(0, 2.6, (H, W, 1)).astype(np.float32)   # sensor grain
    img = Image.fromarray(np.uint8(np.clip(a, 0, 255))).convert("RGBA")
    # type eases in over 6 frames at the start of each shot (no pops, no flashes)
    fade = min(1, t_local * FPS / 6) if t_local > 0 or shot is not SHOTS[0] else 1
    if shot is SHOTS[0]:
        fade = 1
    if fade < 1:
        T = T.copy()
        T.putalpha(Image.fromarray(np.uint8(np.asarray(T.getchannel("A"), np.float32) * fade)))
    img.alpha_composite(T)
    return img.convert("RGB")


def main():
    out = sys.argv[1]
    sheet = sys.argv[sys.argv.index("--sheet") + 1] if "--sheet" in sys.argv else None
    total = sum(round(s[0] * B * FPS) for s in SHOTS)
    lo, hi = (map(int, sys.argv[sys.argv.index("--shots") + 1].split(":")) if "--shots" in sys.argv else (0, len(SHOTS)))
    p = None
    if out != "-":
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                              "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                              "-color_trc", "bt709", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    g = 0
    picks = set(np.linspace(10, total - 10, 12).astype(int)) if sheet else set()
    thumbs = []
    starts = []
    for si, sh in enumerate(SHOTS):
        n = round(sh[0] * B * FPS)
        starts.append(g / FPS)
        for i in range(n):
            if not lo <= si < hi or (p is None and g not in picks):
                g += 1
                continue
            im = frame(sh, i / FPS, n / FPS, g)
            if p:
                p.stdin.write(im.tobytes())
            if g in picks:
                thumbs.append(im.resize((360, 640)))
            g += 1
    if p:
        p.stdin.close()
        p.wait()
    if sheet:
        s = Image.new("RGB", (6 * 360, 2 * 640))
        for i, t in enumerate(thumbs):
            s.paste(t, ((i % 6) * 360, (i // 6) * 640))
        s.save(sheet, quality=85)
    print(f"frames {total}, {total / FPS:.2f}s, shot starts {[round(x, 2) for x in starts]}")


if __name__ == "__main__":
    main()
