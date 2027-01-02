"""Happy anniversary with Chatters Lawson Heights, Marina & Rose: feed 1080x1350, story 1080x1920, 13.8 s reel.
Real staff portraits on one shared wall (portraits.py), faces untouched. Stock: bouquet 281058081, roses video 1782435014. Outputs stay in the scratchpad."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); V = os.path.dirname(D); sys.path.insert(0, f"{V}/asma_silver")
from build import F, X264, ht, ov  # noqa: E402
S = "/tmp/claude-0/s/092276988535/scratchpad/anniv"; O = f"{S}/out"; INK = (34, 30, 31); L = Image.LANCZOS
SAME = "same" in sys.argv                          # default: approved version, original backgrounds. "same": one shared wall (run portraits.py first)
M = Image.open(f"{S}/{'marina_wall.png' if SAME else 'm1.jpg'}").convert("RGB"); R1, R2 = (Image.open(f"{S}/rose{n}_cut.png" if SAME else f"{S}/r{n}.png") for n in "12")


def marina(w, h): return M.crop((0, 0, 848, round(848 * h / w))).resize((w, h), L)


def rose_same(im, w, h, k, top=None):
    k *= w / im.width; r = im.resize((round(im.width * k), round(im.height * k)), L); x0 = (r.width - w) // 2; y0 = h - r.height if top is None else top
    c = Image.open(f"{S}/wall.png").convert("RGB").resize((w, h), L).convert("RGBA"); c.alpha_composite(r.crop((x0, 0, x0 + w, min(r.height, h - y0))), (0, y0)); return c.convert("RGB")


def rose(im, w, h, k, top=None):                 # Rose's photos have a white background: tint only that to soft studio grey
    if SAME: return rose_same(im, w, h, k, top)
    rgb = im.convert("RGB"); f = rgb.copy(); W0, H0 = f.size
    for p in ((1, 1), (W0 - 2, 1), (1, H0 // 2), (W0 - 2, H0 // 2)):
        if min(f.getpixel(p)) > 235: ImageDraw.floodfill(f, p, (255, 0, 255), thresh=26)
    a = np.array(f); m = Image.fromarray((~((a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(3))
    k *= w / W0; sz = (round(W0 * k), round(H0 * k)); x0 = (sz[0] - w) // 2; y0 = h - sz[1] if top is None else top; box = (x0, 0, x0 + w, min(sz[1], h - y0))
    y, x = np.mgrid[0:h, 0:w]; g = np.clip(np.hypot((x - w / 2) / w, (y - h * .4) / h) * 1.2, 0, 1)[..., None]
    c = Image.fromarray((np.array([236, 238, 240]) * (1 - g) + np.array([190, 196, 201]) * g).astype(np.uint8))
    p = rgb.resize(sz, L).crop(box); pm = m.resize(sz, L).crop(box); bg = c.crop((0, y0, w, y0 + p.height))
    c.paste(Image.composite(p, ImageChops.multiply(p, bg), pm), (0, y0)); return c


def named(im, n):
    h = im.height; g = np.clip((np.arange(h) - h * .68) / (h * .25), 0, 1) * 190; d = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d.putalpha(Image.fromarray(np.repeat(g[:, None], im.width, 1).astype(np.uint8))); c = im.convert("RGBA"); c.alpha_composite(d)
    ht.shadow_text(c, (im.width // 2, h - 62), n, ht.fit(n, F["se"], 88, 400), ht.TITLE_WHITE, blur=3, alpha=0); return c


def text(c, x, y, s, f, z, w=900):
    o = Image.new("RGBA", c.size, (0, 0, 0, 0)); ht.shadow_text(o, (c.width // 2, y), s, ht.fit(s, F[f], z, w), INK, blur=3, alpha=0)
    b = o.getbbox(); c.alpha_composite(o.crop((b[0], 0, b[2], c.height)), (round(x - (b[2] - b[0]) / 2), 0))


def post(h, drop, y0, ph, name):
    p = Image.open(f"{S}/fl.jpg").convert("RGB").resize((1080, 1620), L); c = Image.new("RGB", (1080, h))
    c.paste(p.crop((0, 0, 1080, 6)).resize((12, 1), Image.BOX).resize((1080, drop + 1), Image.BICUBIC), (0, 0)); c.paste(p, (0, drop))
    m = Image.linear_gradient("L").resize((1080, 120)); c.paste(p.crop((0, 0, 1080, 6)).resize((12, 1), Image.BOX).resize((1080, 120), Image.BICUBIC), (0, drop), m.transpose(Image.FLIP_TOP_BOTTOM)); c = c.convert("RGBA")
    lg = ht.logo("black", .3); lg = lg.crop(lg.getbbox()); c.alpha_composite(lg, (540 - lg.width // 2, y0))
    text(c, 540, y0 + 175, "Happy anniversary", "sc", 132); text(c, 540, y0 + 290, "with Chatters Lawson Heights", "se", 58)
    for im, x, n in ((marina(450, ph), 75, "Marina"), (rose(R1, 450, ph, 1.28), 555, "Rose")): c.alpha_composite(named(im, n), (x, y0 + 350))
    c.convert("RGB").save(f"{O}/{name}", quality=95, subsampling=0)


def card(im, name, deg):
    c = Image.new("RGBA", (820, 1090), (255, 255, 255, 255)); c.paste(im, (35, 35)); text(c, 410, 1003 + 14, name, "se", 104, 700)
    o = Image.new("RGBA", (1080, 1920), (0, 0, 0, 90)); r = c.rotate(deg, Image.BICUBIC, expand=True); o.alpha_composite(r, (540 - r.width // 2, 880 - r.height // 2)); return o


post(1350, 430, 45, 590, "CHATTERS_MARINA_ROSE_anniversary_feed.jpg")
post(1920, 720, 240, 600, "CHATTERS_MARINA_ROSE_anniversary_story.jpg")
if "post" in sys.argv: sys.exit()

LOW = (850, 1250, .7); RV = f"{S}/rose.mov"
Image.open(f"{S}/m2.jpg").convert("RGB").crop((98, 40, 863, 1400)).resize((1080, 1920), L).save(f"{S}/h2.png")
rose(R2, 1080, 1920, 1, top=230).save(f"{S}/h4.png")
SH = [(RV, 0, 2.6, ov([(1190, "Happy anniversary", "sc", 150), (1345, "Marina & Rose", "se", 150), (1460, "with Chatters Lawson Heights", "sa", 46)], dim=LOW)),
      (RV, 1, 2.6, card(marina(750, 880), "Marina", 1.5)), (f"{S}/h2.png", None, 2.4, ov([(1380, "Thank you, Marina", "se", 116)], dim=(1050, 1400, .6))),
      (RV, 2, 2.6, card(rose(R1, 750, 880, 1.22), "Rose", -1.5)), (f"{S}/h4.png", None, 2.4, ov([(1400, "Thank you, Rose", "se", 116)], dim=(1190, 1540, 1))),
      (RV, 3.1, 3.2, ov([(1210, "Thank you for all you do", "sc", 118)], logo=(1330, .42), dim=LOW))]
jobs = []
for i, (src, t, d, o) in enumerate(SH):
    o.save(f"{S}/t{i}.png"); n = round(d * 30)
    if t is None: inp, vf = ["-i", src], f"scale=2160:3840:flags=lanczos,zoompan=z='1+0.0006*on':x='iw/2-iw/zoom/2':y='ih*.3-ih*.3/zoom':d={n}:s=1080x1920:fps=30"
    else: inp, vf = ["-ss", str(t), "-t", str(d), "-i", src], "fps=30,scale=1080:1920:flags=lanczos"
    jobs.append(subprocess.Popen(["ffmpeg", "-v", "error", "-y"] + inp + ["-i", f"{S}/t{i}.png", "-filter_complex", f"[0:v]{vf},setsar=1[v];[v][1:v]overlay=format=auto", "-frames:v", str(n)] + X264 + [f"{S}/s{i}.mp4"]))
assert not any([j.wait() for j in jobs])
X, off, fc, last = .4, 0, [], "0:v"
for i in range(1, len(SH)):
    off += SH[i - 1][2] - X; fc.append(f"[{last}][{i}:v]xfade=transition=fade:duration={X}:offset={off:.3f}[x{i}]"); last = f"x{i}"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-i", f"{S}/s{i}.mp4"] for i in range(len(SH))), []) + ["-filter_complex", ";".join(fc), "-map", f"[{last}]"] + X264 + ["-movflags", "+faststart", f"{O}/SILENT.mp4"], check=True)
