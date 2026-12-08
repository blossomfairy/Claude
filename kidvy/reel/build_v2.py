"""Kidvy Pickup reel v2, human-led: licensed Adobe Stock people (client Drive > Media > Adobe_Stock) + app cards.
9:16 1080x1920 30 fps, 17.5 s, FR + EN. 120 BPM, every cut on a beat; lift on the hand-off (8.0 s); final chord at 14.0.

Run: node kidvy/reel/assets.js && node kidvy/reel/assets_v2.js && python3 -I kidvy/reel/build_v2.py [segs] [fr|en ...]
Sources: kidvy/reel/stock_src/AdobeStock_<id>.mov (originals, git-ignored). Crops are native 9:16 windows of the 4K frame
(downscaled, never upscaled, never padded). Text/app info inside the Meta Reels box x 65-1015, y 269-1248.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as v1  # noqa: E402

HERE = v1.HERE
SRC = os.path.join(HERE, "stock_src")
SEG = os.path.join(HERE, "out", "_segs_v2")
A = v1.A
W, H, FPS, DUR, BOX = v1.W, v1.H, v1.FPS, 17.5, v1.BOX
GRADE = "eq=contrast=1.04:brightness=0.015:saturation=1.06:gamma=1.02,colorbalance=rm=0.025:bm=-0.02"  # = ad30 house grade

# (t0, dur, clip, in s, crop centre x at start, at end, zoom, note)
EDL = [
    (0.0, 2.0, "678770640", 0.40, 0.50, 0.49, 1.00, "hook: the girl runs to her dad along the school"),
    (2.0, 1.0, "624086363", 6.00, 0.58, 0.58, 1.00, "problem: the line waits, a man checks his watch, an eye-roll"),
    (3.0, 1.0, "424171310", 2.50, 0.70, 0.70, 1.00, "problem: staff call names on a walkie-talkie"),
    (4.0, 2.0, "283680613", 2.00, 0.56, 0.56, 1.00, "turn: the parent's phone, « Je suis là »"),
    (6.0, 2.0, "1831479379", 2.00, 0.57, 0.57, 1.00, "the class sees it on the tablet"),
    (8.0, 2.0, "678770640", 2.40, 0.48, 0.40, 1.00, "hand-off: arms open, hug (music lift)"),
    (10.0, 2.0, "678770640", 7.00, 0.46, 0.45, 1.00, "payoff: both faces laughing"),
    (12.0, 2.0, "753350890", 7.00, 0.42, 0.42, 1.00, "peace of mind: hand in hand, her smile"),
]
END_T = 14.0


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,pix_fmt,color_space,color_range", "-of", "json", path], capture_output=True, text=True)
    return json.loads(r.stdout)["streams"][0]


def seg(i, s):
    t0, dur, clip, inpt, cx0, cx1, z, _ = s
    src = os.path.join(SRC, f"AdobeStock_{clip}.mov")
    p = probe(src)
    iw, ih = p["width"], p["height"]
    ch = ih / z
    cw = ch * 9 / 16
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2  # even crops (10-bit 4:2:2 sources solarise on odd x/w)
    assert ch >= 1920 * 1.06 or z == 1.0, f"{clip}: crop {cw}x{ch} would upscale"
    xexpr = f"'2*trunc(({cx0}+({cx1}-({cx0}))*t/{dur})*{iw}/2-{cw}/4)'"
    yexpr = f"{(ih - ch) // 2 // 2 * 2}" if z == 1.0 else f"{int(ih * 0.12) // 2 * 2}"
    pre = "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709," if not p.get("color_space") else ""
    rng = "in_range=pc:" if p.get("color_range") == "pc" or p["pix_fmt"].startswith("yuvj") else ""
    vf = (f"{pre}crop={cw}:{ch}:{xexpr}:{yexpr},scale=1080:1920:flags=lanczos:{rng}out_range=tv,"
          f"fps=30,{GRADE},format=yuv420p")
    out = os.path.join(SEG, f"{i:02d}.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", str(inpt), "-t", f"{dur + 0.2:.3f}", "-i", src,
                    "-vf", vf, "-frames:v", str(round(dur * FPS)), "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], check=True)
    return out


def segs():
    os.makedirs(SEG, exist_ok=True)
    paths = [seg(i, s) for i, s in enumerate(EDL)]
    lst = os.path.join(SEG, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in paths))
    base = os.path.join(SEG, "base.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base], check=True)
    return base


def load(lang, key):
    return v1.load(lang, key)


def fit(im, maxw=None, maxh=None):
    s = 1.0
    if maxw:
        s = min(s, maxw / im.width)
    if maxh:
        s = min(s, maxh / im.height)
    return s


def bottom_y(im, s=1.0, bottom=1236):
    return bottom - im.height * s / 2


def frame(lang, n, base, R, boxes):
    t = n / FPS
    if t >= END_T:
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

    def sup(key, t0, where):  # super on a white card, visible on the cut frame, slight rise
        im = R[key]
        a = v1.ease((t - t0 + 1 / FPS) / 0.3)
        y = 290 + im.height / 2 if where == "top" else bottom_y(im)
        y += 30 * (1 - a) * (1 if where == "top" else -1)  # moves inward, never past the safe box
        v1.place(c, im, W / 2, y, 1.0, 0.45 + 0.55 * a, boxes)
        return im

    if t < 2.0:
        sup("v2_c1", 0.0, "bottom")
    elif t < 4.0:
        sup("v2_c2", 2.0, "bottom")
    elif t < 6.0:
        im = sup("v2_c3", 4.0, "top")
        pan = R["p_notified"] if t >= 5.0 else R["p_here"]
        k = v1.ease((t - 4.1) / 0.3)
        press = 0.985 if 4.88 <= t < 5.0 else 1.0
        s = 0.92 * (0.92 + 0.08 * k) * (1 + 0.006 * (t - 4.0)) * press
        top = 290 + im.height + 28
        v1.place(c, pan, W / 2, top + R["p_notified"].height * 0.93 / 2, s, k, boxes)
    elif t < 8.0:
        sup("v2_c4", 6.0, "top")
        ch = R["v2_chip"]
        s0 = fit(ch, 680)
        a, sc = v1.pop(t, 6.5, 0.25, 1.08)
        sc = s0 * sc * (1 + 0.005 * max(0.0, t - 6.5))
        v1.place(c, ch, 70 + ch.width * sc / 2, 1240 - ch.height * sc / 2, sc, a, boxes)  # anchored bottom-left
    elif t < 10.0:
        sup("v2_c5", 8.0, "bottom")
    elif t < 12.0:
        p = R["v2_pill"]
        a, sc = v1.pop(t, 10.4, 0.25, 1.08)
        v1.place(c, p, W / 2, 300 + p.height / 2, sc * (1 + 0.005 * max(0.0, t - 10.4)), a, boxes)  # top: clear of both faces
    else:
        sup("v2_c6", 12.0, "bottom")
    return c.convert("RGB")


def render(lang, base_path):
    R = {k: load(lang, k) for k in ["p_here", "p_notified"]}
    for k in ["c1", "c2", "c3", "c4", "c5", "c6", "chip", "pill"]:
        R[f"v2_{k}"] = load(lang, f"v2_{k}")
    R["endcard"] = Image.open(os.path.join(A, f"{lang}_endcard.png")).convert("RGBA")
    x0, y0, x1, y1 = Image.open(os.path.join(A, f"{lang}_endcard.png")).convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
    cy = (BOX[1] + BOX[3]) / 2
    R["endcard_box"] = lambda s: (W / 2 + (x0 - W / 2) * s, cy + (y0 - cy) * s, W / 2 + (x1 - W / 2) * s, cy + (y1 - cy) * s)
    dec = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", base_path, "-vf", "scale=in_color_matrix=bt709:in_range=tv",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    dst = os.path.join(v1.OUT, f"_pic_v2_{lang}.mp4")
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-g", "30",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", dst], stdin=subprocess.PIPE)
    worst = [W, H, 0, 0]
    fb = W * H * 3
    for n in range(int(DUR * FPS)):
        base = None
        if n < int(END_T * FPS):
            buf = dec.stdout.read(fb)
            assert len(buf) == fb, f"base video short at frame {n}"
            base = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        boxes = []
        enc.stdin.write(frame(lang, n, base, R, boxes).tobytes())
        for b in boxes:
            worst = [min(worst[0], b[0]), min(worst[1], b[1]), max(worst[2], b[2]), max(worst[3], b[3])]
    dec.stdout.close(); dec.wait()
    enc.stdin.close()
    if enc.wait():
        sys.exit("encode failed")
    return dst, worst


if __name__ == "__main__":
    base = segs() if ("segs" in sys.argv or not os.path.exists(os.path.join(SEG, "base.mp4"))) else os.path.join(SEG, "base.mp4")
    langs = [x for x in sys.argv[1:] if x in ("fr", "en")] or ["fr", "en"]
    raw = v1.music(os.path.join(v1.OUT, "_music_v2_raw.wav"), prog=("G", "D", "Em", "C", "G", "D", "C", "G"), lift_bar=4, dur=DUR)
    wav = v1.master_audio(raw, os.path.join(v1.OUT, "music_reel_v2_master.wav"))
    os.remove(raw)
    report = {}
    for lang in langs:
        pic, worst = render(lang, base)
        dst = os.path.join(v1.OUT, f"kidvy_pickup_reel_9x16_{lang}_v2_people.mp4")
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", str(DUR), "-movflags", "+faststart", dst], check=True)
        os.remove(pic)
        exp = v1.loud(dst)
        m4a = os.path.join(v1.OUT, f"_128_{lang}.m4a")
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", dst, "-vn", "-c:a", "aac", "-b:a", "128k", m4a], check=True)
        p128 = v1.loud(m4a)["TP"]
        os.remove(m4a)
        inside = worst[0] >= BOX[0] and worst[1] >= BOX[1] and worst[2] <= BOX[2] and worst[3] <= BOX[3]
        report[lang] = {"file": os.path.relpath(dst, HERE), "export": exp, "tp_128k_reencode": p128,
                        "graphics_bbox": [round(v) for v in worst], "inside_meta_box": inside}
        print(json.dumps(report[lang]))
    json.dump(report, open(os.path.join(v1.OUT, "qc_build_v2.json"), "w"), indent=1)
