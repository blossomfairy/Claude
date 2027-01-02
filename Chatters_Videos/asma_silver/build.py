"""Asma "Silver blend?" New Year reel (15.3 s, 117.45 bpm) + 5-slide post. Real Lawson Heights client footage/photos by Asma;
one stock shot only: Adobe Stock 595963299 (twin sparkler on black, free, isGenTech false), not in the repo.
Client/stylist faces show in the mirror at 6.7-8.9, 12.9-15.9, 19.2-20.6 s of the source: those windows are never used.
PREVIEW=1 saves one still per shot. POST=1 builds the slides only."""
import os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageFilter, ImageOps
D = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(os.path.dirname(D), "asma_flash_sale/src")
S = "/tmp/claude-0/s/092276988535/scratchpad/asma2"
sys.path.insert(0, os.path.expanduser("~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402
W, FPS, B = 1080, 30, 60 / 117.4538
WHITE = (255, 255, 255)
X264 = ["-c:v", "libx264", "-threads", "2", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(FPS), "-video_track_timescale", "15360",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-an"]
F = {"sc": ht.script, "se": ht.serif, "sa": ht.sans}


def ov(rows, H=1920, logo=None, dim=None):
    """rows: (y, text, font, size), each centred on x=540. dim: (y0, y1, alpha) soft darkening, held below y1."""
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y, s, f, z in rows:
        one = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ht.shadow_text(one, (540, y), s, ht.fit(s, F[f], z, 880), WHITE, blur=3, alpha=0)
        bb = one.getbbox(); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(one, (round(540 - (bb[0] + bb[2]) / 2), 0)); o.alpha_composite(lay)
    if logo:
        lg = ht.logo("white", logo[1]); bb = lg.getbbox()
        o.alpha_composite(lg, (round(540 - (bb[0] + bb[2]) / 2), logo[0]))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g.putalpha(o.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .75)))
    if dim:
        r = np.clip((np.arange(H) - dim[0]) / max(1, dim[1] - dim[0]), 0, 1); r = r * r * (3 - 2 * r) * dim[2] * 255
        q = Image.new("RGBA", (W, H), (0, 0, 0, 0)); q.putalpha(Image.fromarray(np.repeat(r[:, None], W, 1).astype(np.uint8)))
        q.alpha_composite(g); g = q
    g.alpha_composite(o)
    return g


def photo(n):
    return ImageOps.exif_transpose(Image.open(f"{A}/{n}.jpg")).convert("RGB")


VID, SPK = f"{A}/asma_blonde_video.mp4", f"{S}/spark.mov"
CROWN, ENDS = (.51, .372, .74), (.47, .618, .76)          # p2_close: centre x, centre y, crop width (fractions)
BOT = (1000, 1450, .6)
SH = [(0, 4, VID, 5.05, ov([(1270, "Silver blend?", "se", 150)], dim=BOT)),
      (4, 7, "p2_close", CROWN, ov([(1290, "Blended from the top", "sc", 150)], dim=BOT)),
      (7, 10, "p2_close", ENDS, ov([(1290, "right to the ends", "sc", 150)], dim=BOT)),
      (10, 14, SPK, 7.0, ov([(1040, "New year.", "se", 124), (1180, "New silver blend.", "sc", 170)])),
      (14, 18, VID, 10.7, None),
      (18, 22, VID, 16.15, None),
      (22, 30, VID, 21.0, ov([(640, "Silver blend by Asma", "sc", 150), (810, "Would you try a silver blend? Tell us below.", "sa", 46), (945, "Call and ask for Asma", "sa", 42),
                              (1025, "306-931-3010", "sa", 60), (1120, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 36)], logo=(330, .38), dim=(-900, 500, .5)))]


def shot(k):
    a, b, src, p, t = SH[k]; N = round(b * B * FPS) - round(a * B * FPS); out = f"{S}/shot{k}.mp4"; prev = os.environ.get("PREVIEW")
    t = t or Image.new("RGBA", (W, 1920), (0, 0, 0, 0)); t.save(f"{S}/t{k}.png")
    if src.startswith("p"):                                # photo, slow push in
        im = photo(src); mid = f"{S}/ph{k}.mov"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x1920", "-r", "30", "-i", "-", "-c:v", "libx264rgb", "-crf", "6", "-preset", "veryfast", mid], stdin=subprocess.PIPE)
        for i in range(N + 2):
            z = im.width * p[2] / W / (1 + .05 * i / N)
            ff.stdin.write(im.transform((W, 1920), Image.AFFINE, (z, 0, im.width * p[0] - z * 540, 0, z, im.height * p[1] - z * 960), Image.BICUBIC).tobytes())
        ff.stdin.close(); ff.wait(); src, p = mid, 0
        vf = "scale=out_color_matrix=bt709:out_range=tv"
    else:
        vf = f"fps={FPS},setpts=N/{FPS}/TB,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1"
        if src == VID:
            vf += ",hqdn3d=1.5:1.5:3:3,cas=.4,eq=contrast=1.05:brightness=.02:gamma=1.02"
    fade = "" if k == 0 else ",fade=in:st=0.05:d=0.25:alpha=1"
    end = ["-ss", "0.9", "-frames:v", "1", f"{S}/pv{k}.png"] if prev else ["-frames:v", str(N)] + X264 + [out]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(p), "-i", src, "-loop", "1", "-framerate", "30", "-i", f"{S}/t{k}.png", "-filter_complex",
                    f"[0:v]{vf}[v];[1:v]format=rgba{fade}[t];[v][t]overlay=format=auto"] + end, check=True)
    return out


def slides():
    def crop(n, cx, cy, w):                                # 4:5 crop, fractions of the photo
        im = photo(n); cw = im.width * w; ch = cw * 1.25; x = min(max(cx * im.width - cw / 2, 0), im.width - cw); y = min(max(cy * im.height - ch / 2, 0), im.height - ch)
        return im.crop((round(x), round(y), round(x + cw), round(y + ch))).resize((1080, 1350), Image.LANCZOS)
    low = (900, 1230, .55)
    P = [(crop("p3_station", .5, 1, 1), ov([(1200, "Silver blend?", "se", 140), (1290, "Swipe", "sa", 34)], 1350, dim=low)),
         (crop("p2_close", .5, .26, .9), ov([(1215, "Blended from the top", "sc", 140)], 1350, dim=low)),
         (crop("p2_close", .47, .66, .9), ov([(1215, "right to the ends", "sc", 140)], 1350, dim=low)),
         (crop("p1_wide", .5, .47, 1), ov([(1215, "Long layers that move", "sc", 140)], 1350, dim=low)),
         (crop("p2_close", .5, .5, 1), ov([(330, "New year, silver blend", "se", 100), (440, "Save this for your next appointment", "sa", 40), (590, "Silver blend, top to ends", "sc", 100), (710, "Long, light layers", "sc", 100),
                                          (830, "Soft, curved ends", "sc", 100), (1010, "Silver blend by Asma", "sa", 46), (1075, "Call and ask for Asma: 306-931-3010", "sa", 40),
                                          (1135, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 34)], 1350, logo=(120, .34), dim=(-900, 100, .58)))]
    for i, (im, t) in enumerate(P, 1):
        im = im.convert("RGBA"); im.alpha_composite(t); im.convert("RGB").save(f"{D}/post_{i}.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    slides()
    if not os.environ.get("POST"):
        with ProcessPoolExecutor(4) as ex:
            L = list(ex.map(shot, range(len(SH))))
        if not os.environ.get("PREVIEW"):
            open(f"{S}/l.txt", "w").write("".join(f"file '{p}'\n" for p in L))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/l.txt", "-c", "copy", "-movflags", "+faststart", f"{D}/CHATTERS_ASMA_silver_SILENT.mp4"], check=True)
    print("CTA", 22 * B)
