"""Plate: the real Chatters Lawson Heights "happy" wall over a grey station counter.
Words are real lettering cut from in-house footage (lorne_perm_trend/src/lorne_ask_a_stylist.mp4, t=1 s), re-laid in the
wall's own staggered pattern (no tile repeats), on neutral cool white (no beige), with panel seams like the real backdrop.
Counter = the grey stone-look station top seen in gabby_colour_cut_style/src/p1.jpg. Writes wall plate + counter mask.
"""
import os
import random
import subprocess

import numpy as np
from PIL import Image, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
W, H, K = 1080, 1920, 1.30
HORIZON = 1400  # wall meets counter
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", f"{D}/../lorne_perm_trend/src/lorne_ask_a_stylist.mp4",
                      "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3).astype(np.float32).mean(2)
BOX = [(275, 140, 430, 250), (560, 140, 725, 220), (115, 320, 268, 385), (725, 285, 900, 370),
       (140, 620, 292, 705), (745, 615, 882, 692), (52, 1652, 200, 1714)]
stamps = []
for x0, y0, x1, y1 in BOX:
    c = fr[y0 - 30:y1 + 30, x0 - 30:x1 + 30]
    bg = np.asarray(Image.fromarray(np.uint8(c)).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(12)), np.float32)
    v = c / np.maximum(bg, 1)
    a = np.clip((0.86 - v) / 0.42, 0, 1)[30:-30, 30:-30]
    m = Image.fromarray(np.uint8(a * 255))
    stamps.append(m.resize((int(m.width * K), int(m.height * K)), Image.LANCZOS))

random.seed(7)
ink = np.zeros((H, W), np.float32)
pitch, step, stag = int(165 * K), int(310 * K), int(155 * K)
last = -1
for r in range(-1, H // pitch + 2):
    off = (stag if r % 2 else 0) - 120
    for c in range(-1, W // step + 2):
        k = random.choice([i for i in range(len(stamps)) if i != last])
        last = k
        s = np.asarray(stamps[k], np.float32) / 255
        x = off + c * step + random.randint(-18, 18) - s.shape[1] // 2
        y = r * pitch + random.randint(-12, 12) - s.shape[0] // 2
        xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + s.shape[1], W), min(y + s.shape[0], H)
        if xa < xb and ya < yb:
            ink[ya:yb, xa:xb] = np.maximum(ink[ya:yb, xa:xb], s[ya - y:yb - y, xa - x:xb - x])
for sx in (196, 922):  # panel seams
    ink[:, sx:sx + 3] = np.maximum(ink[:, sx:sx + 3], 0.55)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
light = 1.0 - 0.07 * ((xx - W * .5) / W) ** 2 * 4 - 0.06 * (yy / H) - 0.03 * ((yy - H * .3) / H) ** 2 * 4
wall = np.array([241, 242, 244], np.float32)[None, None] * light[..., None]
a = ink[..., None] * 0.70  # ink toward charcoal
wall = wall * (1 - a) + np.array([44, 44, 46], np.float32) * a
ao = np.clip((yy - (HORIZON - 70)) / 70, 0, 1) ** 2 * 0.10  # soft shade where wall meets counter
wall *= (1 - ao)[..., None]

rng = np.random.default_rng(3)
def noise(sd, blur):
    n = Image.fromarray(np.uint8(np.clip(128 + rng.normal(0, sd, (H, W)), 0, 255))).filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(n, np.float32) - 128


speck = noise(22, 1.0) * 0.35 + noise(60, 9) * 0.5 + noise(90, 28) * 0.6  # stone-look grain + mottling
depth = np.clip((yy - HORIZON) / (H - HORIZON), 0, 1)
counter = (150 + 26 * (1 - depth) ** 2 - 8 * ((xx - W * .5) / W) ** 2 * 4 + speck)[..., None] * np.array([1.0, 1.003, 1.012])[None, None]
out = np.where((yy >= HORIZON)[..., None], counter, wall)
edge = np.abs(yy - HORIZON) < 2  # crisp back edge of the counter
out[edge] = out[edge] * 0.9
img = Image.fromarray(np.uint8(np.clip(out, 0, 255)))
img.filter(ImageFilter.GaussianBlur(4.6)).save(f"{S}/steals_plate.png")
print("plate ok", HORIZON)
