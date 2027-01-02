"""Rose "Me, this week" New Year reel (117.45 bpm). usage: build.py A|B   (PREVIEW=1 saves one still per shot)
A: Rose's blow-dry + the reveal on camera. The client's face shows, so A stays OUT of this public repo until the client agrees.
B: hair-only photos, no faces.
One stock clip: Adobe Stock 486768589 (sleepy dog, free, isGenTech false). Sources live in the scratchpad, not in the repo."""
import glob, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageOps
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(D), "asma_silver"))
from build import B, FPS, W, X264, ov  # noqa: E402  same type, logo and encode settings as the Asma reel
S = "/tmp/claude-0/s/092276988535/scratchpad/rose2"; U = "/root/.claude/uploads/331784e4-00c9-5709-96bf-2bb24b1e2d84"
VID = f"{U}/167b67d0-IMG_1587.mp4"                         # filmed mirrored: always hflip
DOG = f"{S}/pin4k.mov" if os.path.exists(f"{S}/pin4k.mov") else f"{S}/pin.mov"
P1, P2, P3 = (f"{U}/{n}-image.jpg" for n in ("3ebeea25", "bc96b96e", "58b97c3a"))
V = sys.argv[1] if len(sys.argv) > 1 else "A"


def top(rows):
    """Text over a soft darkening that fades out down the frame."""
    t = ov(rows); r = np.clip(1 - np.arange(1920) / 900, 0, 1); r = r * r * (3 - 2 * r) * .55 * 255
    q = Image.new("RGBA", (W, 1920), (0, 0, 0, 0)); q.putalpha(Image.fromarray(np.repeat(r[:, None], W, 1).astype(np.uint8)))
    q.alpha_composite(t); return q


ME = top([(400, "Me, this week", "se", 140)])
WAIT = top([(265, "Wait.", "se", 130), (385, "It's almost New Year's Eve?", "se", 78)])
HELP = top([(400, "Rose, help.", "se", 140)])
NYE = top([(250, "Me,", "se", 120), (395, "New Year's Eve", "sc", 180)])
CTA = ov([(640, "Hair by Rose", "sc", 190), (820, "Send this to the friend still in pyjamas.", "sa", 44), (950, "Book Rose at chatters.ca or call", "sa", 42),
          (1030, "306-931-3010", "sa", 60), (1125, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 36)], logo=(330, .38), dim=(-900, 500, .55))
# start beat, end beat, source, position, overlay, text delay in beats
# position: video = (start s, centre x, centre y, crop height) ; photo = (centre x, centre y, crop width, zoom change) ; all fractions
SH = {"A": [(0, 5, DOG, (10.0, .66, .52, .96), ME, 0), (5, 9, DOG, (15.3, .55, .5, .96), WAIT, 0),
            (9, 12, VID, (36.9, .47, .54, .86), HELP, 0), (12, 14, VID, (43.6, .47, .54, .86), None, 0),
            (14, 20, VID, (58.83, .47, .55, .86), NYE, 2), (20, 24, VID, (100.5, .5, .57, .86), None, 0),
            (24, 28, P3, (.5, .5, .75, .06), None, 0), (28, 36, P1, (.49, .5, .75, .05), CTA, 0)],
      "B": [(0, 5, DOG, (10.0, .66, .52, .96), ME, 0), (5, 9, DOG, (15.3, .55, .5, .96), WAIT, 0),
            (9, 12, DOG, (24.0, .6, .52, .96), HELP, 0), (12, 17, P3, (.5, .5, .75, .06), NYE, 0),
            (17, 20, P2, (.46, .62, .55, .06), None, 0), (20, 24, P1, (.49, .6, .6, -.06), None, 0), (24, 32, P2, (.46, .5, .75, .05), CTA, 0)]}[V]


def shot(k):
    a, b, src, p, t, dl = SH[k]; N = round(b * B * FPS) - round(a * B * FPS); out = f"{S}/{V}{k}.mp4"
    (t or Image.new("RGBA", (W, 1920), (0, 0, 0, 0))).save(f"{S}/{V}t{k}.png"); ss = 0
    if src.endswith(".jpg"):
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); mid = f"{S}/{V}ph{k}.mov"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x1920", "-r", "30", "-i", "-", "-c:v", "libx264rgb", "-crf", "6", "-preset", "veryfast", mid], stdin=subprocess.PIPE)
        for i in range(N + 2):
            z = im.width * p[2] / W / (1 + abs(p[3]) * (i / N if p[3] > 0 else 1 - i / N))
            x = min(max(im.width * p[0] - z * 540, 0), im.width - z * W); y = min(max(im.height * p[1] - z * 960, 0), im.height - z * 1920)
            ff.stdin.write(im.transform((W, 1920), Image.AFFINE, (z, 0, x, 0, z, y), Image.BICUBIC).tobytes())
        ff.stdin.close(); ff.wait(); src = mid; vf = "scale=out_color_matrix=bt709:out_range=tv"
    else:
        ss, cx, cy, h = p
        vf = ("hflip," if src == VID else "") + (f"fps={FPS},setpts=N/{FPS}/TB,crop=w='ih*{h}*9/16':h='ih*{h}':x='min(max(iw*{cx}-ow/2,0),iw-ow)':y='min(max(ih*{cy}-oh/2,0),ih-oh)',"
                                                 "scale=1080:1920:flags=lanczos,setsar=1")
        if src == VID:
            vf += ",hqdn3d=1.5:1.5:3:3,cas=.4,eq=contrast=1.04:brightness=.015"
    fade = "" if k == 0 else f",fade=in:st={.05 + dl * B:.3f}:d=0.2:alpha=1"
    end = ["-ss", f"{min(1.5, N / FPS - .1):.2f}", "-frames:v", "1", f"{S}/{V}pv{k}.png"] if os.environ.get("PREVIEW") else ["-frames:v", str(N)] + X264 + [out]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", src, "-loop", "1", "-framerate", "30", "-i", f"{S}/{V}t{k}.png", "-filter_complex",
                    f"[0:v]{vf}[v];[1:v]format=rgba{fade}[t];[v][t]overlay=format=auto"] + end, check=True)
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        L = list(ex.map(shot, range(len(SH))))
    if not os.environ.get("PREVIEW"):
        open(f"{S}/{V}.txt", "w").write("".join(f"file '{p}'\n" for p in L))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{S}/{V}.txt", "-c", "copy", "-movflags", "+faststart", f"{S}/{V}_SILENT.mp4"], check=True)
    print("reveal", {"A": 16, "B": 12}[V] * B)
