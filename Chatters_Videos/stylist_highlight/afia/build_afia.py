"""Afia Stylist Spotlight (2026-12-13). Natural look: Afia's own salon footage, straight cuts, no flashes,
one soft push per shot, plain shadowed text for the 3 client reviews (verbatim; house style bans pills/boxes), portrait last with the CTA.
Sources (src/): Afia's 5 reels from the user (burned-in text cropped out) + studio portrait. Client faces cropped out;
background people at the next chair softened. Afia = Senior Stylist (online booking roster)."""
import math
import os
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
SW, SH = 720, 1280
CTA_AT, TOTAL = 18.7, 24.0
WORK, WASH, GREY, BLUE, COPPER = "b64c3e8f", "b64c3e8f", "cc65f005", "1d328e51", "df78bc27"
# (start, end, src, src_t0, crop x0,y0,x1,y1 as fractions | ("card", box), soften boxes in crop fractions, label)
SEG = [
    (0.0, 3.2, "portrait", 1, None, [], None),                           # open on Afia herself (close crop), full-bleed
    (3.2, 4.1, WASH, 3.65, (0, .35, .65, 1.0), [], None),               # rinse, Afia's hands + wet curls
    (4.1, 5.7, GREY, 1.4, (0, .29, .71, 1.0), [], "Before"),           # grey roots
    (5.7, 7.6, GREY, 3.5, (0, .29, .71, 1.0), [], "After"),
    (7.6, 9.0, BLUE, 0.1, (.08, .33, .58, .83), [], "Before"),   # brassy yellow
    (9.0, 12.6, BLUE, 2.6, (.08, .33, .58, .83), [], "After"),   # neon blue + green
    (12.6, 15.1, COPPER, 4.1, (0, .2, .6, .8), [], None),             # dimensional highlights + soft curls
    (15.1, 17.6, COPPER, 10.5, (.33, 0, .93, .60), [], None),
    (17.6, 18.7, WASH, 19.0, (.20, .30, .90, 1.0), [], None),            # finished blowout, back view
    (18.7, TOTAL, "portrait", 0, None, [], None),
]
REVIEWS = [  # verbatim (user, 2026-12-13); stars only where a rating was given
    (5.85, 7.55, "Excellent", "A W", 0),
    (9.3, 12.55, "Had to get my son hair shave and she did a very good job", "Janet S.", 5),
    (12.9, 17.55, "My stylist aimed to please. She told me how she was going to cut my hair. "
                  "She also gave me styling tips which I appreciated.", "Lorna T.", 5),
]


def fade(t, a, b, f=0.25):
    if t < a or t > b:
        return 0.0
    return max(0.0, min(1.0, (t - a) / f, (b - t) / f))


def over(fr, ov, a):
    if a <= 0:
        return
    if a < 1:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(ov)


def stars(d, cx, cy, n, r=20, gap=50):
    for k in range(n):
        x = cx + (k - (n - 1) / 2) * gap
        d.polygon([(x + (r if j % 2 == 0 else r * .45) * math.sin(j * math.pi / 5),
                    cy - (r if j % 2 == 0 else r * .45) * math.cos(j * math.pi / 5)) for j in range(10)],
                  fill=(255, 214, 110, 255))


def scrim(img, y0, y1, a=120):
    """feathered dark wash behind text (no hard edges, so no box look)"""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def review(text, who, n):
    """Plain shadowed text over the footage (house style: no pills/boxes)."""
    img = ht.canvas()
    size = 58 if len(text) > 60 else 66
    lines = textwrap.wrap(f"\u201c{text}\u201d", 26 if size == 58 else 24)
    lh = int(size * 1.28)
    y = int(H * .76) - len(lines) * lh
    scrim(img, y - 110, y + len(lines) * lh + 150)
    if n:
        stars(ImageDraw.Draw(img), W // 2, y - 40, n)
    for ln in lines:
        ht.shadow_text(img, (W // 2, y + lh), ln, ht.serif(size), ht.TITLE_WHITE, blur=9, alpha=235)
        y += lh
    ht.shadow_text(img, (W // 2, y + lh + 10), f"\u2014 {who}", ht.sans(40, "SemiBold"), ht.TITLE_WHITE, blur=7, alpha=230)
    return img


def small_label(text):
    img = ht.canvas()
    scrim(img, H * .11, H * .20, 100)
    ht.shadow_text(img, (W // 2, int(H * .17)), text, ht.serif(84), ht.TITLE_WHITE, blur=8, alpha=200)
    return img


def intro():
    img = ht.canvas()
    ht.shadow_text(img, (W // 2, int(H * .74)), "Meet Afia", ht.serif(120), ht.TITLE_WHITE, blur=8, alpha=170)
    ht.shadow_text(img, (W // 2, int(H * .74) + 80), "Senior Stylist · Chatters Lawson Heights",
                   ht.sans(42, "SemiBold"), ht.TITLE_WHITE, blur=5, alpha=140)
    return img


def cta():
    img = ht.canvas()
    for txt, y, f in [("Book with Afia", .665, ht.serif(110)), ("Senior Stylist", .705, ht.sans(46, "SemiBold")),
                      ("chatters.ca  ·  306-931-3010", .755, ht.sans(46, "Bold")),
                      ("Lawson Heights Mall, Saskatoon", .79, ht.sans(40, "SemiBold"))]:
        ht.shadow_text(img, (W // 2, int(H * y)), txt, f, ht.TITLE_WHITE, blur=8, alpha=200)
    lg = ht.logo("white", 0.38)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .86) - lg.height // 2))
    return img


def soften(img, boxes):
    for x0, y0, x1, y1 in boxes:
        b = tuple(int(v) for v in (x0 * img.width, y0 * img.height, x1 * img.width, y1 * img.height))
        reg = img.crop(b).filter(ImageFilter.GaussianBlur(28))
        m = Image.new("L", reg.size, 0)
        ImageDraw.Draw(m).rectangle((12, 12, reg.width - 12, reg.height - 12), fill=255)
        img.paste(reg, b[:2], m.filter(ImageFilter.GaussianBlur(10)))
    return img


def frames(src, t0, n):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{D}/src/{src}.mp4", "-frames:v", str(n),
                          "-vf", f"fps={FPS},scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(SW * SH * 3)
        if len(b) == SW * SH * 3:
            last = Image.frombytes("RGB", (SW, SH), b)
        yield last
    p.stdout.close()
    p.wait()


def push(img, box, z):
    """crop box (pixels) scaled to WxH with a z push-in about its centre."""
    x0, y0, x1, y1 = box
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / z, (y1 - y0) / z
    return img.resize((W, H), Image.LANCZOS, box=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))


def card(img, box, z):
    x0, y0, x1, y1 = (int(v) for v in box)
    fg = img.crop((x0, y0, x1, y1))
    bg = img.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(45)).point(lambda v: int(v * .55))
    w = int(W * z)
    h = int(fg.height * w / fg.width)
    bg.paste(fg.resize((w, h), Image.LANCZOS), ((W - w) // 2, int(H * .40 - h / 2)))
    return bg


PORT = Image.open(f"{D}/src/portrait.jpg").convert("RGB")
O = {"intro": intro(), "cta": cta(), "Before": small_label("Before"), "After": small_label("After")}
RV = [(a, b, review(t, w, n)) for a, b, t, w, n in REVIEWS]

out = f"{D}/CHATTERS_AFIA_stylist_spotlight_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
n_total = 0
for a, b, src, t0, crop, soft, lab in SEG:
    n = round(b * FPS) - round(a * FPS)
    gen = frames(src, t0, n) if src != "portrait" else iter([PORT] * n)
    for i, img in enumerate(gen):
        tt = (round(a * FPS) + i) / FPS
        p = i / max(1, n - 1)
        e = p * p * (3 - 2 * p)
        if src == "portrait":
            pw, ph = PORT.size
            if t0:  # opening: head-and-shoulders crop, slow push
                cw = pw * .80
                fr = push(PORT, ((pw - cw) / 2, 0, (pw + cw) / 2, cw * H / W), 1.0 + 0.025 * e)
            else:
                cw = ph * W / H
                fr = push(PORT, ((pw - cw) / 2, 0, (pw + cw) / 2, ph), 1.0 + 0.025 * e)
        elif crop[0] == "card":
            bx = crop[1]
            fr = card(img, (bx[0] * SW, bx[1] * SH, bx[2] * SW, bx[3] * SH), 1.0 + 0.02 * e)
        else:
            x0, y0, x1, y1 = crop
            if soft:
                img = soften(img.copy(), [(x0 + (x1 - x0) * u0, y0 + (y1 - y0) * v0, x0 + (x1 - x0) * u1,
                                           y0 + (y1 - y0) * v1) for u0, v0, u1, v1 in soft])
            fr = push(img, (x0 * SW, y0 * SH, x1 * SW, y1 * SH), 1.0 + 0.02 * e)
        fr = fr.convert("RGBA")
        over(fr, O["intro"], fade(tt, 0.15, 3.15, .3))
        if lab:
            over(fr, O[lab], fade(tt, a + .05, b - .03, .15))
        for ra, rb, im in RV:
            over(fr, im, fade(tt, ra, rb, .2))
        over(fr, O["cta"], fade(tt, CTA_AT + .3, TOTAL + 1, .4))
        ff.stdin.write(fr.convert("RGB").tobytes())
        n_total += 1
ff.stdin.close()
ff.wait()
print(f"afia: {len(SEG)} shots, {n_total} frames, {n_total / FPS:.2f}s")
