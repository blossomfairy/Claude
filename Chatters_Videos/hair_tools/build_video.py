"""Hair tools sale reel. Full-frame footage and a photo shot at Chatters Lawson Heights + chatters.ca product photos on their own white background. No composites.
Offer (chatters.ca/hair-tools-sale, read 2026-12-26): up to 60% off, Dec 23-31 2026, in-store and online, select products, prices as marked.
No stock footage. Music: Adobe Stock 676139631, 112 bpm. Product photos are not in the repo.
PREVIEW=1 saves stills only."""
import os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/tools"
sys.path.insert(0, os.path.expanduser("~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402
W, H, FPS, CX, B = 1080, 1920, 30, 540, 60 / 112
INK, WHITE, RED, GREY = (30, 30, 33), (255, 255, 255), (196, 30, 48), (95, 95, 100)
PREV = os.environ.get("PREVIEW")
X264 = ["-c:v", "libx264", "-threads", "2", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(FPS), "-video_track_timescale", "15360",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-an"]
F = {"sc": ht.script, "se": ht.serif, "sa": ht.sans}


def ov(rows, logo=None, dim=None, strike=None, shadow=False):
    """rows: (y, text, font key, size, colour). dim: (y0, y1, alpha) soft darkening from y0 to y1, held below."""
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for k, (y, s, f, z, c) in enumerate(rows):
        one = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ht.shadow_text(one, (CX, y), s, ht.fit(s, F[f], z, 880), c, blur=3, alpha=0)
        bb = one.getbbox()
        dx = round(CX - (bb[0] + bb[2]) / 2)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(one, (dx, 0))
        if k == strike:
            ImageDraw.Draw(lay).line([(bb[0] + dx - 8, (bb[1] + bb[3]) // 2 + 2), (bb[2] + dx + 8, (bb[1] + bb[3]) // 2 + 2)], fill=c + (255,), width=4)
        o.alpha_composite(lay)
    if logo:
        lg = ht.logo(logo[0], logo[2])
        bb = lg.getbbox()
        o.alpha_composite(lg, (round(CX - (bb[0] + bb[2]) / 2), logo[1]))
    if shadow:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g.putalpha(o.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .6)))
        g.alpha_composite(o)
        o = g
    if dim:
        r = np.clip((np.arange(H) - dim[0]) / max(1, dim[1] - dim[0]), 0, 1)
        r = r * r * (3 - 2 * r) * dim[2] * 255
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g.putalpha(Image.fromarray(np.repeat(r[:, None], W, 1).astype(np.uint8)))
        g.alpha_composite(o)
        o = g
    return o


# image, box to keep (fractions), name, detail, was, now, saving
P = {"wand": ("g/3_0.jpg", None, "ghd Thin", "Curling Wand", "$319", "$127.60", "60% off"),
     "chronos": ("g/0_1.jpg", None, "ghd Chronos", "1-inch Styler", "$469", "$234.50", "50% off"),
     "avanti": ("p/5.jpg", None, "Avanti Titanium", "1-inch Flat Iron", "$60", "$30", "50% off"),
     "dyson": ("g/10_0.jpg", (1300, 60, 1560, 290), "Dyson Airwrap i.d.", "Straight + Wavy", "$799.99", "$599.99", "25% off")}


def product(k):
    f, badge, a, b, was, now, off = P[k]
    im = Image.open(f"{S}/{f}").convert("RGB")
    if badge:                                   # drop the Bluetooth icon that sits on the empty white area
        im.paste((255, 255, 255), badge)
    bb = Image.fromarray((np.asarray(im).min(2) < 235).astype(np.uint8) * 255).getbbox()
    im = im.crop(bb)
    w, h = im.size                              # fade the soft floor shadow out before the crop edge
    e = max(w, h) * .07
    m = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.minimum(np.arange(w), np.arange(w)[::-1])) / e
    a_ = np.asarray(im, np.float32)
    light = np.clip((a_.min(2) - 170) / 40, 0, 1)
    k_ = (1 - np.clip(m, 0, 1)) * light
    im = Image.fromarray(np.uint8(a_ + (255 - a_) * k_[..., None]))
    s = min(800 / im.width, 600 / im.height)
    return im, s, ov([(265, a, "se", 100, INK), (375, b, "sa", 46, GREY), (1268, off, "se", 128, RED), (1400, now, "sa", 84, INK), (1490, was, "sa", 46, GREY),
                      (1558, "Price at chatters.ca", "sa", 32, GREY)], strike=4)


HOOK = ov([(1110, "Hair tools", "sc", 200, WHITE), (1290, "up to 60% off*", "se", 128, WHITE), (1410, "Select tools, December 23 to 31", "sa", 44, WHITE)], dim=(700, 1200, .62), shadow=True)
WHEN = ov([(1130, "In store & online", "se", 112, WHITE), (1270, "until December 31", "sc", 130, WHITE)], dim=(700, 1200, .58), shadow=True)
CTA = ov([(610, "Up to 60% off*", "se", 124, WHITE), (740, "hair tools until Dec 31", "sc", 112, WHITE), (890, "Shop in store or at chatters.ca", "sa", 48, WHITE),
          (985, "Chatters Lawson Heights", "sa", 42, WHITE), (1045, "Lawson Heights Mall, Saskatoon", "sa", 38, WHITE), (1110, "Call to check stock: 306-931-3010", "sa", 42, WHITE),
          (1210, "*Select products only, prices as marked.", "sa", 30, WHITE)], logo=("white", 385, .38), dim=(-900, 500, .5), shadow=True)
T, C = "setpts=N/30/TB,", ":flags=lanczos"
R = os.path.dirname(D)
SRC = {"asma": f"{R}/asma_xmas_before_after/src/after_video.mp4", "rose": f"{R}/rose_layers_trend/src/after_video.mov", "station": f"{S}/station.mov"}
FULL = "scale=1080:1920:force_original_aspect_ratio=increase" + C + ",crop=1080:1920,setsar=1"
SH = [("asma", 21.3, "fps=30," + T + FULL + ",hqdn3d=2:2:4:4,cas=.35,eq=contrast=1.04:brightness=.015", 0, 6, HOOK),
      ("rose", .3, "fps=30," + T + FULL, 6, 11, WHEN),
      ("wand", 0, 0, 11, 16, 0), ("chronos", 0, 0, 16, 21, 0), ("avanti", 0, 0, 21, 26, 0), ("dyson", 0, 0, 26, 31, 0),
      ("station", 0, T + "setsar=1", 31, 41, CTA)]


def station():
    """Slow push in on the station photo, sub-pixel smooth."""
    im = ImageOps.exif_transpose(Image.open(f"{R}/asma_flash_sale/src/p3_station.jpg")).convert("RGB")
    N = round(10 * B * FPS) + 5
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv"]
                         + X264[:4] + ["-crf", "12"] + X264[6:] + [SRC["station"]], stdin=subprocess.PIPE)
    for i in range(N):
        z = im.height / H / (1 + .06 * i / N)
        p.stdin.write(im.transform((W, H), Image.AFFINE, (z, 0, im.width * .515 - z * CX, 0, z, im.height / 2 - z * 960), Image.BICUBIC).tobytes())
    p.stdin.close(); p.wait()


def shot(k):
    n, st, vf, a, b, t = SH[k]
    N = round(b * B * FPS) - round(a * B * FPS)
    out = f"{S}/shot{k}.mp4"
    if n in P:
        im, s, t = product(n)
        ff = None if PREV else subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                                 "-vf", "scale=out_color_matrix=bt709:out_range=tv"] + X264 + [out], stdin=subprocess.PIPE)
        im = im.resize((round(im.width * s * 1.25), round(im.height * s * 1.25)), Image.LANCZOS)
        for i in ([N - 1] if PREV else range(N)):
            z = 1.25 / (1 + .04 * i / N)          # slow push in
            fr = im.transform((W, 760), Image.AFFINE, (z, 0, im.width / 2 - z * CX, 0, z, im.height / 2 - z * 380), Image.BICUBIC, fillcolor=(255, 255, 255))
            pg = Image.new("RGBA", (W, H), (255, 255, 255, 255))
            pg.paste(fr, (0, 425))
            pg.alpha_composite(t)
            if PREV:
                pg.convert("RGB").save(f"{S}/pv{k}.png")
            else:
                ff.stdin.write(pg.convert("RGB").tobytes())
        if ff:
            ff.stdin.close(); ff.wait()
        return out
    t.save(f"{S}/t{k}.png")
    fade = "" if k == 0 else ",fade=in:st=0.05:d=0.3:alpha=1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(st), "-i", SRC[n], "-loop", "1", "-framerate", str(FPS), "-i", f"{S}/t{k}.png", "-filter_complex",
                    f"[0:v]{vf}[v];[1:v]format=rgba{fade}[t];[v][t]overlay=format=auto"] + (["-ss", "1", "-frames:v", "1", f"{S}/pv{k}.png"] if PREV else ["-frames:v", str(N)] + X264 + [out]), check=True)
    return out


if __name__ == "__main__":
    station()
    with ProcessPoolExecutor(4) as ex:
        L = list(ex.map(shot, range(len(SH))))
    if not PREV:
        open(f"{S}/l.txt", "w").write("".join(f"file '{p}'\n" for p in L))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/l.txt", "-c", "copy", "-movflags", "+faststart", f"{D}/CHATTERS_hair_tools_SILENT.mp4"], check=True)
    print("CTA", 31 * B)
