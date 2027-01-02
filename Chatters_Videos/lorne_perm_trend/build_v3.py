"""Lorne men's perm v3 (2026-11-29): "Guess the result" format, no reused Lorne clip or portrait (user: v2 repeated
the highlight). Hook = the pink rod wrap with a 3-2-1 countdown, a wipe reveal to the curls, then Lorne's verified
perm-care tip as on-screen text (teaching = our best-performing content), "Lorne, Elite Stylist" lower third,
"Book with Lorne" end card over the curls. Slow camera, music-only D/E/F. Stills = safe crops in src/.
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
# (start, end, still, wipe_to | None)
SEG = [(0.0, 3.9, "wrap1", None), (3.9, 5.9, "wrap2", "after1"), (5.9, 7.2, "after1", None), (7.2, 8.5, "after2", None),
       (8.5, 9.8, "after3", None), (9.8, 12.1, "after2", None), (12.1, 14.4, "after3", None), (14.4, 15.7, "wrap3", None),
       (15.7, 17.0, "after1", None), (17.0, 21.5, "after2", None)]
TOTAL, CTA_AT = 21.5, 17.0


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


def txt(lines, y, size, font="sans"):
    img = ht.canvas()
    for k, (s, sz) in enumerate(lines):
        f = ht.fit(s, (lambda q: ht.sans(q, "Bold")) if font == "sans" else ht.serif, sz, int(W * .86))
        ht.shadow_text(img, (W // 2, int(H * y) + k * int(sz * 1.25)), s, f, ht.TITLE_WHITE, blur=7, alpha=210)
    return img


def pan(img, e, k):
    iw, ih = img.size
    cw = min(iw, ih * W / H) * (0.97 - 0.04 * e)
    ch = cw * H / W
    cx = iw / 2 + (1 if k % 2 else -1) * 0.025 * iw * (e - .5)
    x0 = min(max(cx - cw / 2, 0), iw - cw)
    y0 = min(max(ih * .45 - ch / 2, 0), ih - ch)
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


O = {
    "guess": txt([("Guess the result", 96), ("Men's perm by Lorne", 54)], .16, 96, "serif"),
    "n": {n: txt([(str(n), 260)], .52, 260, "serif") for n in (3, 2, 1)},
    "tiphead": txt([("Lorne's perm-care rule", 64)], .16, 64),
    "tip1": txt([("1. Don't wash it", 74), ("for 72 hours", 74)], .70, 74),
    "tip2": txt([("2. Flat overnight?", 74), ("Wet it completely", 74), ("to bring the curl back", 74)], .66, 74),
    "label_b": txt([("Before", 78)], .15, 78), "label_a": txt([("After", 78)], .15, 78),
    "who": ht.lower("Lorne, Elite Stylist", "Chatters Lawson Heights", y=0.78),
}
cta = ht.endlogo()
for s, y, f in [("Book with Lorne", .62, ht.serif(104)), ("chatters.ca  ·  306-931-3010", .68, ht.sans(50, "Bold")),
                ("Lawson Heights Mall, Saskatoon", .72, ht.sans(40, "Bold"))]:
    ht.shadow_text(cta, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=7, alpha=210)

out = f"{D}/CHATTERS_LORNE_perm_trend_v3_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
for n in range(round(TOTAL * FPS)):
    t = n / FPS
    i, (a, b, k, wipe) = next((j, s) for j, s in enumerate(SEG) if s[0] <= t < s[1] or j == len(SEG) - 1)
    p = min(1, (t - a) / (b - a))
    e = p * p * (3 - 2 * p)
    fr = pan(P[k], e, i)
    if wipe:  # wipe reveal: line sweeps left->right 0.4..1.2 s into the shot
        q = min(1, max(0, (t - a - 0.4) / 0.8))
        q = q * q * (3 - 2 * q)
        x = int(W * q)
        if x > 0:
            fr.paste(pan(P[wipe], 0, 1).crop((0, 0, x, H)), (0, 0))
            if x < W:
                ImageDraw.Draw(fr).rectangle((x - 3, 0, x + 3, H), fill=(255, 255, 255))
    fr = fr.convert("RGBA")
    over(fr, O["guess"], 1.0 if t < .3 else fade(t, 0, 3.85, .25))
    for j, num in enumerate((3, 2, 1)):
        over(fr, O["n"][num], fade(t, j * 1.3, j * 1.3 + 1.25, .12))
    over(fr, O["label_b"], fade(t, 4.0, 4.5, .1))
    over(fr, O["label_a"], fade(t, 5.1, 7.1, .15))
    over(fr, O["tiphead"], fade(t, 9.8, 14.35, .25))
    over(fr, O["tip1"], fade(t, 9.9, 12.05, .2))
    over(fr, O["tip2"], fade(t, 12.15, 14.35, .2))
    over(fr, O["label_b"], fade(t, 14.45, 15.65, .1))
    over(fr, O["label_a"], fade(t, 15.75, 16.95, .1))
    over(fr, O["who"], fade(t, 14.45, 16.95, .2))
    over(fr, cta, fade(t, CTA_AT + .2, TOTAL + 1, .35))
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close()
ff.wait()
print(f"v3: {len(SEG)} shots, {TOTAL}s, END_BEAT={CTA_AT * 92 / 60:.2f}")
