"""Kidvy Pickup reel, 9:16 1080x1920 30 fps, 17.5 s, FR + EN: motion graphics on the live app labels + original music.

Run: node kidvy/reel/assets.js && python3 -I kidvy/reel/build.py [fr|en ...]
Grid: 120 BPM, 1 bar = 2.0 s; every cut on a bar line; lift on the hand-off (10.0 s); final chord on the end card (14.0 s).
Text/app info stays inside the Meta Reels box x 65-1015, y 269-1248. Audio -14 LUFS, oversampled limiter at -2.0 dBFS.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "out", "assets")
OUT = os.path.join(HERE, "out")
W, H, FPS, DUR = 1080, 1920, 30, 17.5
BOX = (65, 269, 1015, 1248)
SR = 48000


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


# ---------- picture ----------
def load(lang, key):
    im = Image.open(os.path.join(A, f"{lang}_{key}.png")).convert("RGBA")
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def place(canvas, im, cx, cy, s=1.0, alpha=1.0, boxes=None):
    """Composite im centred at float (cx, cy), float scale s, opacity alpha (sub-pixel via affine)."""
    if alpha <= 0.001:
        return
    w, h = im.size
    ow, oh = w * s, h * s
    x0, y0 = cx - ow / 2, cy - oh / 2
    ix, iy = math.floor(x0), math.floor(y0)
    fx, fy = x0 - ix, y0 - iy
    tw, th = int(math.ceil(ow + fx)) + 1, int(math.ceil(oh + fy)) + 1
    t = im.transform((tw, th), Image.AFFINE, (1 / s, 0, -fx / s, 0, 1 / s, -fy / s), Image.BICUBIC)
    if alpha < 0.999:
        a = np.asarray(t.getchannel("A"), dtype=np.float32) * alpha
        t.putalpha(Image.fromarray(a.astype(np.uint8)))
    canvas.alpha_composite(t, (ix, iy))
    if boxes is not None and alpha > 0.05:
        boxes.append((x0, y0, x0 + ow, y0 + oh))


def pop(t, t0, d=0.22, s0=1.12, cut=False):
    k = ease((t - t0 + 1 / FPS) / d)
    if t < t0:
        return 0.0, s0
    a = 0.45 + 0.55 * k if cut else k  # on a cut, the first element is already visible on the cut frame
    return a, s0 + (1 - s0) * k  # alpha, scale


def frame(lang, n, R, boxes):
    t = n / FPS
    c = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    if t < 2.0:  # hook: two lines pop on beats
        for i, t0 in enumerate((0.0, 0.5)):
            a, s = pop(t, t0, cut=(i == 0))
            place(c, R["c1"][i], W / 2, 700 + i * 150, s * (1 + 0.01 * t), a, boxes)
        k = ease((t - 1.0) / 0.4)  # red accent bar grows under the hook
        if k > 0:
            bw = 360 * k
            bar = Image.new("RGBA", (max(1, int(bw)), 14), (249, 65, 59, 255))
            place(c, bar, W / 2, 700 + 150 + R["c1"][1].height / 2 + 36, 1.0, 1.0)
    elif t < 4.0:  # problem: three words on beats
        for i, t0 in enumerate((2.0, 2.5, 3.0)):
            a, s = pop(t, t0, cut=(i == 0))
            place(c, R["c2"][i], W / 2, 620 + i * 170, s * (1 + 0.01 * (t - 2)), a, boxes)
    elif t < 12.0:  # app beats: super + panel, state swap on the downbeat
        beats = [(4.0, 8.0, "c3", ["p_here", "p_notified"], 6.0), (8.0, 10.0, "c4", ["p_waiting", "p_onway"], 9.0),
                 (10.0, 12.0, "c5", ["p_handed"], None)]
        for b0, b1, sk, pk, sw in beats:
            if not (b0 <= t < b1):
                continue
            sup = R[sk]
            pan = R[pk[1]] if (sw is not None and t >= sw) else R[pk[0]]
            smax = 0.97 * (1 + 0.006 * (b1 - b0))
            ph = max(R[k].height for k in pk) * smax
            gap = 32
            top = BOX[1] + ((BOX[3] - BOX[1]) - (sup.height + gap + ph)) / 2
            a = ease((t - b0 + 1 / FPS) / 0.3)
            place(c, sup, W / 2, top + sup.height / 2 + 40 * (1 - a), 1.0, 0.45 + 0.55 * a, boxes)
            k = ease((t - b0 - 0.08) / 0.35)
            drift = 1 + 0.006 * (t - b0)  # continuous slow push: no frozen frames
            press = 1.0
            if sw is not None and sw - 0.12 <= t < sw:
                press = 0.985
            elif sw is not None and sw <= t < sw + 0.15:
                press = 0.985 + 0.015 * ease((t - sw) / 0.15)
            s = 0.97 * (0.92 + 0.08 * k) * drift * press
            pt = top + sup.height + gap
            place(c, pan, W / 2, pt + ph / 2, s, k, boxes)
    elif t < 14.0:  # peace of mind
        a, s = pop(t, 12.0, 0.25, 1.1, cut=True)
        place(c, R["c6"], W / 2, 690, s * (1 + 0.01 * (t - 12)), a, boxes)
        a2 = ease((t - 12.5) / 0.3)
        place(c, R["c6b"], W / 2, 690 + R["c6"].height / 2 + 90 + 30 * (1 - a2), 1.0, a2, boxes)
    else:  # end card: 0.3 s dissolve, continuous push 1.00 -> 1.04 about the safe-box centre
        k = 0.45 + 0.55 * ease((t - 14.0 + 1 / FPS) / 0.3)
        s = 1 + 0.04 * (t - 14.0) / (DUR - 14.0)
        cy = (BOX[1] + BOX[3]) / 2
        ec = R["endcard"]
        t2 = ec.transform((W, H), Image.AFFINE, (1 / s, 0, W / 2 - W / 2 / s, 0, 1 / s, cy - cy / s), Image.BICUBIC)
        if k < 0.999:
            t2.putalpha(Image.fromarray((np.asarray(t2.getchannel("A"), np.float32) * k).astype(np.uint8)))
        c.alpha_composite(t2)
        if k > 0.5:
            bb = Image.open(os.path.join(A, f"{lang}_endcard.png")).convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
            x0, y0, x1, y1 = bb
            boxes.append((W / 2 + (x0 - W / 2) * s, cy + (y0 - cy) * s, W / 2 + (x1 - W / 2) * s, cy + (y1 - cy) * s))
    return c.convert("RGB")


def render_picture(lang):
    R = {k: load(lang, k) for k in ["c3", "c4", "c5", "c6", "c6b", "p_here", "p_notified", "p_waiting", "p_onway", "p_handed"]}
    R["c1"] = [load(lang, f"c1_{i}") for i in range(2)]
    R["c2"] = [load(lang, f"c2_{i}") for i in range(3)]
    R["endcard"] = Image.open(os.path.join(A, f"{lang}_endcard.png")).convert("RGBA")
    dst = os.path.join(OUT, f"_pic_{lang}.mp4")
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-g", "30",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", dst], stdin=subprocess.PIPE)
    worst = [W, H, 0, 0]
    for n in range(int(DUR * FPS)):
        boxes = []
        p.stdin.write(frame(lang, n, R, boxes).tobytes())
        for x0, y0, x1, y1 in boxes:
            worst = [min(worst[0], x0), min(worst[1], y0), max(worst[2], x1), max(worst[3], y1)]
    p.stdin.close()
    if p.wait():
        sys.exit("picture encode failed")
    return dst, worst


# ---------- music (original, synthesized here) ----------
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


CHORDS = {"G": ["G", "B", "D"], "D": ["D", "F#", "A"], "Em": ["E", "G", "B"], "C": ["C", "E", "G"]}


def f_of(n, octv):
    if n.endswith("#"):
        return hz(n[0], octv) * 2 ** (1 / 12)
    return hz(n, octv)


def pluck(f, dur=0.7, bright=1.0):
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros_like(t)
    for k in range(1, 10):
        if f * k > 12000:
            break
        y += (1 / k ** 1.3) * np.exp(-t * (4 + k * 2.2 / bright)) * np.sin(2 * np.pi * f * k * t + k)
    y *= np.minimum(1, t / 0.003)
    return y


def add(buf, sig, t0, gain, pan=0.0):
    i = int(round(t0 * SR))
    if i >= buf.shape[0]:
        return
    sig = sig[: buf.shape[0] - i]
    buf[i:i + len(sig), 0] += sig * gain * math.cos((pan + 1) * math.pi / 4)
    buf[i:i + len(sig), 1] += sig * gain * math.sin((pan + 1) * math.pi / 4)


def music(dst, prog=("G", "D", "Em", "C", "D", "G", "C", "G"), lift_bar=5, dur=None):
    """bars of 2.0 s; a "C" bar right before the final bar plays C|D half bars; last bar = final strum."""
    dur = dur or DUR
    rng = np.random.default_rng(7)
    buf = np.zeros((int(dur * SR), 2))
    t = np.arange(int(0.3 * SR)) / SR
    kick = np.sin(2 * np.pi * (50 * t + 70 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 14)
    nz = rng.standard_normal(int(0.25 * SR))
    clap_n = np.diff(np.concatenate([[0], nz])) * np.exp(-np.arange(len(nz)) / SR * 22)
    clap = clap_n.copy()
    for d in (0.011, 0.022):
        clap[int(d * SR):] += clap_n[: len(clap_n) - int(d * SR)] * 0.8
    shk_n = np.diff(np.concatenate([[0], rng.standard_normal(int(0.06 * SR))]))
    shaker = shk_n * np.exp(-np.arange(len(shk_n)) / SR * 70)
    hat_n = np.diff(np.diff(np.concatenate([[0, 0], rng.standard_normal(int(0.35 * SR))])))
    hat = hat_n * np.exp(-np.arange(len(hat_n)) / SR * 9)
    for bar, ch in enumerate(prog):
        b0 = bar * 2.0
        if bar == len(prog) - 1:  # final strum + kick, rings over the end card
            for j, (n, o) in enumerate([("G", 3), ("D", 4), ("G", 4), ("B", 4), ("D", 5), ("G", 5)]):
                add(buf, pluck(f_of(n, o), 3.4, 1.6), b0 + j * 0.018, 0.34, -0.4 + j * 0.16)
            add(buf, kick, b0, 0.9)
            add(buf, pluck(f_of("G", 2), 3.0, 0.6), b0, 0.5)
            add(buf, hat * 1.5, b0, 0.10, 0.3)
            break
        lift = bar >= lift_bar
        halves = [("C", 0.0), ("D", 1.0)] if (bar == len(prog) - 2 and ch == "C") else [(ch, 0.0)]
        for chn, h0 in halves:
            notes = CHORDS[chn]
            arp = [(notes[0], 4), (notes[1], 4), (notes[2], 4), (notes[0], 5), (notes[2], 4), (notes[1], 4), (notes[0], 5), (notes[2], 4)]
            span = 8 if len(halves) == 1 else 4
            for i in range(span):
                n, o = arp[i % 8]
                tt = b0 + h0 + i * 0.25
                add(buf, pluck(f_of(n, o), 0.6, 1.0), tt, 0.30 if i % 2 == 0 else 0.22, -0.35)
                if lift:
                    add(buf, pluck(f_of(n, o + 1), 0.4, 1.3), tt + 0.125, 0.12, 0.45)
            for q in range(4 if len(halves) == 1 else 2):  # bass on quarters
                tt = b0 + h0 + q * 0.5
                add(buf, pluck(f_of(notes[0], 2), 0.45, 0.5), tt, 0.42)
            if lift:  # pad: detuned saws, smoothed
                pd = int(span * 0.25 * SR)
                tp = np.arange(pd) / SR
                pad = np.zeros(pd)
                for n in notes:
                    for det in (-0.004, 0.004):
                        ph = (f_of(n, 3) * (1 + det) * tp) % 1.0
                        pad += 2 * ph - 1
                pad = np.convolve(pad, np.ones(24) / 24, mode="same") * np.minimum(1, tp / 0.08) * np.minimum(1, (tp[-1] - tp) / 0.05)
                add(buf, pad, b0 + h0, 0.035, 0.0)
        for q in range(4):
            tt = b0 + q * 0.5
            add(buf, kick, tt, 0.5)
            if q in (1, 3):
                add(buf, clap, tt, 0.30, 0.1)
            if lift:
                add(buf, hat, tt + 0.25, 0.07, 0.35)
        for s16 in range(16):
            add(buf, shaker, b0 + s16 * 0.125, 0.10 if s16 % 2 else 0.05, 0.5)
    rise = rng.standard_normal(SR)  # noise swell into the lift (9.0-10.0)
    rise = np.diff(np.concatenate([[0], rise])) * np.linspace(0, 1, SR) ** 2
    add(buf, rise, lift_bar * 2.0 - 1.0, 0.12, 0.0)
    tail = int(1.0 * SR)  # fade the last second of the end card
    buf[-tail:] *= np.linspace(1, 0, tail)[:, None] ** 2
    buf /= np.abs(buf).max() * 1.12
    pcm = (buf * 32767).astype("<i2")
    import wave
    with wave.open(dst, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return dst


def loud(path, extra=()):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", path, *extra, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    get = lambda key: float(tail.split(key)[1].split()[0])
    return {"I": get("I:"), "LRA": get("LRA:"), "TP": get("Peak:")}


def master_audio(raw, dst):
    """Glue compressor -> gain -> 4x-oversampled limiter at -3.0 dBFS; gain re-trimmed until -14.0 +-0.2 LUFS."""
    g = -14.0 - loud(raw)["I"]
    for _ in range(5):
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw, "-af",
                        "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=1,"
                        f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.708:level=false:attack=1:release=60,aresample=48000",
                        "-c:a", "pcm_s16le", dst], check=True)
        d = -14.0 - loud(dst)["I"]
        if abs(d) <= 0.2:
            break
        g += d * 1.3
    return dst


def build(lang, wav):
    pic, worst = render_picture(lang)
    dst = os.path.join(OUT, f"kidvy_pickup_reel_9x16_{lang}_v1.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", str(DUR), "-movflags", "+faststart", dst], check=True)
    os.remove(pic)
    return dst, worst


if __name__ == "__main__":
    langs = [x for x in sys.argv[1:] if x in ("fr", "en")] or ["fr", "en"]
    raw = music(os.path.join(OUT, "_music_raw.wav"))
    wav = master_audio(raw, os.path.join(OUT, "music_reel_master.wav"))
    os.remove(raw)
    report = {}
    for lang in langs:
        dst, worst = build(lang, wav)
        exp = loud(dst)
        aac128 = os.path.join(OUT, f"_128_{lang}.m4a")
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", dst, "-vn", "-c:a", "aac", "-b:a", "128k", aac128], check=True)
        p128 = loud(aac128)
        os.remove(aac128)
        inside = worst[0] >= BOX[0] and worst[1] >= BOX[1] and worst[2] <= BOX[2] and worst[3] <= BOX[3]
        report[lang] = {"file": os.path.relpath(dst, HERE), "export": exp, "tp_128k_reencode": p128["TP"],
                        "graphics_bbox": [round(v) for v in worst], "inside_meta_box": inside}
        print(json.dumps(report[lang]))
    json.dump(report, open(os.path.join(OUT, "qc_build.json"), "w"), indent=1)
