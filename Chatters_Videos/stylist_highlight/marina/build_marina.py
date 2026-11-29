"""Marina Stylist Highlight "She Listens" (2026-11-29). Concept by the creative team, approved by gene with edits:
frame 1 = client B before | after split + "She listens."; slow camera only (pan <= 0.06, punch <= 2.5 %); no client-A
video and no white flash (already in the copper reel); A shown as a slow horizontal wipe; "Marina, Elite Stylist" from
3 s; both Phorest quotes verbatim (first name + last initial). Music-only D/E/F (own) + SILENT.
Sources: marina_before_after/src (B, 739x1600, crop bounds from that build), marina_colour_cut_style/src (A, background
people / sale signs / poster face softened exactly as in that build).
"""
import os
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
V = os.path.dirname(os.path.dirname(D))
sys.path.insert(0, os.path.expanduser(
    "~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = {i: Image.open(f"{V}/marina_before_after/src/p{i}.jpg").convert("RGB") for i in range(1, 7)}
BOUND = {1: (200, 0), 2: (0, 175), 4: (0, 130), 5: (0, 130), 6: (175, 0)}  # (xmin, ymin) from the B build
for i, (x0, y0) in BOUND.items():
    B[i] = B[i].crop((x0, y0, B[i].width, B[i].height))
SOFT = {"before_top": [(0, 0, 739, 140)], "after_left": [(0, 0, 739, 375), (650, 375, 739, 1000)],
        "after_right": [(0, 0, 739, 490)]}


def soften(img, boxes):
    m = Image.new("L", img.size, 0)
    for b in boxes:
        ImageDraw.Draw(m).rectangle(b, fill=255)
    return Image.composite(img.filter(ImageFilter.GaussianBlur(22)), img, m.filter(ImageFilter.GaussianBlur(14)))


A = {k: soften(Image.open(f"{V}/marina_colour_cut_style/src/{k}.jpg").convert("RGB"), b) for k, b in SOFT.items()}
TOTAL, CTA_AT = 24.0, 19.5
CORRINNE = "…Has great ideas to suit my hair and always listens to my hair concerns…"
JUDY = "Marina is very awesome at her job, she takes her time and is very knowledgeable. I enjoy our conversations as well."


def crop(img, ow, oh, e, cy=.45, drift=1, push=0.025):
    iw, ih = img.size
    cw = min(iw, ih * ow / oh) * (1 - push * e)
    ch = cw * oh / ow
    cx = iw / 2 + drift * 0.03 * iw * (e - .5)
    x0 = min(max(cx - cw / 2, 0), iw - cw)
    y0 = min(max(ih * cy - ch / 2, 0), ih - ch)
    return img.resize((ow, oh), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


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


def line(s, y, size, font="sans"):
    img = ht.canvas()
    f = ht.fit(s, ht.serif if font == "serif" else (lambda q: ht.sans(q, "Bold")), size, int(W * .86))
    ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=220)
    return img


def quote(text, who, width=24, size=66):
    img = ht.canvas()
    lines = textwrap.wrap(f"“{text}”", width)
    y = int(H * .50) - len(lines) * size * 0.62
    import math  # 5 drawn stars (the brand fonts have no star glyph)
    d = ImageDraw.Draw(img)
    for k in range(5):
        cx, cy, r = W // 2 + (k - 2) * 62, int(y - size * 1.3), 24
        pts = [(cx + (r if j % 2 == 0 else r * .45) * math.sin(j * math.pi / 5),
                cy - (r if j % 2 == 0 else r * .45) * math.cos(j * math.pi / 5)) for j in range(10)]
        d.polygon(pts, fill=ht.TITLE_WHITE + (240,))
    for k, ln in enumerate(lines):
        ht.shadow_text(img, (W // 2, int(y + k * size * 1.25)), ln, ht.serif(size), ht.TITLE_WHITE, blur=8, alpha=230)
    yb = int(y + len(lines) * size * 1.25 + 40)
    ht.shadow_text(img, (W // 2, yb), who, ht.sans(46, "Bold"), ht.TITLE_WHITE, blur=6, alpha=210)
    ht.shadow_text(img, (W // 2, yb + 110), "about Marina", ht.script(96), ht.TITLE_WHITE, blur=6, alpha=210)
    return img


O = {"listens": line("She listens.", .50, 140, "serif"), "who": ht.lower("Marina, Elite Stylist", "Chatters Lawson Heights", y=0.80),
     "b": line("Before", .12, 76), "a": line("After", .12, 76), "q1": quote(CORRINNE, "Corrinne D."),
     "q2": quote(JUDY, "Judy A.", width=26, size=60)}
cta = ht.endlogo()
for s, y, f in [("Book with Marina", .62, ht.serif(104)), ("chatters.ca  ·  306-931-3010", .68, ht.sans(50, "Bold")),
                ("Lawson Heights Mall, Saskatoon", .72, ht.sans(40, "Bold"))]:
    ht.shadow_text(cta, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=7, alpha=210)

out = f"{D}/CHATTERS_MARINA_stylist_highlight_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
for n in range(round(TOTAL * FPS)):
    t = n / FPS

    def e(a, b):
        p = min(1, max(0, (t - a) / (b - a)))
        return p * p * (3 - 2 * p)
    if t < 3.0:  # hook: B before | after
        fr = Image.new("RGB", (W, H))
        fr.paste(crop(B[1], W // 2, H, e(0, 3), push=0.02), (0, 0))
        fr.paste(crop(B[2], W // 2, H, e(0, 3), push=0.02), (W // 2, 0))
        ImageDraw.Draw(fr).rectangle((W // 2 - 2, 0, W // 2 + 1, H), fill=(255, 255, 255))
    elif t < 4.5:
        fr = crop(B[1], W, H, e(3.0, 4.5))
    elif t < 6.0:
        fr = crop(B[3], W, H, e(4.5, 6.0), drift=-1)
    elif t < 7.5:
        fr = crop(B[5], W, H, e(6.0, 7.5))
    elif t < 11.5:
        fr = ImageEnhance.Brightness(crop(B[2], W, H, e(7.5, 11.5), drift=-1)).enhance(0.72)
    elif t < 15.5:  # client A: slow horizontal wipe before -> after
        fr = crop(A["before_top"], W, H, e(11.5, 15.5), cy=.42)
        q = e(13.2, 14.8)
        x = int(W * q)
        if x > 0:
            fr.paste(crop(A["after_left"], W, H, e(11.5, 15.5), cy=.55).crop((0, 0, x, H)), (0, 0))
            if x < W:
                ImageDraw.Draw(fr).rectangle((x - 2, 0, x + 2, H), fill=(255, 255, 255))
    elif t < CTA_AT:
        fr = ImageEnhance.Brightness(crop(A["after_right"], W, H, e(15.5, CTA_AT), cy=.6)).enhance(0.72)
    else:
        fr = crop(B[6], W, H, e(CTA_AT, TOTAL), drift=-1)
    fr = fr.convert("RGBA")
    over(fr, O["listens"], 1.0 if t < .3 else fade(t, 0, 2.95))
    over(fr, O["b"], fade(t, 3.05, 4.45, .12) + fade(t, 11.55, 13.3, .12))
    over(fr, O["a"], fade(t, 4.55, 7.45, .12) + fade(t, 14.0, 15.45, .12))
    over(fr, O["who"], fade(t, 3.1, 7.45, .3))
    over(fr, O["q1"], fade(t, 7.6, 11.4, .35))
    over(fr, O["q2"], fade(t, 15.6, CTA_AT - .1, .35))
    over(fr, cta, fade(t, CTA_AT + .2, TOTAL + 1, .35))
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close()
ff.wait()
print(f"marina: {TOTAL}s, END_BEAT={CTA_AT * 92 / 60:.2f}")
