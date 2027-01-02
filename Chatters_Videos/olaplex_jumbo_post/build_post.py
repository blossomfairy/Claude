"""Olaplex Jumbo Bottles post (feed 1080x1350 + story 1080x1920). Offer as shown on the chatters.ca homepage
2026-12-21: "Up to 30% off Olaplex Jumbo Bottles" (1 L, online). No prices, no end date.
Scene: the four 1 L bottles standing on a grey Lawson Heights station counter (black cabinet front) in front of
the real white "happy" wall. Wall lettering is cut from our own footage/photos (lorne_perm_trend, asma_before_after)
and re-laid at the real wall's size and spacing, then lens-blurred like a phone portrait shot.
Packshots: chatters.ca 1 L listings, kept in the scratchpad (never in the repo).
"""
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage, signal

D = os.path.dirname(os.path.abspath(__file__))
V = os.path.dirname(D)
S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

INK = (30, 30, 32)
WALL_RGB = np.array([241, 242, 244], np.float32)  # cool white, never beige
INK_WALL = np.array([62, 62, 66], np.float32)


# ---------- wall lettering sprites (real "happy" words from our own footage) ----------
def _frame(path, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3))


def sprites():
    lorne = _frame(f"{V}/lorne_perm_trend/src/lorne_ask_a_stylist.mp4", 1)
    asma = Image.open(f"{V}/asma_before_after/src/after1.jpg").convert("RGB")
    boxes = [(lorne, (555, 130, 730, 225)), (lorne, (275, 140, 435, 250)), (lorne, (110, 315, 270, 390)),
             (lorne, (720, 285, 905, 380)), (lorne, (740, 610, 890, 700)), (lorne, (135, 615, 290, 720)),
             (asma, (850, 70, 1025, 195)), (asma, (1160, 60, 1360, 170)), (asma, (1155, 440, 1320, 515)),
             (asma, (1325, 595, 1490, 700)), (asma, (510, 90, 680, 215))]
    out = []
    for src, b in boxes:
        g = np.asarray(src.crop(b).convert("L")).astype(np.float32)
        bg = ndimage.gaussian_filter(ndimage.maximum_filter(g, 21), 6)
        ink = np.clip((bg - g) / np.maximum(bg - g.min(), 30) * 2.0 - 0.45, 0, 1) ** 1.3
        a = Image.fromarray((ink * 255).astype(np.uint8))
        out.append(a.crop(a.point(lambda v: 255 if v > 40 else 0).getbbox()))
    return out


def wall(w, h, seed, word_w=185, pitch=(410, 210)):
    rnd = random.Random(seed)
    sp = sprites()
    ink = Image.new("L", (w, h), 0)
    placed = []
    y, row = -60, 0
    while y < h + 60:
        x = -rnd.randint(40, 300) + (pitch[0] // 2 if row % 2 else 0)
        while x < w + 60:
            s = rnd.choice(sp)
            ww = int(word_w * rnd.uniform(.85, 1.12))
            s = s.resize((ww, int(s.height * ww / s.width)), Image.LANCZOS).rotate(
                rnd.uniform(-4, 4), Image.BICUBIC, expand=True)
            jx, jy = rnd.randint(-30, 30), rnd.randint(-16, 16)
            r = (x + jx - 25, y + jy - 20, x + jx + s.width + 25, y + jy + s.height + 20)
            if any(r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and q[1] < r[3] for q in placed):
                x += pitch[0]
                continue
            placed.append(r)
            ink.paste(Image.new("L", s.size, 255), (x + jx, y + jy), s)
            x += pitch[0] + rnd.randint(-40, 40)
        y += pitch[1]
        row += 1
    a = np.asarray(ink).astype(np.float32)[..., None] / 255 * .92
    img = WALL_RGB * (1 - a) + INK_WALL * a
    # panel seam (the real wall is made of tall white panels)
    sx = int(w * .74)
    img[:, sx:sx + 3] *= .9
    # room light: brighter upper-left, falloff to the sides and floor
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    light = 1.04 - .06 * (((xx - w * .38) / w) ** 2 + ((yy - h * .25) / h) ** 2) * 1.6
    img = img * light[..., None]
    return img  # float, unblurred


def lens_blur(img, r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    k = ((xx ** 2 + yy ** 2) <= r * r).astype(np.float32)
    k /= k.sum()
    p = np.pad(img, ((r, r), (r, r), (0, 0)), mode="edge")
    return np.stack([signal.fftconvolve(p[..., c], k, mode="valid") for c in range(3)], -1)


# ---------- bottles ----------
def bottles():
    out = []
    for i in range(4):  # No.4, No.5, No.4P, No.5P (1 L)
        cache = f"{S}/olapx/cut{i}.png"
        if not os.path.exists(cache):
            from rembg import new_session, remove
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            im = Image.open(f"{S}/olap/o{i}.jpg").convert("RGB")
            rgba = im.convert("RGBA")
            rgba.putalpha(remove(im, session=new_session("u2net"), only_mask=True))
            rgba.crop(rgba.getbbox()).save(cache)
        b = Image.open(cache).convert("RGBA")
        # kill the studio-white fringe left by the cut-out: choke the matte 2 px, re-soften 0.7 px
        b.putalpha(b.getchannel("A").filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(.7)))
        a = np.asarray(b).astype(np.float32)
        # match the room: studio white -> wall white, key light from upper left
        gx = np.linspace(1.02, .93, b.width)[None, :, None]
        gy = np.linspace(1.0, .95, b.height)[:, None, None]
        a[..., :3] = np.clip(a[..., :3] * .95 * gx * gy, 0, 255)
        out.append(Image.fromarray(a.astype(np.uint8)))
    return out


def tracked(draw, xy, text, fnt, fill, track):
    """Centered text with letter-spacing (anchor middle-baseline)."""
    ws = [draw.textlength(c, font=fnt) for c in text]
    x = xy[0] - (sum(ws) + track * (len(text) - 1)) / 2
    for c, cw in zip(text, ws):
        draw.text((x, xy[1]), c, font=fnt, fill=fill, anchor="ls")
        x += cw + track


def make(w, h, L):
    """L: layout dict with y positions."""
    top_back, top_front = L["counter_back"], L["counter_front"]
    # --- wall
    wl = wall(w, top_back + 40, seed=L["seed"])
    yy = np.arange(wl.shape[0], dtype=np.float32)
    wl *= (1 - .10 * np.clip((yy - (top_back - 70)) / 110, 0, 1))[:, None, None]  # contact shade above counter
    wl = lens_blur(wl, L["blur"])
    scene = np.zeros((h, w, 3), np.float32)
    scene[:top_back + 40] = wl
    # --- counter top (grey station laminate, fine speckle)
    rng = np.random.default_rng(7)
    ct = top_front - top_back
    t = np.linspace(0, 1, ct)[:, None, None]
    top = np.array([176, 177, 180], np.float32) * (1 - t) + np.array([156, 157, 160], np.float32) * t
    # laminate picks up a soft, mirrored glow of the bright wall (stronger towards the back: grazing angle)
    mirror = ndimage.gaussian_filter(wl[top_back - ct:top_back][::-1], (6, 6, 0))
    top = top * np.ones((1, w, 1))
    top = top * (1 - .3 * (1 - t) ** 2) + mirror * .3 * (1 - t) ** 2
    top = top * np.linspace(1.03, .95, w)[None, :, None]
    top += ndimage.gaussian_filter(rng.normal(0, 5, (ct, w)), .7)[..., None]
    top += ndimage.gaussian_filter(rng.normal(0, 30, (ct, w)), (3, 40))[..., None] * .5
    top *= (1 - .18 * np.exp(-np.arange(ct) / 10))[:, None, None]  # contact line where counter meets wall
    scene[top_back:top_front] = top
    scene[top_front:top_front + 5] = np.array([208, 209, 211])  # lit front edge
    scene[top_front + 5:top_front + 9] = np.array([120, 120, 122])
    # --- black cabinet front
    fh = h - top_front - 9
    cab = np.array([26, 26, 28], np.float32) + 14 * np.exp(-np.linspace(0, 4, fh))[:, None, None]
    scene[top_front + 9:] = cab * np.ones((1, w, 1)) * np.linspace(1.08, .9, w)[None, :, None]
    if L.get("drawer"):  # station drawer gap (no pull: a centred bar reads as a phone UI bar)
        gy = L["drawer"]
        scene[gy:gy + 3] = np.array([8, 8, 9])
        scene[gy + 3:gy + 5] = np.array([58, 58, 60])
    img = Image.fromarray(np.clip(scene, 0, 255).astype(np.uint8)).convert("RGBA")

    # --- bottles: (index, centre x frac, base y, height)
    bs = bottles()
    for idx, cx, base, bh in L["bottles"]:
        b = bs[idx].resize((int(bs[idx].width * bh / bs[idx].height), bh), Image.LANCZOS)
        if base < max(q[2] for q in L["bottles"]):  # back row sits a touch outside the focal plane
            b = b.filter(ImageFilter.GaussianBlur(.8))
        x0 = int(w * cx - b.width / 2)
        alpha = b.getchannel("A")
        # soft shadow cast back onto the wall/counter
        sh = Image.new("L", (w, h), 0)
        sil = alpha.resize((int(b.width * 1.02), int(bh * .55)))
        sh.paste(sil, (x0 + 34, base - bh - 10))
        sh = sh.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * .10))
        img.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (w, h), 40)] * 3, sh)))
        # reflection on the laminate
        ref = b.transpose(Image.FLIP_TOP_BOTTOM)
        fade = Image.linear_gradient("L").resize((b.width, bh)).point(lambda v: int(max(0, 255 - v * 3.2) * .32))
        ra = Image.fromarray((np.asarray(ref.getchannel("A")).astype(np.float32) * np.asarray(fade) / 255).astype(np.uint8))
        ref.putalpha(ra)
        ref = ref.filter(ImageFilter.GaussianBlur(2.5))
        refc = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        refc.alpha_composite(ref, (x0, base - 2))
        refc.putalpha(Image.fromarray((np.asarray(refc.getchannel("A")) *
                                       (np.arange(h) < top_front)[:, None]).astype(np.uint8)))
        img.alpha_composite(refc)
        # contact shadow
        cs = Image.new("L", (w, h), 0)
        ImageDraw.Draw(cs).ellipse((x0 + b.width * .1, base - 12, x0 + b.width * .9, base + 2), fill=200)
        img.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (w, h), 18)] * 3, cs.filter(ImageFilter.GaussianBlur(5)))))
        img.alpha_composite(b, (x0, base - bh))

    # --- headline on a feathered light veil
    ty = L["title"]
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((-w * .15, ty - 270, w * 1.15, ty + 150), fill=238)
    veil = Image.new("RGBA", (w, h), (242, 243, 245, 255))
    veil.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(veil)
    d = ImageDraw.Draw(img)
    tracked(d, (w // 2, ty - 150), "OLAPLEX JUMBO BOTTLES", ht.sans(38, "SemiBold"), INK, 7)
    hero = ht.fit("Up to 30% off", ht.serif, 190, int(w * .88))
    d.text((w // 2, ty), "Up to 30% off", font=hero, fill=INK, anchor="ms")
    d.text((w // 2, ty + 70), "1 L shampoo & conditioner", font=ht.sans(36, "Medium"),
           fill=(60, 60, 64), anchor="ms")

    # --- footer on the cabinet front
    fy = L["footer"]
    d.text((w // 2, fy), "Shop online at chatters.ca", font=ht.sans(48, "Bold"), fill=(246, 246, 246), anchor="ms")
    d.text((w // 2, fy + 56), "Chatters Lawson Heights  ·  306-931-3010", font=ht.sans(32, "Medium"),
           fill=(196, 196, 198), anchor="ms")
    lg = ht.logo("white", 0.25)
    img.alpha_composite(lg, ((w - lg.width) // 2, fy + 90))

    # --- photo finish: fine grain + gentle vignette
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = 1 - .06 * (((xx - w / 2) / (w / 2)) ** 2 * .6 + ((yy - h * .45) / (h / 2)) ** 2 * .4)
    a = a * vig[..., None] + ndimage.gaussian_filter(np.random.default_rng(1).normal(0, 3.2, (h, w)), .55)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


FEED = dict(seed=11, blur=5, counter_back=900, counter_front=1060, title=330, footer=1160,
            bottles=[(1, .39, 985, 500), (3, .82, 985, 500), (0, .18, 1032, 535), (2, .61, 1032, 535)])
STORY = dict(seed=5, blur=5, counter_back=1290, counter_front=1500, title=560, footer=1610, drawer=1790,
             bottles=[(1, .39, 1400, 590), (3, .82, 1400, 590), (0, .18, 1468, 630), (2, .61, 1468, 630)])

if __name__ == "__main__":
    make(1080, 1350, FEED).save(f"{D}/CHATTERS_olaplex_jumbo_feed.jpg", quality=93)
    make(1080, 1920, STORY).save(f"{D}/CHATTERS_olaplex_jumbo_story.jpg", quality=93)
    print("ok")
