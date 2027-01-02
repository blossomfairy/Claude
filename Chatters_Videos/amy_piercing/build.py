"""Amy ear piercing, before/after: 2-slide post 1080x1350 and a 9 s reel. Photos unretouched; outputs and raw photos stay in the scratchpad."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageOps
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(D), "asma_silver"))
from build import X264, ov  # noqa: E402
S = "/tmp/claude-0/s/092276988535/scratchpad/pierce"; K = 1512 / 1500   # coordinates below are on a 1500 px wide photo
B, A1, A2 = (ImageOps.exif_transpose(Image.open(f"{S}/{n}.jpg")).convert("RGB") for n in ("b", "a1", "a2"))


def crop(im, x, y, w, W=1080, H=1920):
    return im.resize((W, H), Image.LANCZOS, box=(x * K, y * K, (x + w) * K, (y + w * H / W) * K))


def put(im, o): im = im.convert("RGBA"); im.alpha_composite(o); return im.convert("RGB")


s1 = Image.new("RGB", (1080, 1350), "white")
for im, x0, y0, left, t in ((B, 200, 0, 0, "Before"), (A2, 255, 135, 543, "After")):      # lobes level, label under each ear
    lab = ov([(1010, t, "se", 96)], 1350, dim=(800, 1120, .6)).crop((272, 0, 809, 1350)); s1.paste(put(crop(im, x0, y0, 740, 537, 1350), lab), (left, 0))
s1.save(f"{S}/out/post_1.jpg", quality=95, subsampling=0)
put(crop(A1, 0, 90, 1500, 1080, 1350), ov([(1065, "Ear piercing by Amy", "se", 92)], 1350, logo=(1180, .32), dim=(850, 1150, .6))).save(f"{S}/out/post_2.jpg", quality=95, subsampling=0)

if "post" in sys.argv: sys.exit()
DIM = (1180, 1480, .6)
T = [(0, 2.3, ov([(1390, "Before", "se", 150)], dim=DIM)), (2.6, 4.5, ov([(1390, "After", "se", 150)], dim=DIM)),
     (5.9, 9.1, ov([(1290, "Ear piercing by Amy", "se", 100)], logo=(1410, .34), dim=(1080, 1380, .65)))]
P = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30", "-i", "-"] + X264 + ["-movflags", "+faststart", f"{S}/out/SILENT.mp4"], stdin=subprocess.PIPE)
ease = lambda v: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, v)))
xs = np.arange(1080)
for n in range(270):
    t = n / 30; z = 1 - .012 * min(t, 4); w = ease((t - 2.2) / .6)
    if w < 1: f = crop(B, 645 - 500 * z, 672 - 672 * z, 1000 * z)
    if w > 0:
        p = ease((t - 4.2) / 1.9); q = 1 - .006 * max(0, t - 6.1)
        sx, sy, sw = 197 + 523.5 * (1 - z), 74 + 703 * (1 - z), 1047 * z           # same ear position as the before shot
        cw = sw + (740 * q - sw) * p; cx = sx + sw / 2 + (378 - sx - sw / 2) * p; top = sy + (1190 - .42 * 740 * q * 16 / 9 - sy) * p
        a = crop(A2, max(0, cx - cw / 2), top, cw)
        if w < 1:
            m = np.clip((w * 1200 - xs) / 120, 0, 1); f = Image.composite(a, f, Image.fromarray(np.repeat((m * 255).astype(np.uint8)[None], 1920, 0)))
        else: f = a
    for t0, t1, o in T:
        k = min(1, (t - t0) / .3 if t0 else 1, (t1 - t) / .25)
        if k > 0: o = o.copy(); o.putalpha(o.getchannel("A").point(lambda v: int(v * k))); f = put(f, o)
    P.stdin.write(f.tobytes())
P.stdin.close(); sys.exit(P.wait())
