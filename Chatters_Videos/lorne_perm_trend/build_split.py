"""Lorne men's perm v4 "Split Match" (gene concept #1, 2026-11-29): frame 1 = rods on top, curls below, "Same head."
(viral-playbook 1.5 s rule: show before + after together). Slow panel drift, the divider sweeps up so the curls take
the frame, "Rods in. Curls out.", "Lorne, Elite Stylist", CTA. No reused Lorne clip/portrait. Music-only D/E/F + SILENT.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser(
    "~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
P = {k: Image.open(f"{D}/src/{k}.jpg").convert("RGB") for k in ("wrap1", "wrap2", "wrap3", "after1", "after2", "after3")}
TOTAL, CTA_AT = 20.5, 16.0


def crop(img, ow, oh, e, cy=.45, drift=1):
    iw, ih = img.size
    cw = min(iw, ih * ow / oh) * (0.97 - 0.04 * e)
    ch = cw * oh / ow
    cx = iw / 2 + drift * 0.02 * iw * (e - .5)
    x0 = min(max(cx - cw / 2, 0), iw - cw)
    y0 = min(max(ih * cy - ch / 2, 0), ih - ch)
    return img.resize((ow, oh), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def split(top, bot, e, line_y=H // 2):
    fr = crop(P[bot], W, H, e, drift=-1)                      # curls fill the frame underneath
    if line_y > 0:
        fr.paste(crop(P[top], W, H // 2, e).crop((0, H // 2 - line_y, W, H // 2)), (0, 0))
        ImageDraw.Draw(fr).rectangle((0, line_y - 3, W, line_y + 3), fill=(255, 255, 255))
    return fr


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


def txt(s, y, size, font="serif"):
    img = ht.canvas()
    f = ht.fit(s, ht.serif if font == "serif" else (lambda q: ht.sans(q, "Bold")), size, int(W * .86))
    ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=220)
    return img


O = {"same": txt("Same head.", .515, 120), "rods": txt("Rods in.", .08, 84, "sans"), "curls": txt("Curls out.", .58, 84, "sans"),
     "rc": txt("Rods in. Curls out.", .16, 84, "sans"), "who": ht.lower("Lorne, Elite Stylist", "Chatters Lawson Heights", y=0.80)}
cta = ht.endlogo()
for s, y, f in [("Book with Lorne", .62, ht.serif(104)), ("chatters.ca  ·  306-931-3010", .68, ht.sans(50, "Bold")),
                ("Lawson Heights Mall, Saskatoon", .72, ht.sans(40, "Bold"))]:
    ht.shadow_text(cta, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=7, alpha=210)

out = f"{D}/CHATTERS_LORNE_perm_split_SILENT.mp4"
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
    if t < 3.5:
        fr = split("wrap1", "after1", e(0, 3.5))
    elif t < 7.0:
        fr = split("wrap3", "after3", e(3.5, 7.0))
    elif t < 11.0:  # divider sweeps up: the curls take the frame
        q = e(8.6, 10.6)
        fr = split("wrap2", "after2", e(7.0, 11.0), line_y=int(H // 2 * (1 - q)))
    elif t < CTA_AT:
        fr = crop(P["after1"], W, H, e(11.0, CTA_AT))
    else:
        fr = crop(P["after3"], W, H, e(CTA_AT, TOTAL))
    fr = fr.convert("RGBA")
    over(fr, O["same"], 1.0 if t < .3 else fade(t, 0, 3.45, .25))
    over(fr, O["rods"], fade(t, 3.6, 8.5))
    over(fr, O["curls"], fade(t, 3.6, 8.5))
    over(fr, O["rc"], fade(t, 11.0, CTA_AT - .1, .3))
    over(fr, O["who"], fade(t, 11.2, CTA_AT - .1, .3))
    over(fr, cta, fade(t, CTA_AT + .2, TOTAL + 1, .35))
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close()
ff.wait()
print(f"split: {TOTAL}s, END_BEAT={CTA_AT * 92 / 60:.2f}")
