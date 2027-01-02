"""Asma "When you ask for waves" before/after reel (80 bpm feel) + 5-slide post. Client footage: Lawson Heights, hair by Asma.
One stock clip: Adobe Stock 356296845 (ocean wave, free, isGenTech false). Music: Adobe Stock 593906654.
Skipped on purpose: video 13.4-15 s and photo 2 (people in the mirror). Outputs stay in the scratchpad until the client agrees. PREVIEW=1 stills only."""
import importlib.util, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
sp = importlib.util.spec_from_file_location("marina", f"{R}/marina_line/build.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
S = m.S = "/tmp/claude-0/s/092276988535/scratchpad/asma3"; B = .75; ov, crop, FPS = m.ov, m.crop, m.FPS
BEF, AFT, AF2 = (Image.open(f"{S}/p{i}.jpg").convert("RGB") for i in (1, 4, 3))
LOW = (1000, 1450, .6); HOOK = [(1290, "When you ask", "se", 128), (1430, "for waves\u2026", "se", 128)]


def split(h):
    im = Image.new("RGB", (1080, h)); k = h // 2
    im.paste(crop(BEF, .5, .47, 1, 1080, k), (0, 0)); im.paste(crop(AFT, .5, .5, 1, 1080, k), (0, k)); return im


CTA = ov([(640, "Hair by Asma", "sc", 190), (815, "Send this to a friend who needs a hair day.", "sa", 42), (945, "Book Asma at chatters.ca or call", "sa", 42),
          (1025, "306-931-3010", "sa", 60), (1120, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 36)], logo=(330, .38), dim=(-900, 500, .6))
m.SH = [(0, 3, BEF, (.5, .5, .74, .05), ov(HOOK, dim=LOW)),
        (3, 5, "wave", (WV := float(os.environ.get("WV", 3.9)), .42, .5, 1), ov([(1500, "Not these.", "se", 160)], dim=(1150, 1600, .5))),
        (5, 8, AFT, (.47, .5, .75, .05), ov([(1350, "These.", "se", 190)], dim=LOW)),
        (8, 10, "slow1", (0, .5, .5, .98), None),
        (10, 12, "v", (8.9, .5, .5, .98), None),
        (12, 15, split(1920), (.5, .5, 1, .03), ov([(250, "Before", "sc", 130), (1210, "After", "sc", 130)])),
        (15, 20, AF2, (.48, .5, .75, .06), CTA)]
m.N = [round(b * B * FPS) - round(a * B * FPS) for a, b, *_ in m.SH]


def slides():
    dim = (830, 1230, .6); wave = Image.open(f"{S}/wave.png").convert("RGB")
    P = [(crop(BEF, .5, .45, 1, 1080, 1350), ov([(1060, "When you ask", "se", 120), (1190, "for waves\u2026", "se", 120), (1290, "Swipe", "sa", 34)], 1350, dim=dim)),
         (crop(wave, .42, .5, .42, 1080, 1350), ov([(1160, "Not these.", "se", 150)], 1350, dim=dim)),
         (crop(AFT, .5, .5, 1, 1080, 1350), ov([(1200, "These.", "se", 180)], 1350, dim=dim)),
         (split(1350), ov([(190, "Before", "sc", 120), (865, "After", "sc", 120)], 1350)),
         (crop(AF2, .5, .5, 1, 1080, 1350), ov([(450, "Hair by Asma", "sc", 170), (600, "Save this for your next appointment.", "sa", 42), (740, "Book Asma at chatters.ca or call", "sa", 40),
                                                (815, "306-931-3010", "sa", 56), (900, "Chatters, Lawson Heights Mall, Saskatoon", "sa", 34)], 1350, logo=(180, .36), dim=(-900, 200, .62)))]
    for i, (im, t) in enumerate(P, 1):
        im = im.convert("RGBA"); im.alpha_composite(t); im.convert("RGB").save(f"{S}/out/CHATTERS_ASMA_waves_post_{i}.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    ff = ["ffmpeg", "-v", "error", "-y"]
    subprocess.run(ff + ["-i", f"{S}/wave.mov", "-an", "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", f"{S}/wave.mp4"], check=True)
    subprocess.run(ff + ["-ss", str(WV + 1), "-i", f"{S}/wave.mp4", "-frames:v", "1", f"{S}/wave.png"], check=True)
    subprocess.run(ff + ["-ss", "0.3", "-t", "1.3", "-i", f"{S}/v.mp4", "-vf", "setpts=1.8*PTS,fps=30", "-an", "-c:v", "libx264", "-crf", "8", "-preset", "veryfast", f"{S}/slow1.mp4"], check=True)   # hair flick, true 120 fps slow motion
    slides()
    with ThreadPoolExecutor(4) as ex:
        L = list(ex.map(m.shot, range(len(m.SH))))
    if not os.environ.get("PREVIEW"):
        open(f"{S}/l.txt", "w").write("".join(f"file '{p}'\n" for p in L))
        subprocess.run(ff + ["-f", "concat", "-safe", "0", "-i", f"{S}/l.txt", "-c", "copy", "-movflags", "+faststart", f"{S}/out/SILENT.mp4"], check=True)
