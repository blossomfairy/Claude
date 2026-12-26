"""Happy birthday Amy: photo print -> cupcake -> cake. Real footage, Adobe Stock 507739623, 216705405 (free, not AI).
Music 487397838 "Birthday Feel", 112 bpm. Photo supplied by the user, unretouched, not stored in the repo. PREVIEW=1 saves stills only."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/amy"
sys.path.insert(0, os.path.expanduser("~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402
W, H, FPS, CX, B = 1080, 1920, 30, 540, 60 / 112
MAXW = 860
INK, WHITE, PINK = (30, 30, 33), (255, 255, 255), (206, 44, 104)


def ov(rows, sh, logo=None, H=H):
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y, s, f, c in rows:
        one = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ht.shadow_text(one, (CX, y), s, f, c, blur=3, alpha=0)
        bb = one.getbbox()
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(one, (round(CX - (bb[0] + bb[2]) / 2), 0))
        o.alpha_composite(lay)
    if logo:
        lg = ht.logo(logo[0], .34)
        bb = lg.getbbox()
        o.alpha_composite(lg, (round(CX - (bb[0] + bb[2]) / 2), logo[1]))
    g = Image.new("RGBA", (W, H), sh[:3] + (0,))
    g.putalpha(o.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(16)).point(lambda v: min(255, int(v * sh[3]))))
    g.alpha_composite(o)
    return g


sc = lambda s, z: ht.fit(s, ht.script, z, MAXW)
se = lambda s, z: ht.fit(s, ht.serif, z, MAXW)
DK, LT = (20, 40, 46, .75), (255, 255, 255, .9)
HB = lambda y1, z1, y2, z2, logo=None, HH=H: ov([(y1, "Happy birthday", sc("Happy birthday", z1), PINK), (y2, "Amy", se("Amy", z2), INK)], LT, logo, HH)
T1 = HB(300, 160, 480, 210)
T2 = ov([(330, "Wishing you", sc("Wishing you", 160), WHITE), (500, "a beautiful year", se("a beautiful year", 120), WHITE)], DK)
T3 = ov([(300, "Happy birthday, Amy!", se("Happy birthday, Amy!", 104), INK),
         (430, "Love, your Chatters family", sc("Love, your Chatters family", 104), PINK)], LT, ("black", 540))
# clip, start (s), scale, source x centre, zoom-in, first beat, last beat, text. "wall" = the empty right side of the cake clip.
SH = [("wall", 0.2, 1.76, 1606, .0, 0, 10, T1), ("cup", 0.6, 1.45, 722, .04, 10, 17, T2), ("cake", 0.2, 1.256, 925, .0, 17, 27, T3)]


def print_card(w):
    """The supplied photo, unretouched, as a white-bordered print."""
    p = Image.open(f"{S}/amy.jpg").convert("RGB")
    b = round(w * .035)
    c = Image.new("RGBA", (w + 2 * b, round(w * p.height / p.width) + 2 * b), (253, 253, 252, 255))
    c.paste(p.resize((w, c.height - 2 * b), Image.LANCZOS), (b, b))
    return c


def put_print(im, w, foot, z=1.0):
    c = print_card(w)
    c = c.resize((round(c.width * z), round(c.height * z)), Image.LANCZOS)
    x, y = round(CX - c.width / 2), round(foot - c.height)
    sh = Image.new("L", im.size, 0)
    sh.paste(70, (x + 6, y + 14, x + c.width + 6, y + c.height + 14))
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    con = Image.new("L", im.size, 0)
    con.paste(110, (x + 8, foot - 5, x + c.width - 8, foot + 9))
    sh = Image.fromarray(np.maximum(np.asarray(sh), np.asarray(con.filter(ImageFilter.GaussianBlur(7)))))
    im.paste((60, 55, 60), (0, 0), sh)
    im.alpha_composite(c, (x, y))


def frames(n, st, count):
    w, h = (1080, 1920) if n == "rose" else (1920, 1080)
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(st), "-i", f"{S}/{n}.mov", "-vf", f"setpts=N/{FPS}/TB", "-r", str(FPS),
                        "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, h, w, 3)


def fit(a, n, s, sx, z, HH=H):
    im = Image.fromarray(a)
    if n == "rose":
        return im.resize((W, H), Image.BICUBIC, box=(540 - 540 / z, 1100 - 1100 / z, 540 + 540 / z, 1100 + 820 / z))
    im = im.resize((round(im.width * s * z), round(im.height * s * z)), Image.LANCZOS)
    x = round(sx * s * z - W / 2)
    im = im.crop((x, 0, x + W, im.height))
    out, y = np.empty((HH, W, 3), np.float32), HH - im.height     # clip sits at the bottom; its plain wall continues upwards
    b = np.asarray(im, np.float32)
    row = np.median(b[:90], axis=0)
    k = np.ones(121) / 121
    row = np.stack([np.convolve(np.pad(row[:, c], 60, "edge"), k, "valid") for c in range(3)], 1)
    out[:] = row[None]
    f = np.clip(np.arange(im.height) / 170, 0, 1)[:, None, None]
    f = f * f * (3 - 2 * f)
    if y < 0:
        b, f, y = b[-y:], np.ones_like(f[-y:]), 0
    out[y:] = b * f + out[y:] * (1 - f)
    return Image.fromarray(np.uint8(np.clip(out + np.random.default_rng(1).normal(0, 1.2, (HH, W, 1)), 0, 255)))


def shot(k):
    n, st, s, sx, zz, a, b, txt = SH[k]
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    N = f1 - f0
    fr = frames("cake" if n == "wall" else n, st, N)
    assert len(fr) == N, (n, len(fr), N)
    out = f"{S}/shot{k}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-an", out], stdin=subprocess.PIPE)
    for i in range(N):
        im = fit(fr[i], n, s, sx, 1 + zz * i / N).convert("RGBA")
        if n == "wall":
            put_print(im, 820, 1560, 1 + .035 * i / N)
        al = 1 if k == 0 else min(1, max(0, (i - 3) / 9))
        t = txt.copy()
        t.putalpha(t.getchannel("A").point(lambda v: int(v * al)))
        im.alpha_composite(t)
        ff.stdin.write(im.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    return out


def stills():
    a = frames("cake", .2, 5)[2]
    for name, HH, sc_, w, foot, t in [("story_9x16", 1920, 1.76, 800, 1560, HB(395, 135, 555, 175, ("black", 205))),
                                      ("feed_4x5", 1350, 1.76, 690, 1230, HB(225, 110, 360, 150, ("black", 55), 1350))]:
        im = fit(a, "wall", sc_, 1606, 1, HH).convert("RGBA")
        put_print(im, w, foot)
        im.alpha_composite(t)
        im.convert("RGB").save(f"{D}/CHATTERS_AMY_birthday_{name}.jpg", quality=95)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    stills()
    if not os.environ.get("PREVIEW"):
        with ProcessPoolExecutor(3) as ex:
            L = list(ex.map(shot, range(len(SH))))
        open(f"{S}/l.txt", "w").write("".join(f"file '{p}'\n" for p in L))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/l.txt", "-c", "copy", "-movflags", "+faststart",
                        f"{D}/CHATTERS_AMY_birthday_SILENT.mp4"], check=True)
    print("CTA", 17 * B)
