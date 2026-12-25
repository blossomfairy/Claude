"""bw_v4 plate: Adobe Stock 137784968 (free, isGenTech=false): white ceramic mosaic tile wall + grey-white marble
vanity top. No windows, no people, no wood. Scaled x0.6 so the counter's back edge sits at y=1150 and the front lip at
y~1558; wall gets a gentle depth-of-field blur (stronger towards the top), below the lip a soft cool-grey cabinet front.
usage: make_plate.py src.jpg out.png"""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, out = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
SB, SF, BACK = 2225, 2905, 1150          # source back edge / front lip rows; target back edge
im = Image.open(src).convert("RGB")
s = .6
im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
top = BACK - round(SB * s)
x0 = (im.width - W) // 2 + 120
crop = im.crop((x0, 0, x0 + W, im.height))
plate = Image.new("RGB", (W, H), (236, 237, 239))
plate.paste(crop, (0, top))
a = np.asarray(plate, np.float32)
# depth of field on the wall: blend towards strong blur higher up (wall is behind the products)
b1 = np.asarray(plate.filter(ImageFilter.GaussianBlur(3)), np.float32)
b2 = np.asarray(plate.filter(ImageFilter.GaussianBlur(9)), np.float32)
y = np.arange(H, dtype=np.float32)[:, None, None]
k = np.clip((BACK - y) / 900, 0, 1)
wall = b1 * (1 - k) + b2 * k
cm = np.clip((y - BACK + 10) / 20, 0, 1)          # counter stays crisp-ish (light blur only)
a = wall * (1 - cm) + (a * .4 + b1 * .6) * cm
# lift + neutralise: bright, clean, slightly cool
a = a * 1.03 + 4
a[..., 2] += 2
lip = BACK + round((SF - SB) * s) + round(128 * s)   # bottom of the slab edge
c = np.array([214, 217, 222], np.float32)
for yy in range(lip, H):
    t = (yy - lip) / max(1, H - lip)
    a[yy] = c * (1 - .18 * t)
# soft top-down light falloff + gentle vignette
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
v = 1 - .06 * (((xx - W * .45) / W) ** 2 * 2 + ((yy - H * .45) / H) ** 2 * 1.4)
a *= v[..., None]
Image.fromarray(np.uint8(np.clip(a, 0, 255))).filter(ImageFilter.GaussianBlur(.6)).save(out)
print(out, "top", top, "lip", lip)
