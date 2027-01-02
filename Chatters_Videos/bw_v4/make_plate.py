"""bw_v4 plate: bathroom countertop. Adobe Stock 491681468 (white vertical tile + marble top) and 313378127 (potted
plant), both free, isGenTech=false. No windows, no wood, no people. Wall tiles are scaled down to a slim vertical format,
the gold marble vein is muted to grey, the plant sits out of focus at the back right.
Folded towels (197101866, free, recoloured blue -> blush) sit back left.
usage: make_plate.py tile.jpg plant_cut.png towel_cut.png out.png"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, BACK = 1080, 1920, 1150
SB, SF, SL = 2408, 3130, 3288              # source rows: counter back edge, front lip top, front lip bottom
src = Image.open(sys.argv[1]).convert("RGB")
plate = Image.new("RGB", (W, H))
# wall: slim tiles; the row between two grout lines (745..1850) repeats upwards
k = .30
wall = src.crop((0, 0, src.width, SB - 6))
wall = wall.resize((round(wall.width * k), round(wall.height * k)), Image.LANCZOS)
g0, g1 = round(745 * k), round(1850 * k)
y = BACK - (wall.height - g0)
plate.paste(wall.crop((200, g0, 200 + W, wall.height)), (0, y))
while y > 0:
    y -= g1 - g0
    plate.paste(wall.crop((200, g0, 200 + W, g1)), (0, y))
a = np.asarray(plate.filter(ImageFilter.GaussianBlur(3.2)), np.float32)
grey = a.mean(2, keepdims=True)
a = (grey * .8 + a * .2) * np.array([.975, .985, .99])
plate = Image.fromarray(np.uint8(np.clip(a, 0, 255)))
# plant, out of focus
pl = Image.open(sys.argv[2]).convert("RGBA")
pl.putalpha(pl.getchannel("A").filter(ImageFilter.MinFilter(7)))
pw = 560
pl = pl.resize((pw, round(pl.height * pw / pl.width)), Image.LANCZOS)
px, py = 735, 1222 - pl.height
top = src.crop((300, SB, 300 + round(W / .565), src.height)).resize((W, round((src.height - SB) * .565)), Image.LANCZOS)
t = np.asarray(top, np.float32)
tg = t.mean(2, keepdims=True)
t = (tg * .92 + t * .08) * np.array([.985, .99, 1.0])       # vein -> soft grey
plate.paste(Image.fromarray(np.uint8(np.clip(t, 0, 255))).filter(ImageFilter.GaussianBlur(.8)), (0, BACK))
lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
sh = Image.new("L", (W, H), 0)
cx = px + pw * .53
ImageDraw.Draw(sh).ellipse((cx - 80, 1206, cx + 110, 1236), fill=120)
blk = Image.new("RGBA", (W, H), (60, 64, 70, 0))
blk.putalpha(sh.filter(ImageFilter.GaussianBlur(12)))
lay.alpha_composite(blk)
lay.alpha_composite(pl, (px, py))
tw = Image.open(sys.argv[3]).convert("RGBA")
tw = tw.resize((440, round(tw.height * 440 / tw.width)), Image.LANCZOS)
ts = Image.new("RGBA", (W, H), (60, 64, 70, 0))
tm = Image.new("L", (W, H), 0)
ty = 1292 - tw.height
tm.paste(tw.getchannel("A").point(lambda v: int(v * .6)), (-86, ty + 10))
ts.putalpha(tm.filter(ImageFilter.GaussianBlur(9)))
towel = Image.new("RGBA", (W, H), (255, 255, 255, 0))
towel.alpha_composite(ts)
towel.alpha_composite(tw, (0, ty), (90, 0))
# blur premultiplied, so the leaves get no pale fringe
b = np.asarray(lay, np.float32)
al = b[..., 3:] / 255
rgb = np.dstack([np.asarray(Image.fromarray((b[..., c] * al[..., 0]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)),
                            np.float32) for c in range(3)])
ab = np.asarray(Image.fromarray(np.uint8(al[..., 0] * 255)).filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] / 255
p = np.asarray(plate, np.float32) * (1 - ab) + rgb
# soft shade where the wall meets the counter; plain white cabinet front below the slab
yy = np.arange(H, dtype=np.float32)[:, None, None]
p *= 1 - .10 * np.exp(-np.abs(yy - BACK) / 22)
tp = Image.fromarray(np.uint8(np.clip(p, 0, 255))).convert("RGBA")
tp.alpha_composite(towel.filter(ImageFilter.GaussianBlur(1.6)))
p = np.asarray(tp.convert("RGB"), np.float32)
lip = BACK + round((SL - SB) * .565)
f = np.clip((yy - lip) / 1.5, 0, 1)
front = np.array([222, 225, 228], np.float32) * (1 - .30 * np.exp(-np.maximum(yy - lip, 0) / 38)) * (1 - .10 * (yy - lip).clip(0) / 300)
p = p * (1 - f) + front * f
Image.fromarray(np.uint8(np.clip(p, 0, 255))).save(sys.argv[4])
print("front lip", BACK + round((SF - SB) * .565), "slab bottom", lip, "wall mean", p[250:900, :700].mean((0, 1)).round())
