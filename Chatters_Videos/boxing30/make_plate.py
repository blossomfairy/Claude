"""Boxing30 plate: Adobe Stock 303402011 (free, isGenTech=false: silver-white bokeh + white quartz marble table; no windows,
no people, no brown). Scaled so the table's back edge sits at y=1150 and the front lip at y=1440 (the product bases in
build_video.py stand on the surface); top extended with a mirrored, blurred band; below the lip a soft grey counter front."""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, out = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
BACK, FRONT, SB, SF = 1150, 1440, 2080, 2814
im = Image.open(src).convert("RGB")
s = (FRONT - BACK) / (SF - SB)
im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
top = BACK - round(SB * s)
x0 = 160
plate = Image.new("RGB", (W, H))
plate.paste(im.crop((x0, 0, x0 + W, im.height)), (0, top))
band = im.crop((x0, 0, x0 + W, top)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(18))
plate.paste(band, (0, 0))
bot = top + im.height
a = np.asarray(plate, np.float32)
y0 = min(bot, H) - 6
c = a[y0 - 4:y0].mean((0, 1))
for y in range(y0, H):
    k = (y - y0) / max(1, H - y0)
    a[y] = c * (1 - .38 * k)
seam = slice(top - 40, top + 40)  # soften the extension seam
pl = Image.fromarray(np.uint8(np.clip(a, 0, 255)))
blur = pl.filter(ImageFilter.GaussianBlur(14))
m = Image.new("L", (W, H), 0)
m.paste(255, (0, seam.start, W, seam.stop))
pl = Image.composite(blur, pl, m.filter(ImageFilter.GaussianBlur(20)))
pl.save(out)
print(out, "top", top, "bottom", bot)
