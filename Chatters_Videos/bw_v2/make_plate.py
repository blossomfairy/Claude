"""Station plate from a real Lawson Heights photo (asma_flash_sale/src/p3_station.jpg): (pale wall and black panels
are replaced by the tile, see below), grey tile backsplash, grey counter, black cabinets with bar handles.
Retouch: the client (hair, cape) and all counter clutter are removed. The wall behind the head is rebuilt from the
clean wall rows above it (panel edges followed along their slant); the backsplash, counter and cabinets are rebuilt
by tiling clean patches of the same photo along their rows. Then the bands are mapped into a portrait plate and
depth-blurred like a phone shot focused on the counter. No faces, no people, no reflections, no posters."""
import sys
import numpy as np
from PIL import Image, ImageFilter

SRC = "/home/user/Claude/Chatters_Videos/asma_flash_sale/src/p3_station.jpg"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/092276988535/scratchpad/a2/plate.png"
a = np.asarray(Image.open(SRC).convert("RGB"), np.float32)
H0, W0 = a.shape[:2]
xs0 = np.arange(W0, dtype=np.float32)

# ---- wall rows 0..483: rebuild everything from x 440 to 1180 below y 196 from the row band 186..196
ref = a[186:197].mean(0)
lw = a[:, 40:380].mean(1).mean(1)                       # clean wall brightness per row (left side)
def knots(y):
    return [0, 400 + .165 * y, 518 + .055 * y, 1055 - .053 * y, 1150 - .095 * y, W0 - 1]
k0 = knots(191)
f = a.copy()
for y in range(196, 484):
    src_x = np.interp(xs0, knots(y), k0)
    row = np.stack([np.interp(src_x, xs0, ref[:, c]) for c in range(3)], 1)
    row *= lw[y] / lw[191]
    w = np.clip((xs0 - 430) / 20, 0, 1) * np.clip((1190 - xs0) / 20, 0, 1)
    f[y] = f[y] * (1 - w[:, None]) + row * w[:, None]
# soft wall/tile join
def tile_rows(patch, n, mirror_v=True):
    rows = [patch[i % len(patch)] if not mirror_v or (i // len(patch)) % 2 == 0 else patch[len(patch) - 1 - i % len(patch)]
            for i in range(n)]
    return np.stack(rows)
def tile_x(rows, x0, mirror=True):
    w = rows.shape[1]
    i = (np.arange(W0) - x0) % (2 * w if mirror else w)
    if mirror:
        i = np.where(i < w, i, 2 * w - 1 - i)
    return rows[:, i]
tile = a[500:600, 60:240]                               # clean backsplash patch
# the grey tile runs the full height above the counter: no pale wall, nothing that can read as a window
# laid as staggered courses (no mirrored repeats): each course is the real patch stretched along its streaks,
# taken at a different offset, with a faint grout joint between courses and between tiles
rng = np.random.default_rng(7)
long = np.asarray(Image.fromarray(np.uint8(tile)).resize((540, 125), Image.BICUBIC), np.float32)
CH = 125
top = 735 - CH * 6
for c in range(6):
    y0 = top + c * CH
    off = int(rng.integers(0, 540))
    course = tile_x(long, off, False) * rng.uniform(.97, 1.03)
    jx = (np.arange(W0) + off) % 540
    course[:, jx < 3] *= .82                               # vertical joint
    course[:3] *= .8                                      # horizontal joint
    ys = slice(max(0, y0), y0 + CH)
    f[ys] = course[ys.start - y0:]
ctr = a[818:836, 20:430]                                # clean counter top
cm = ctr.mean((0, 1), keepdims=True)[0][None].repeat(W0, 1)
back = np.linspace(.86, 1.0, 83)[:, None, None]         # soft shade under the backsplash
f[735:818] = np.repeat(cm, 83, 0) * back
f[818:836] = np.repeat(ctr.mean(1, keepdims=True), W0, 1)
f[836:862] = np.repeat(a[836:862, 20:430].mean(1, keepdims=True), W0, 1)   # front lip
f[862:1012] = np.repeat(a[862:1012, 10:200].mean(1, keepdims=True), W0, 1)   # drawer front, handles left out
f[1012:1270] = np.repeat(a[1012:1270, 10:90].mean(1, keepdims=True), W0, 1)   # door below
f[1270:] = tile_x(np.repeat(a[1262:1270, 10:90].mean((0, 1), keepdims=True), H0 - 1270, 0).repeat(190, 1), 10)
# overhead light: soft horizontal falloff so rebuilt bands are not flat
lx = 1 + 0.05 * np.exp(-((xs0 - 760) / 520) ** 2)
f[:] *= lx[None, :, None]
clean = Image.fromarray(np.uint8(np.clip(f, 0, 255)))

# ---- portrait plate (plate px = 1.5 source px; counter depth stretched for a closer, higher camera)
PW, PH = 1300, 2500
xs = 330 + np.arange(PW) / 1.5
py = [0, 726, 1101, 1460, 1500, PH]
sy = [0, 484, 734, 836, 862, 862 + (PH - 1500) / 1.5]
ys = np.interp(np.arange(PH), py, sy)
X, Y = np.meshgrid(xs, ys)
x0 = np.clip(np.floor(X).astype(int), 0, W0 - 2); y0 = np.clip(np.floor(Y).astype(int), 0, H0 - 2)
fx = (X - x0)[..., None]; fy = (Y - y0)[..., None]
P = (f[y0, x0] * (1 - fx) * (1 - fy) + f[y0, x0 + 1] * fx * (1 - fy) + f[y0 + 1, x0] * (1 - fx) * fy
     + f[y0 + 1, x0 + 1] * fx * fy)
pl = Image.fromarray(np.uint8(np.clip(P, 0, 255)))
levels = [0, 3, 7, 13, 20, 30]
bl = [np.asarray(pl, np.float32) if s == 0 else np.asarray(pl.filter(ImageFilter.GaussianBlur(s)), np.float32) for s in levels]
yy = np.arange(PH, dtype=np.float32)
# focus plane: the counter at plate y ~1300-1420 (where the products stand)
sig = np.interp(yy, [0, 700, 1000, 1200, 1360, 1460, 1540, 1900, PH], [11, 11, 10, 7, 3, 6, 12, 22, 28])
out = np.zeros_like(bl[0])
for y in range(PH):
    s = sig[y]
    i = max(1, min(int(np.searchsorted(levels, s)), len(levels) - 1))
    t = np.clip((s - levels[i - 1]) / (levels[i] - levels[i - 1]), 0, 1)
    out[y] = bl[i - 1][y] * (1 - t) + bl[i][y] * t
# phone exposure: a touch brighter and cleaner, slight cool neutral like the salon's overhead light
out = 255 * (out / 255) ** 0.86
out *= np.array([0.985, 1.0, 1.01])
Image.fromarray(np.uint8(np.clip(out, 0, 255))).save(OUT)
clean.save(OUT.replace(".png", "_clean_src.jpg"), quality=88)
print(OUT)
