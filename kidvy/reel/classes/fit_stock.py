"""Fit a licensed Adobe Stock track to the live-classes reel (17.5 s or 15 s cut) and master it to -14 LUFS.

python3 -I kidvy/reel/classes/fit_stock.py <happy|corporate|ukulele> <full|15s> OUT.wav

Times in SPECS are in the original file (measured with librosa beat regression, 2026-12-08). The track
is time-stretched (rubberband) to a tempo where every reel cut (2 s grid) lands on a beat. Reel 0 = a
downbeat at `start`; the section change at `start` + 8 s lands on the reel's 8 s lift. With `hit` (the
track's own final chord) the bed jumps into the ending so that chord lands on a bar at ~DUR - 1.5 s;
without it the last bar fades. Originals live in music_src/ (git-ignored; Adobe Stock licence).
"""
import os, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build as v1  # noqa: E402

SRC = os.path.join(HERE, "music_src")
SR = 48000
XF = 0.2  # equal-power crossfade at the jump, ending on the downbeat
SPECS = {
    "happy": dict(file="1124610755_inspiring_happy.wav", id="1124610755", title="Inspiring Happy Background Music",
                  bpm=120.0, target=120.0, start=80.99, hit=None),
    "corporate": dict(file="413928220_inspiring_corporate.wav", id="413928220",
                      title="Inspiring Motivational Optimistic Upbeat Corporate", bpm=150.01, target=150.0, start=22.43, hit=123.22),
    "ukulele": dict(file="481021357_upbeat_fun_ukulele.wav", id="481021357", title="Upbeat Fun Ukulele Kids",
                    bpm=175.0, target=180.0, start=78.19, hit=134.42),
}


def load(spec):
    k = spec["target"] / spec["bpm"]
    af = (f"rubberband=tempo={k:.6f}:pitchq=quality," if abs(k - 1) > 0.002 else "") + f"aresample={SR}:resampler=soxr"
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.wav")
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", os.path.join(SRC, spec["file"]), "-af", af,
                        "-c:a", "pcm_f32le", p], check=True)
        y, _ = sf.read(p, dtype="float32")
    return y, k


def chroma(y, t, dur):
    import librosa
    s = y[int(t * SR):int((t + dur) * SR)].mean(1)
    c = librosa.feature.chroma_cqt(y=s, sr=SR).mean(1)
    return c / (np.linalg.norm(c) + 1e-9)


def fit(name, dur):
    spec = SPECS[name]
    y, k = load(spec)
    bar = 240 / spec["target"]
    s0 = int(round(spec["start"] / k * SR))
    n = int(round(dur * SR))
    out = y[s0:s0 + n].copy()
    info = {"id": spec["id"], "title": spec["title"], "stretch": round(k, 4), "start": spec["start"]}
    if spec["hit"]:
        t_hit = np.floor((dur - 1.4) / bar + 1e-6) * bar           # last bar line leaving >= 1.4 s ring-out
        hit = spec["hit"] / k
        best = max(((float(chroma(y, spec["start"] / k + t_hit - j * bar, bar) @ chroma(y, hit - j * bar, bar)), j)
                    for j in (1, 2, 3, 4) if t_hit - j * bar > 8.5), key=lambda v: v[0])
        sim, j = best
        jt = t_hit - j * bar                                        # reel time of the jump (a downbeat)
        e0 = int(round((hit - j * bar - XF) * SR))
        a = int(round((jt - XF) * SR))
        tail = y[e0:e0 + (n - a)]
        w = np.linspace(0, np.pi / 2, int(XF * SR))[:, None]
        m = len(w)
        out[a:a + m] = out[a:a + m] * np.cos(w) + tail[:m] * np.sin(w)
        out[a + m:] = tail[m:n - a]
        info.update(jump_reel=round(jt, 3), jump_bars=j, similarity=round(sim, 3), hit_reel=round(t_hit, 3))
        fo = 0.3
    else:
        fo = bar                                                     # fade the last bar
    g = np.ones(n)
    g[:int(0.005 * SR)] = np.linspace(0, 1, int(0.005 * SR))
    f = int(fo * SR)
    g[-f:] = np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    return out * g[:, None], info


if __name__ == "__main__":
    name, cut, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    y, info = fit(name, 15.0 if cut == "15s" else 17.5)
    raw = dst + ".raw.wav"
    sf.write(raw, y, SR, subtype="FLOAT")
    v1.master_audio(raw, dst)
    os.remove(raw)
    info.update(v1.loud(dst))
    print(info)
