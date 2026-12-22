"""Lorne men's perm, trending before -> after reel (2026-11-29), Lorne rules (user 2026-11-23): slow camera,
show Lorne himself (2.7 s of his Ask-a-Stylist clip + portrait CTA), new music D/E/F only.
"Before" = the rod wrap (no pre-perm photo supplied). Stills pre-cropped to drop the client's profile, the mirror
reflection and background staff. Title "Elite Stylist" from the booking roster (facts.json).
"""
import os
import subprocess
import sys

from PIL import Image, ImageEnhance, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser(
    "~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
S = 1.30
SEG, t = [], 0.0
PLAN = [("wrap1", 2.6, "pan", None), ("wrap2", S, "pan", "The perm wrap"), ("wrap3", S, "pan", "The perm wrap"),
        ("after1", 2 * S, "pan", "After"), ("after2", S, "pan", "After"), ("after3", S, "pan", None),
        ("wrap2", S, "pan", "The perm wrap"), ("after1", S, "pan", "After"), ("CLIP", 2.6, "clip", None),
        ("after2", S, "pan", None), ("after3", S, "pan", None), ("after1", S, "pan", None)]
for k, d, m, lab in PLAN:
    SEG.append((t, t + d, k, m, lab))
    t += d
CTA_AT, TOTAL = t, t + 4.5
SEG.append((CTA_AT, TOTAL, "portrait", "cta", None))
FLASH_AT = SEG[3][0]
NC = len(os.listdir(f"{D}/src/clip"))
P = {f[:-4]: Image.open(f"{D}/src/{f}").convert("RGB") for f in os.listdir(f"{D}/src") if f.endswith(".jpg")}


def fade(t, a, b, f=0.2):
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


def text_img(text, y, size, alpha=190):
    img = ht.canvas()
    f = ht.fit(text, lambda s: ht.sans(s, "Bold"), size, int(W * .86))
    ht.shadow_text(img, (W // 2, int(H * y)), text, f, ht.TITLE_WHITE, blur=6, alpha=alpha)
    return img


def pan(img, e, k):
    iw, ih = img.size
    cw = min(iw, ih * W / H) * (0.96 - 0.04 * e)       # slow push-in
    ch = cw * H / W
    cx = iw / 2 + (1 if k % 2 else -1) * 0.03 * iw * (e - .5)
    x0 = min(max(cx - cw / 2, 0), iw - cw)
    y0 = min(max(ih * .45 - ch / 2, 0), ih - ch)
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def card(img, z, top=None, width=W, dim=0.7):
    bg = ImageEnhance.Brightness(img.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))).enhance(dim)
    w = int(width * z)
    h = int(img.height * w / img.width)
    fg = img.resize((w, h), Image.LANCZOS)
    bg.paste(fg, ((W - w) // 2, int(H * .45 - h / 2) if top is None else top))
    return bg


def meet():  # house title over the hook
    img = ht.canvas()
    cy = int(H * .30)
    f = ht.fit("Men's Perm", ht.serif, 130, int(W * .7))
    ht.shadow_text(img, (W // 2, cy), "Men's Perm", f, ht.TITLE_WHITE, blur=8, alpha=220)
    ht.shadow_text(img, (W // 2, cy + 90), "With Chatters", ht.script(112), ht.TITLE_WHITE, blur=6, alpha=220)
    return img


def cta():
    img = ht.canvas()
    lg = ht.logo("white", 0.42)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .88) - lg.height // 2))
    for txt, y, f in [("Book with Lorne", .70, ht.serif(104)), ("chatters.ca  ·  306-931-3010", .755, ht.sans(50, "Bold")),
                      ("Lawson Heights Mall, Saskatoon", .79, ht.sans(40, "Bold"))]:
        ht.shadow_text(img, (W // 2, int(H * y)), txt, f, ht.TITLE_WHITE, blur=7, alpha=210)
    return img


O = {"meet": meet(), "who": ht.lower("Lorne, Elite Stylist", "Chatters Lawson Heights", y=0.78), "cta": cta()}
LABELS = {k: text_img(k, .15, 78) for k in ("Before", "After", "The perm wrap")}
WHITE = Image.new("RGBA", (W, H), (255, 255, 255, 255))

out = f"{D}/CHATTERS_LORNE_perm_trend_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
for n in range(round(TOTAL * FPS)):
    tt = n / FPS
    i, (a, b, k, m, lab) = next((j, s) for j, s in enumerate(SEG) if s[0] <= tt + 1e-9 < s[1] or j == len(SEG) - 1)
    p = min(1, (tt - a) / (b - a))
    e = p * p * (3 - 2 * p)
    if m == "clip":
        n_ = min(NC, int((tt - a) * 30) + 1)
        im = Image.open(f"{D}/src/clip/{n_:04d}.jpg").convert("RGB")
        z = 1 - 0.03 * e
        fr = im.resize((W, H), Image.LANCZOS, box=(W * (1 - z) / 2, 0, W * (1 + z) / 2, H * z))
    elif m == "cta":
        fr = card(P[k], 0.72 + 0.03 * e, top=int(H * .08), width=980, dim=0.5)
    elif m == "card":
        fr = card(P[k], 1.0 + 0.04 * e)
    else:
        fr = pan(P[k], e, i)
    fr = fr.convert("RGBA")
    over(fr, O["meet"], 1.0 if tt < .3 else fade(tt, 0, SEG[0][1] - .05, .3))
    over(fr, O["who"], fade(tt, SEG[8][0] + .1, SEG[8][1] - .05))
    over(fr, O["cta"], fade(tt, CTA_AT + .2, TOTAL + 1, .35))
    if lab:
        over(fr, LABELS[lab], fade(tt, a + .05, b - .05, .12))
    d = tt - FLASH_AT
    flash = max(0.0, 1 + d / 0.07) if -0.07 < d < 0 else (2.718 ** (-d / 0.09) if 0 <= d < 0.4 else 0.0)
    over(fr, WHITE, min(1.0, flash) * 0.9)
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close()
ff.wait()
print(f"lorne perm: {len(SEG)} shots, {TOTAL:.2f}s, END_BEAT={CTA_AT*92/60:.2f}")
