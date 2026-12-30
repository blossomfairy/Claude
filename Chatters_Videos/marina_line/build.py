"""Marina "See that line?" before/after reel (99.38 bpm) + 4-slide post. Client footage: Lawson Heights, hair by Marina.
One stock clip: Adobe Stock 472714169 (pencil line, free, isGenTech false) played BACKWARDS so the line disappears.
Client's face shows in v3 0-4.4 s, v2 0-3.7 s and the side photo's left edge: never used / cropped out. PREVIEW=1 stills only."""
import os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(D), "asma_silver"))
from build import FPS, W, X264, ov  # noqa: E402  shared type, logo and encode settings
S = "/tmp/claude-0/s/092276988535/scratchpad/marina2"; U = "/root/.claude/uploads/331784e4-00c9-5709-96bf-2bb24b1e2d84"
B = 60 / 99.384
BEF, AFT, SIDE = (Image.open(f"{U}/{n}-image.jpg").convert("RGB") for n in ("34e240ec", "e63a829f", "4db4cd87"))
LOW = (900, 1400, .6)


def crop(im, cx, cy, w, ow, oh):
    cw = im.width * w; ch = cw * oh / ow; x = min(max(cx * im.width - cw / 2, 0), im.width - cw); y = min(max(cy * im.height - ch / 2, 0), im.height - ch)
    return im.crop((round(x), round(y), round(x + cw), round(y + ch))).resize((ow, oh), Image.LANCZOS)


def split(h):
    im = Image.new("RGB", (W, h)); k = h // 2
    im.paste(crop(BEF, .5, .5, .96, W, k), (0, 0)); im.paste(crop(AFT, .46, .47, .96, W, k), (0, k)); return im


CTA = ov([(640, "Hair by Marina", "sc", 180), (815, "Send this to the friend with the line.", "sa", 44), (945, "Book Marina at chatters.ca or call", "sa", 42),
          (1025, "306-931-3010", "sa", 60), (1120, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 36)], logo=(330, .38), dim=(-900, 500, .55))
# start beat, end beat, source, position, overlay. video: (start s, cx, cy, crop height) ; photo: (cx, cy, crop width, zoom)
SH = [(0, 4, "v1", (.35, .5, .55, .88), ov([(1330, "See that line?", "se", 145)], dim=LOW)),
      (4, 6, BEF, (.52, .52, .62, .08), None),
      (6, 9, "rev", (0, .52, .5, 1), ov([(560, "Marina, please.", "se", 124)])),
      (9, 13, AFT, (.46, .47, .98, .05), ov([(1330, "What line?", "se", 160)], dim=LOW)),
      (13, 15, "v2", (8.45, .5, .52, .92), None),
      (15, 17, "v3", (4.62, .5, .55, .92), None),
      (17, 21, split(1920), (.5, .5, 1, .03), ov([(150 + 130, "Before", "sc", 130), (960 + 170, "After", "sc", 130)])),
      (21, 28, AFT, (.46, .5, .8, .06), CTA)]
N = [round(b * B * FPS) - round(a * B * FPS) for a, b, *_ in SH]


def shot(k):
    _, _, src, p, t = SH[k]; n = N[k]; out = f"{S}/m{k}.mp4"; (t or Image.new("RGBA", (W, 1920), (0, 0, 0, 0))).save(f"{S}/t{k}.png"); ss = 0
    if not isinstance(src, str):
        f = f"{S}/ph{k}.mov"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x1920", "-r", "30", "-i", "-", "-c:v", "libx264rgb", "-crf", "6", "-preset", "veryfast", f], stdin=subprocess.PIPE)
        for i in range(n + 2):
            z = src.width * p[2] / W / (1 + p[3] * i / n); x = min(max(src.width * p[0] - z * 540, 0), src.width - z * W); y = min(max(src.height * p[1] - z * 960, 0), src.height - z * 1920)
            ff.stdin.write(src.transform((W, 1920), Image.AFFINE, (z, 0, x, 0, z, y), Image.BICUBIC).tobytes())
        ff.stdin.close(); ff.wait(); vf = "scale=out_color_matrix=bt709:out_range=tv,cas=.35"
    else:
        ss, cx, cy, h = p; f = f"{S}/{src}.mov" if src == "rev" else f"{S}/{src}.mp4"
        vf = (f"fps={FPS},setpts=N/{FPS}/TB,crop=w='ih*{h}*9/16':h='ih*{h}':x='min(max(iw*{cx}-ow/2,0),iw-ow)':y='min(max(ih*{cy}-oh/2,0),ih-oh)',"
              "scale=1080:1920:flags=lanczos,setsar=1") + ("" if src == "rev" else ",hqdn3d=1.5:1.5:3:3,cas=.5")
    fade = "" if k == 0 else ",fade=in:st=0.05:d=0.2:alpha=1"
    end = ["-ss", f"{n / FPS * .75:.2f}", "-frames:v", "1", f"{S}/pv{k}.png"] if os.environ.get("PREVIEW") else ["-frames:v", str(n)] + X264 + [out]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", f, "-loop", "1", "-framerate", "30", "-i", f"{S}/t{k}.png", "-filter_complex",
                    f"[0:v]{vf}[v];[1:v]format=rgba{fade}[t];[v][t]overlay=format=auto"] + end, check=True)
    return out


def slides():
    dim = (850, 1230, .6)
    P = [(crop(BEF, .52, .5, .98, 1080, 1350), ov([(1190, "See that line?", "se", 135), (1285, "Swipe", "sa", 34)], 1350, dim=dim)),
         (crop(AFT, .46, .46, 1, 1080, 1350), ov([(1200, "What line?", "se", 145)], 1350, dim=dim)),
         (split(1350), ov([(230, "Before", "sc", 120), (675 + 150, "After", "sc", 120)], 1350)),
         (crop(SIDE, .65, .56, .7, 1080, 1350), ov([(450, "Hair by Marina", "sc", 160), (600, "Save this for your next appointment.", "sa", 42), (740, "Book Marina at chatters.ca or call", "sa", 40),
                                                     (815, "306-931-3010", "sa", 56), (900, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 34)], 1350, logo=(180, .36), dim=(-900, 200, .58)))]
    for i, (im, t) in enumerate(P, 1):
        im = im.convert("RGBA"); im.alpha_composite(t); im.convert("RGB").save(f"{D}/post_{i}.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.45", "-t", "2.0", "-i", f"{S}/e2.mov", "-vf", "fps=30,reverse", "-an", "-c:v", "libx264", "-crf", "8", "-preset", "veryfast", f"{S}/rev.mov"], check=True)
    slides()
    with ProcessPoolExecutor(4) as ex:
        L = list(ex.map(shot, range(len(SH))))
    if not os.environ.get("PREVIEW"):
        open(f"{S}/l.txt", "w").write("".join(f"file '{p}'\n" for p in L))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/l.txt", "-c", "copy", "-movflags", "+faststart", f"{D}/CHATTERS_MARINA_line_SILENT.mp4"], check=True)
    print("reveal", 9 * B)
