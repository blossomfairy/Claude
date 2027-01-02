"""Put Marina and Rose on one shared backdrop: the charcoal wall fitted from Marina's own photo, lettering removed. Faces and hair untouched."""
import cv2
import numpy as np
S = "/tmp/claude-0/s/092276988535/scratchpad/anniv"
m = cv2.imread(f"{S}/m1.jpg"); H, W = m.shape[:2]
g = np.full((H, W), cv2.GC_PR_BGD, np.uint8)
g[:, :150] = g[:, 790:] = g[:60] = cv2.GC_BGD; g[1040:, 150:790] = cv2.GC_PR_FGD
cv2.fillPoly(g, [np.array([(330, 130), (560, 100), (660, 220), (690, 450), (660, 640), (740, 800), (745, 1130), (230, 1130), (330, 760), (360, 620), (300, 420), (290, 260)])], cv2.GC_PR_FGD)
cv2.fillPoly(g, [np.array([(340, 230), (540, 130), (620, 300), (640, 600), (700, 800), (720, 1130), (270, 1130), (370, 720), (350, 560), (320, 400)])], cv2.GC_FGD)
cv2.rectangle(g, (0, 530), (225, 1130), cv2.GC_BGD, -1); g[1060:, 170:225] = cv2.GC_PR_FGD
cv2.grabCut(m, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
fg = ((g == 1) | (g == 3)).astype(np.uint8); n, l, st, _ = cv2.connectedComponentsWithStats(fg); fg = (l == 1 + st[1:, 4].argmax()).astype(np.uint8)
red = (m[..., 2].astype(int) - m[..., 0] > 18) & (np.mgrid[0:H, 0:W][0] > 640)                # the sweater, including the sleeve edge
fg = cv2.morphologyEx(fg | cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))), cv2.MORPH_CLOSE, np.ones((15, 15)))
n, l, st, _ = cv2.connectedComponentsWithStats(fg); fg = (l == 1 + st[1:, 4].argmax()).astype(np.uint8)
far = cv2.dilate(fg, np.ones((91, 91))) == 0                        # clean wall: away from the person and the white letters
letter = cv2.dilate((m.min(2) > 95).astype(np.uint8), np.ones((9, 9))); yy, xx = np.mgrid[0:H, 0:W]
def basis(x, y): return np.stack([np.ones_like(x), x, y, x * y, y * y], -1)
sel = far & (letter == 0); A = basis(xx / W, yy / H); co = np.linalg.lstsq(A[sel], m[sel].astype(float), rcond=None)[0]
def wall(w, h):
    y, x = np.mgrid[0:h, 0:w]; return np.clip(basis(x / w, y / h * .9) @ co + 10 + np.random.default_rng(1).normal(0, 1.2, (h, w, 1)), 0, 255)
# Marina: keep the person and the flyaway hair around them; letters and far wall become plain wall
band = cv2.GaussianBlur(cv2.dilate(fg, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (75, 75))).astype(np.float32), (0, 0), 10)
fit = np.clip(A @ co, 0, 255); bgm = wall(W, H); mf = m.astype(float); res = mf - fit
warm = np.clip((res[..., 2] - res[..., 0] - 3) / 9, 0, 1)                       # hair is warmer than the wall; letters are neutral
up = np.clip((res.mean(2) - 4) / 10, 0, 1); white = ((m.min(2) > 75) & (m[..., 2].astype(int) - m[..., 0] < 14) & (yy > 535)).astype(np.uint8)
low = cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(white, cv2.MORPH_OPEN, np.ones((5, 5))), np.ones((19, 19))).astype(np.float32), (0, 0), 2)
dark = np.clip((-res.mean(2) - 9) / 8, 0, 1)
strand = band * (np.maximum(np.maximum(up, warm), dark) * (1 - low) + warm * low)
chroma = mf[..., 2] - mf[..., 0]; neutral = (np.clip((m.min(2) - 70) / 30., 0, 1) * np.clip((26 - chroma) / 12, 0, 1)) * (yy > 535) * (1 - cv2.erode(fg, np.ones((61, 61))))
neutral = neutral * (1 - cv2.dilate(cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))), np.ones((7, 7))))
neutral = np.clip(cv2.GaussianBlur(cv2.dilate(neutral.astype(np.float32), np.ones((5, 5))), (0, 0), 1) * 1.3, 0, 1)
core = cv2.GaussianBlur(cv2.erode(fg, np.ones((3, 3))).astype(np.float32), (0, 0), 1.2) * (1 - neutral)
for cx, cy in ((723, 618), (729, 725)): strand[cy - 14:cy + 14, cx - 14:cx + 14] = 0     # two stray letter specks
soft = core[..., None]; out = mf * soft + (1 - soft) * (bgm + res * (strand * (1 - neutral))[..., None])
cv2.imwrite(f"{S}/marina_wall.png", np.clip(out, 0, 255).astype(np.uint8)); cv2.imwrite(f"{S}/mask.png", fg * 255)
# Rose: white background out
for n, tol, er in ((1, 30, 7), (2, 95, 11)):
    r = cv2.imread(f"{S}/r{n}.png")[:, :, :3]; h, w = r.shape[:2]; f = r.copy(); mk = np.zeros((h + 2, w + 2), np.uint8)
    for p in ((1, 1), (w - 2, 1), (1, h // 2), (w - 2, h // 2)):
        if r[p[1], p[0]].min() > 235: cv2.floodFill(f, mk, p, 0, (tol,) * 3, (tol,) * 3, 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE)
    p = (mk[1:-1, 1:-1] == 0).astype(np.uint8); k, l, st, _ = cv2.connectedComponentsWithStats(p); p = (l == 1 + st[1:, 4].argmax()).astype(np.uint8)
    hard = cv2.erode(p, np.ones((er, er))); inner = cv2.erode(p, np.ones((er + 8, er + 8)))
    near = cv2.inpaint(r, ((p == 1) & (inner == 0)).astype(np.uint8) | (1 - p), 3, cv2.INPAINT_TELEA) if max(h, w) < 1400 else r
    rim = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 2)[..., None]; col = r * rim + near * (1 - rim)
    pale = ((r.min(2) > 120) & (r[..., 2].astype(int) - r[..., 0] < 30) & (cv2.erode(p, np.ones((45, 45))) == 0)).astype(np.uint8)
    hard = hard & (1 - cv2.dilate(pale, np.ones((5, 5)))); al = cv2.GaussianBlur(hard.astype(np.float32), (0, 0), 1.6)
    cv2.imwrite(f"{S}/rose{n}_cut.png", np.dstack([np.clip(col, 0, 255), al * 255]).astype(np.uint8))
cv2.imwrite(f"{S}/wall.png", wall(1080, 1440).astype(np.uint8))
