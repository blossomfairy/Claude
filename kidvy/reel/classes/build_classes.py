"""Kidvy live online classes reel (kidvy.com home page), 9:16 1080x1920 30 fps, 17.5 s, FR + EN.
Same grid as the Pickup reel v2: 120 BPM, 1 bar = 2.0 s, every cut on a beat, lift at 8.0 s, final chord + end card at 14.0 s.

Run: node kidvy/reel/classes/assets_classes.js && python3 -I kidvy/reel/classes/build_classes.py [segs] [fr|en ...]
Sources: kidvy/reel/classes/stock_src/AdobeStock_<id>.mov (licensed 4K originals, git-ignored). Crops are native 9:16 windows
of the 4K frame (1215x2160 -> 1080x1920, downscaled only). Every clip shows a live online lesson (Kidvy is online-only).
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build as v1  # noqa: E402
import build_v2 as v2  # noqa: E402

A = os.path.join(HERE, "out", "assets")
OUT = os.path.join(HERE, "out")
W, H, FPS, DUR, BOX, END_T = v1.W, v1.H, v1.FPS, 17.5, v1.BOX, 14.0

# (t0, dur, clip, in s, crop centre x at start, at end, zoom, note)
EDL = [
    (0.0, 2.0, "383472399", 1.0, 0.38, 0.50, 1.0, "hook: live teacher on the laptop, boy on the carpet (back view)"),
    (2.0, 1.0, "468752482", 4.3, 0.57, 0.57, 1.0, "subject: music instructor with guitar, headset + mic"),
    (3.0, 1.0, "500149513", 5.0, 0.58, 0.58, 1.0, "subject: girl holds up her drawing to the class"),
    (4.0, 2.0, "341048262", 10.5, 0.70, 0.70, 1.0, "one-on-one: tutor at the blackboard on the laptop, child writing"),
    (6.0, 2.0, "435269869", 0.3, 0.60, 0.60, 1.0, "verified instructors: instructor teaching to his webcam"),
    (8.0, 2.0, "373720038", 2.0, 0.32, 0.32, 1.0, "real time: live teacher on a tablet, over the shoulder (lift)"),
    (10.0, 2.0, "488741819", 6.0, 0.50, 0.50, 1.0, "parents: girl at the kitchen counter in a live lesson"),
    (12.0, 2.0, "403164993", 6.0, 0.55, 0.66, 1.0, "ages 5-17: siblings in class, pan from the screen to the boy"),
]
v2.SRC, v2.SEG, v2.EDL = os.path.join(HERE, "stock_src"), os.path.join(OUT, "_segs"), EDL


def load(lang, key):
    im = Image.open(os.path.join(A, f"{lang}_{key}.png")).convert("RGBA")
    return im.crop(im.getbbox())


def frame(n, base, R, boxes):
    t = n / FPS
    if t >= END_T:  # end card: fade up from 45 %, slow 4 % push (same as Pickup v2)
        c = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        k = 0.45 + 0.55 * v1.ease((t - END_T + 1 / FPS) / 0.3)
        s = 1 + 0.04 * (t - END_T) / (DUR - END_T)
        cy = (BOX[1] + BOX[3]) / 2
        ec = R["endcard"].transform((W, H), Image.AFFINE, (1 / s, 0, W / 2 - W / 2 / s, 0, 1 / s, cy - cy / s), Image.BICUBIC)
        if k < 0.999:
            ec.putalpha(Image.fromarray((np.asarray(ec.getchannel("A"), np.float32) * k).astype(np.uint8)))
        c.alpha_composite(ec)
        boxes.append(R["endcard_box"](s))
        return c.convert("RGB")
    c = Image.fromarray(base).convert("RGBA")

    def sup(im, t0, where="bottom"):  # white card, visible on the cut frame, slight rise inward
        a = v1.ease((t - t0 + 1 / FPS) / 0.3)
        y = 290 + im.height / 2 if where == "top" else 1236 - im.height / 2
        y += 30 * (1 - a) * (1 if where == "top" else -1)
        v1.place(c, im, W / 2, y, 1.0, 0.45 + 0.55 * a, boxes)
        return y - im.height / 2

    beat = int(t // 2)
    if beat == 0:
        sup(R["c1"], 0.0)
    elif beat == 1:
        top = sup(R["c2"], 2.0)
        p, t0 = (R["pill_music"], 2.15) if t < 3.0 else (R["pill_art"], 3.0)
        a, sc = v1.pop(t, t0, 0.22, 1.10, cut=t0 == 3.0)
        v1.place(c, p, W / 2, top - 26 - p.height / 2, sc, a, boxes)
    elif beat == 2:
        sup(R["c3"], 4.0)
    elif beat == 3:
        sup(R[f"c4_{min(3, 1 + int((t - 6.0) / 0.4))}"], 6.0)
    elif beat == 4:
        sup(R["c5"], 8.0, "top")
    elif beat == 5:
        sup(R["c6"], 10.0)
    else:
        sup(R["c7"], 12.0)
    return c.convert("RGB")


def render(lang, base_path):
    keys = ["c1", "c2", "c3", "c5", "c6", "c7", "c4_1", "c4_2", "c4_3", "pill_music", "pill_art"]
    R = {k: load(lang, k) for k in keys}
    ecp = os.path.join(A, f"{lang}_endcard.png")
    R["endcard"] = Image.open(ecp).convert("RGBA")
    x0, y0, x1, y1 = Image.open(ecp).convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
    cy = (BOX[1] + BOX[3]) / 2
    R["endcard_box"] = lambda s: (W / 2 + (x0 - W / 2) * s, cy + (y0 - cy) * s, W / 2 + (x1 - W / 2) * s, cy + (y1 - cy) * s)
    dec = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", base_path, "-vf", "scale=in_color_matrix=bt709:in_range=tv",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    dst = os.path.join(OUT, f"_pic_{lang}.mp4")
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-g", "30",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", dst], stdin=subprocess.PIPE)
    worst, fb = [W, H, 0, 0], W * H * 3
    for n in range(int(DUR * FPS)):
        base = None
        if n < int(END_T * FPS):
            buf = dec.stdout.read(fb)
            assert len(buf) == fb, f"base video short at frame {n}"
            base = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        boxes = []
        enc.stdin.write(frame(n, base, R, boxes).tobytes())
        for bx in boxes:
            worst = [min(worst[0], bx[0]), min(worst[1], bx[1]), max(worst[2], bx[2]), max(worst[3], bx[3])]
    dec.stdout.close(); dec.wait()
    enc.stdin.close()
    if enc.wait():
        sys.exit("encode failed")
    return dst, worst


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    seg_base = os.path.join(v2.SEG, "base.mp4")
    base = v2.segs() if ("segs" in sys.argv or not os.path.exists(seg_base)) else seg_base
    langs = [x for x in sys.argv[1:] if x in ("fr", "en")] or ["fr", "en"]
    raw = v1.music(os.path.join(OUT, "_music_raw.wav"), prog=("C", "G", "Em", "D", "C", "G", "C", "G"), lift_bar=4, dur=DUR)
    wav = v1.master_audio(raw, os.path.join(OUT, "music_classes_master.wav"))
    os.remove(raw)
    report = {}
    for lang in langs:
        pic, worst = render(lang, base)
        dst = os.path.join(OUT, f"kidvy_live_classes_reel_9x16_{lang}.mp4")
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", str(DUR), "-movflags", "+faststart", dst], check=True)
        os.remove(pic)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", "1.2", "-i", dst, "-frames:v", "1", "-q:v", "2",
                        os.path.join(OUT, f"kidvy_live_classes_reel_poster_{lang}.jpg")], check=True)
        inside = worst[0] >= BOX[0] and worst[1] >= BOX[1] and worst[2] <= BOX[2] and worst[3] <= BOX[3]
        report[lang] = {"file": os.path.relpath(dst, HERE), "export": v1.loud(dst), "graphics_bbox": [round(v) for v in worst],
                        "inside_meta_box": inside}
        print(json.dumps(report[lang]))
    json.dump(report, open(os.path.join(OUT, "qc_build.json"), "w"), indent=1)
