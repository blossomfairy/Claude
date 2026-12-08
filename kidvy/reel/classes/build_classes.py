"""Kidvy live online classes reel (kidvy.com home page), 30 fps, 17.5 s, FR + EN, in 9x16 (1080x1920), 1x1 (1080x1080) or 16x9 (1920x1080).
Same grid as the Pickup reel v2: 120 BPM, 1 bar = 2.0 s, every cut on a beat, lift at 8.0 s, end card at 14.0 s.

Run: node kidvy/reel/classes/assets_classes.js && python3 -I kidvy/reel/classes/build_classes.py [9x16|1x1|16x9] [15s] [segs] [fr|en ...]
15s = 15.0 s cut-down: the 'book and pay' beat is dropped, end card at 12.0 s.
Music: KIDVY_MUSIC=happy (default) | corporate | ukulele = licensed Adobe Stock bed fitted by fit_stock.py (needs music_src/);
KIDVY_MUSIC=synth = the original generated bed. To swap music on finished files, remux the audio with -c:v copy (README).
Sources: kidvy/reel/classes/stock_src/AdobeStock_<id>.mov (licensed 4K originals, git-ignored). Each ratio is a native window of the
full-height 4K frame (1215x2160, 2160x2160 or 3840x2160), downscaled only. Every clip shows a live online lesson (Kidvy is online-only).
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
SRC = os.path.join(HERE, "stock_src")
# safe box: 9x16 = Meta Reels box; 1x1 / 16x9 = 5 % title-safe. top/bottom = super anchor lines, s = super scale
RATIOS = {"9x16": dict(W=1080, H=1920, BOX=(65, 269, 1015, 1248), top=290, bottom=1236, s=1.0),
          "1x1": dict(W=1080, H=1080, BOX=(54, 54, 1026, 1026), top=60, bottom=1020, s=0.8),
          "16x9": dict(W=1920, H=1080, BOX=(96, 54, 1824, 1026), top=60, bottom=1020, s=0.8)}
RATIO = next((a for a in sys.argv[1:] if a in RATIOS), "9x16")
LAY = RATIOS[RATIO]
W, H, BOX = LAY["W"], LAY["H"], LAY["BOX"]
CUT = "15s" if "15s" in sys.argv[1:] else ""
TAG = f"{RATIO}_{CUT}" if CUT else RATIO
FPS = v1.FPS
DUR, END_T = (15.0, 12.0) if CUT else (17.5, 14.0)

# (t0, dur, clip, in s, crop centre x at start, at end, note); centres are clamped to what each ratio's window allows
EDL = [
    (0.0, 2.0, "383472399", 1.0, 0.38, 0.50, "hook: live teacher on the laptop, boy on the carpet (back view)"),
    (2.0, 1.0, "468752482", 4.3, 0.57, 0.57, "subject: music instructor with guitar, headset + mic"),
    (3.0, 1.0, "500149513", 5.0, 0.58, 0.58, "subject: girl holds up her drawing to the class"),
    (4.0, 2.0, "341048262", 10.5, 0.70, 0.70, "one-on-one: tutor at the blackboard on the laptop, child writing"),
    (6.0, 2.0, "435269869", 0.3, 0.60, 0.60, "verified instructors: instructor teaching to his webcam"),
    (8.0, 2.0, "373720038", 2.0, 0.32, 0.32, "real time: live teacher on a tablet, over the shoulder (lift)"),
    (10.0, 2.0, "488741819", 6.0, 0.50, 0.50, "parents: girl at the kitchen counter in a live lesson"),
    (12.0, 2.0, "403164993", 6.0, 0.55, 0.66, "ages 5-17: siblings in class, pan from the screen to the boy"),
]
BEATS = ["c1", "c2", "c3", "c4", "c5", "c6", "c7"]  # super shown on each 2 s beat
if CUT:  # drop the 'book and pay' beat (488741819 / c6) and pull the later beats 2 s earlier
    EDL = [(t0 if t0 < 10 else t0 - 2.0, *rest) for t0, *rest in EDL if rest[1] != "488741819"]
    BEATS.remove("c6")
SEG = os.path.join(OUT, f"_segs_{TAG}")


def seg(i, s):
    t0, dur, clip, inpt, cx0, cx1, _ = s
    src = os.path.join(SRC, f"AdobeStock_{clip}.mov")
    p = v2.probe(src)
    iw, ih = p["width"], p["height"]
    cw, ch = int(min(iw, ih * W / H)) // 2 * 2, ih // 2 * 2  # even crops (10-bit 4:2:2 sources solarise on odd x/w)
    assert cw >= W and ch >= H, f"{clip}: crop {cw}x{ch} would upscale"
    lo, hi = cw / 2 / iw, 1 - cw / 2 / iw
    cx0, cx1 = (min(max(c, lo), hi) for c in (cx0, cx1))
    xexpr = f"'2*trunc(({cx0}+({cx1}-({cx0}))*t/{dur})*{iw}/2-{cw}/4)'"
    pre = "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709," if not p.get("color_space") else ""
    rng = "in_range=pc:" if p.get("color_range") == "pc" or p["pix_fmt"].startswith("yuvj") else ""
    vf = (f"{pre}crop={cw}:{ch}:{xexpr}:{(ih - ch) // 2 // 2 * 2},scale={W}:{H}:flags=lanczos:{rng}out_range=tv,"
          f"fps=30,{v2.GRADE},format=yuv420p")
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
    k = LAY["s"]

    def sup(im, t0, where="bottom"):  # white card, visible on the cut frame, slight rise inward
        a = v1.ease((t - t0 + 1 / FPS) / 0.3)
        h = im.height * k
        y = LAY["top"] + h / 2 if where == "top" else LAY["bottom"] - h / 2
        y += 30 * k * (1 - a) * (1 if where == "top" else -1)
        v1.place(c, im, W / 2, y, k, 0.45 + 0.55 * a, boxes)
        return y - h / 2

    beat = int(t // 2)
    key, t0 = BEATS[beat], beat * 2.0
    if key == "c2":  # subject pill: Music on the first clip, Art on the cut 1 s later
        top = sup(R["c2"], t0)
        p, tp = (R["pill_music"], t0 + 0.15) if t < t0 + 1.0 else (R["pill_art"], t0 + 1.0)
        a, sc = v1.pop(t, tp, 0.22, 1.10, cut=tp == t0 + 1.0)
        v1.place(c, p, W / 2, top - 26 * k - p.height * k / 2, sc * k, a, boxes)
    elif key == "c4":  # check rows appear one by one
        sup(R[f"c4_{min(3, 1 + int((t - t0) / 0.4))}"], t0)
    else:
        sup(R[key], t0, "top" if key == "c5" else "bottom")
    return c.convert("RGB")


def render(lang, base_path):
    keys = ["c1", "c2", "c3", "c5", "c6", "c7", "c4_1", "c4_2", "c4_3", "pill_music", "pill_art"]
    R = {k: load(lang, k) for k in keys}
    ecp = os.path.join(A, f"{lang}_endcard{'' if RATIO == '9x16' else '_' + RATIO}.png")
    R["endcard"] = Image.open(ecp).convert("RGBA")
    assert R["endcard"].size == (W, H), f"{ecp} is not {W}x{H}"
    x0, y0, x1, y1 = Image.open(ecp).convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
    cy = (BOX[1] + BOX[3]) / 2
    R["endcard_box"] = lambda s: (W / 2 + (x0 - W / 2) * s, cy + (y0 - cy) * s, W / 2 + (x1 - W / 2) * s, cy + (y1 - cy) * s)
    dec = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", base_path, "-vf", "scale=in_color_matrix=bt709:in_range=tv",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    dst = os.path.join(OUT, f"_pic_{TAG}_{lang}.mp4")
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
    seg_base = os.path.join(SEG, "base.mp4")
    base = segs() if ("segs" in sys.argv or not os.path.exists(seg_base)) else seg_base
    langs = [x for x in sys.argv[1:] if x in ("fr", "en")] or ["fr", "en"]
    MUSIC = os.environ.get("KIDVY_MUSIC", "happy")
    wav = os.path.join(OUT, f"music_classes{'_' + CUT if CUT else ''}_master.wav")
    if not os.path.exists(wav) and MUSIC != "synth":
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "fit_stock.py"), MUSIC, CUT or "full", wav], check=True)
    if not os.path.exists(wav):
        raw = v1.music(os.path.join(OUT, "_music_raw.wav"), prog=("C", "G", "Em", "D", "C", "C", "G") if CUT else ("C", "G", "Em", "D", "C", "G", "C", "G"),
                      lift_bar=4, dur=DUR)
        v1.master_audio(raw, wav)
        os.remove(raw)
    report = {}
    for lang in langs:
        pic, worst = render(lang, base)
        dst = os.path.join(OUT, f"kidvy_live_classes_reel_{TAG}_{lang}.mp4")
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", str(DUR), "-movflags", "+faststart", dst], check=True)
        os.remove(pic)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", "1.2", "-i", dst, "-frames:v", "1", "-q:v", "2",
                        os.path.join(OUT, f"kidvy_live_classes_reel_{TAG}_poster_{lang}.jpg")], check=True)
        inside = worst[0] >= BOX[0] and worst[1] >= BOX[1] and worst[2] <= BOX[2] and worst[3] <= BOX[3]
        report[lang] = {"file": os.path.relpath(dst, HERE), "export": v1.loud(dst), "graphics_bbox": [round(v) for v in worst],
                        "inside_safe_box": inside}
        print(json.dumps(report[lang]))
    json.dump(report, open(os.path.join(OUT, f"qc_build_{TAG}.json"), "w"), indent=1)
