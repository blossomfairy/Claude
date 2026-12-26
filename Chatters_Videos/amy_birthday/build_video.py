"""Happy birthday Amy, v2: Amy's photo -> flowers -> candlelit cake -> sprinkles. Every clip is full-frame camera footage:
no extended walls, no composites. Adobe Stock 1787933788, 487441413, 816046525 (free, isGenTech false); music 487397838, 112 bpm.
Photo supplied by the user, cropped only, raw file not in the repo. PREVIEW=1 saves stills only."""
import os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/amy"
sys.path.insert(0, os.path.expanduser("~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402
W, H, FPS, CX, B = 1080, 1920, 30, 540, 60 / 112
INK, WHITE, PINK, PAPER = (30, 30, 33), (255, 255, 255), (206, 44, 104), (255, 255, 255)
X264 = ["-c:v", "libx264", "-threads", "2", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(FPS), "-video_track_timescale", "15360",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-an"]
sc = lambda s, z: ht.fit(s, ht.script, z, 860)
se = lambda s, z: ht.fit(s, ht.serif, z, 860)


def ov(rows, sh=None, logo=None, HH=H):
    o = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
    for y, s, f, c in rows:
        one = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        ht.shadow_text(one, (CX, y), s, f, c, blur=3, alpha=0)
        bb = one.getbbox()
        lay = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        lay.paste(one, (round(CX - (bb[0] + bb[2]) / 2), 0))
        o.alpha_composite(lay)
    if logo:
        lg = ht.logo(logo[0], logo[2])
        bb = lg.getbbox()
        o.alpha_composite(lg, (round(CX - (bb[0] + bb[2]) / 2), logo[1]))
    if sh:
        g = Image.new("RGBA", (W, HH), sh[:3] + (0,))
        g.putalpha(o.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * sh[3])))
        g.alpha_composite(o)
        o = g
    return o


def page(HH, top, rows, logo=None):
    """White page: type on top, Amy's photo edge to edge below."""
    p = Image.open(f"{S}/amy.jpg").convert("RGB")
    h = HH - top
    cw = min(p.width, p.height * W / h)
    ch = cw * h / W
    x = min(max(0, 770 - cw / 2), p.width - cw)
    y = min(120, p.height - ch)
    im = Image.new("RGBA", (W, HH), PAPER + (255,))
    im.paste(p.resize((W, h), Image.LANCZOS, box=(x, y, x + cw, y + ch)), (0, top))
    im.alpha_composite(ov(rows, None, logo, HH))
    return im.convert("RGB")


OPEN = page(H, 650, [(320, "Happy birthday", sc("Happy birthday", 165), PINK), (510, "Amy", se("Amy", 215), INK)])
# clip, start (s), video filter, first beat, last beat, overlay
SH = [(None, 0, "", 0, 8, None),
      ("flow", 4.0, "setpts=N/30/TB,crop=1026:1824:27:0,scale=1080:1920:flags=lanczos", 8, 13, None),
      ("dark", 1.0, "setpts=N/30/TB,crop=1215:2160:2075:0,scale=1080:1920:flags=lanczos", 13, 19,
       ov([(250, "Wishing you", sc("Wishing you", 150), WHITE), (405, "a beautiful year", se("a beautiful year", 112), WHITE)], (0, 0, 0, .7))),
      ("spr", 0.9, "fps=30", 19, 28,
       ov([(215, "Happy birthday, Amy!", se("Happy birthday, Amy!", 100), INK), (335, "Love, your Chatters family", sc("Love, your Chatters family", 104), PINK)],
          None, ("black", 420, .3)))]


def shot(k):
    n, st, vf, a, b, t = SH[k]
    N = round(b * B * FPS) - round(a * B * FPS)
    out = f"{S}/shot{k}.mp4"
    if n is None:
        OPEN.save(f"{S}/open.png")
        cmd = ["-loop", "1", "-framerate", str(FPS), "-i", f"{S}/open.png", "-vf", "scale=out_color_matrix=bt709:out_range=tv"]
    elif t is None:
        cmd = ["-ss", str(st), "-i", f"{S}/v2/{n}.mov", "-vf", vf]
    else:
        t.save(f"{S}/t{k}.png")
        cmd = ["-ss", str(st), "-i", f"{S}/v2/{n}.mov", "-loop", "1", "-framerate", str(FPS), "-i", f"{S}/t{k}.png", "-filter_complex",
               f"[0:v]{vf}[v];[1:v]format=rgba,fade=in:st=0.1:d=0.35:alpha=1[t];[v][t]overlay=format=auto"]
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + cmd + ["-frames:v", str(N)] + X264 + [out], check=True)
    return out


if __name__ == "__main__":
    page(H, 700, [(410, "Happy birthday", sc("Happy birthday", 140), PINK), (572, "Amy", se("Amy", 180), INK)], ("black", 205, .32)).save(
        f"{D}/CHATTERS_AMY_birthday_story_9x16.jpg", quality=95)
    page(1350, 465, [(225, "Happy birthday", sc("Happy birthday", 115), PINK), (358, "Amy", se("Amy", 145), INK)], ("black", 55, .27)).save(
        f"{D}/CHATTERS_AMY_birthday_feed_4x5.jpg", quality=95)
    with ProcessPoolExecutor(4) as ex:
        L = list(ex.map(shot, range(len(SH))))
    open(f"{S}/l.txt", "w").write("".join(f"file '{p}'\n" for p in L))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/l.txt", "-c", "copy", "-movflags", "+faststart",
                    f"{D}/CHATTERS_AMY_birthday_SILENT.mp4"], check=True)
    print("CTA", 19 * B)
