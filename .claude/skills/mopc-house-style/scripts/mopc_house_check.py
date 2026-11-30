"""MOPC house-style gate (see ../SKILL.md). PASS/FAIL table, exit 1 on any FAIL.

  python3 mopc_house_check.py OUT.mp4 --format testimonial|cutplan|motion|bumper [--no-qc] [--thr 12]

Own checks: resolution, fps, pix_fmt, duration per format, audio present, loudness + true peak
(ffmpeg ebur128), end card (heuristic: green #99C15C CTA pill in the last 1.5 s), cut rate (INFO).
Picture checks (grade, natural, bars, freeze) are NOT duplicated: mopc_qc.py from mopc-video-editor
is run when found ($MOPC_QC or ~/.claude/skills/**/mopc_qc.py) and its rows are merged in.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

import numpy as np

V916, V169, V11 = (1080, 1920), (1920, 1080), (1080, 1080)
FPS_OK = (23.976, 25.0, 29.97, 30.0)
# duration (lo, hi) s; sources in SKILL.md. motion: no MOPC benchmark exists (unverified bound).
FORMATS = {
    "testimonial": dict(dur=(45, 65), res=[V916], endcard=True),   # target 45-60, Jeff v22 shipped 62.5
    "cutplan": dict(dur=(14, 30.0), res=[V916], endcard=True),     # 15/30 s, never over 30 s
    "motion": dict(dur=(6, 60), res=[V916, V169, V11], endcard=True),
    "bumper": dict(dur=(1, 6.0), res=[V916, V169, V11], endcard=False),  # YouTube bumper <= 6 s
}
LUFS, LUFS_TOL, TP_MAX, TP_LOW = -15.0, 1.0, -1.0, -3.0
GREEN = np.array([0x99, 0xC1, 0x5C])
CUT_REF = (0.23, 0.46)  # shipped cuts/s, Sep28 .. Brad v1


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(p):
    j = json.loads(sh(["ffprobe", "-v", "error", "-show_entries",
                       "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt:format=duration",
                       "-of", "json", p]).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    n, d = map(float, v["r_frame_rate"].split("/"))
    return v, a, n / d, float(j["format"]["duration"])


def loudness(p):
    e = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    i, tp = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", e), re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", e)
    f = lambda x: float(x[-1]) if x and x[-1] != "-inf" else None  # noqa: E731
    return f(i), f(tp)


def frame(p, t, w=270):
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", p, "-frames:v", "1",
                          "-vf", f"scale={w}:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    h = len(out) // (w * 3)
    return np.frombuffer(out, np.uint8)[: h * w * 3].reshape(h, w, 3).astype(int) if h else None


def endcard(p, dur):
    """Light card + green pill in any of 3 frames in the last 1.5 s -> (green share, light share).
    Light = near-neutral >= 225 (MOPC_Videos end cards measure #F0F1F4); green = RGB dist < 45 of #99C15C.
    Both are needed: outdoor foliage alone scores ~9 % green."""
    best = (0.0, 0.0)
    for dt in (0.2, 0.8, 1.5):
        f = frame(p, dur - dt)
        if f is None:
            continue
        g = float((np.linalg.norm(f - GREEN, axis=2) < 45).mean())
        lt = float(((f.min(2) >= 225) & (f.max(2) - f.min(2) < 20)).mean())
        if lt >= 0.5 and g >= 0.002:
            return g, lt
        best = max(best, (g, lt), key=lambda x: x[1])
    return best


def cut_rate(p, dur, thr):
    e = sh(["ffmpeg", "-hide_banner", "-i", p, "-vf", f"scale=270:-2,scdet=threshold={thr}", "-an", "-f", "null", "-"]).stderr
    n = len(re.findall(r"lavfi.scd.time:\s*([\d.]+)", e))
    return n, n / dur


def find_qc():
    env = os.environ.get("MOPC_QC")
    if env and os.path.isfile(env):
        return env
    for pat in ("~/.claude/skills/mopc-video-editor/scripts/mopc_qc.py",
                "~/.claude/skills/**/mopc-video-editor/scripts/mopc_qc.py"):
        hits = glob.glob(os.path.expanduser(pat), recursive=True)
        if hits:
            return hits[0]
    return None


def run_qc(qc, path, graphic):
    cmd = [sys.executable, qc, path, "--lufs", str(LUFS), "--tol", str(LUFS_TOL), "--tp", str(TP_MAX)]
    r = sh(cmd + (["--graphic"] if graphic else []))
    rows = []
    for ln in r.stdout.splitlines():
        m = re.match(r"\s+(PASS|FAIL|INFO)\s+(\w+)\s+(.*)", ln)
        if m and m.group(2) != "loud":  # loudness is checked here against the house band
            rows.append((f"qc:{m.group(2)}", m.group(3)[:40], "mopc_qc.py", m.group(1)))
    if not rows:
        rows.append(("qc", (r.stderr or r.stdout).strip()[-60:], "mopc_qc.py", "FAIL (did not run)"))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--format", choices=FORMATS, required=True)
    ap.add_argument("--no-qc", action="store_true", help="skip mopc_qc.py picture checks")
    ap.add_argument("--thr", type=float, default=12, help="scdet threshold for the INFO cut rate")
    a = ap.parse_args()
    F = FORMATS[a.format]
    v, aud, fps, dur = probe(a.video)
    rows = []

    def add(k, val, rng, ok, warn=False):
        rows.append((k, val, rng, "PASS" if ok else ("WARN" if warn else "FAIL")))

    res = (v["width"], v["height"])
    add("resolution", f"{res[0]}x{res[1]}", "/".join(f"{w}x{h}" for w, h in F["res"]), res in F["res"])
    add("fps", round(fps, 3), "23.976/25/29.97/30", any(abs(fps - f) < 0.01 for f in FPS_OK))
    add("pix_fmt", v.get("pix_fmt"), "yuv420p", v.get("pix_fmt") == "yuv420p")
    add("duration s", round(dur, 2), f"{F['dur'][0]}..{F['dur'][1]}", F["dur"][0] <= dur <= F["dur"][1] + 0.05)  # 0.05 s = container rounding
    add("audio stream", len(aud), ">= 1", len(aud) >= 1)
    if aud:
        i, tp = loudness(a.video)
        silent = i is None or i < -40
        add("I LUFS", i, f"{LUFS}+/-{LUFS_TOL}", not silent and abs(i - LUFS) <= LUFS_TOL)
        if not silent:
            ok = tp is not None and tp <= TP_MAX
            add("TP dBTP", tp, f"{TP_LOW}..{TP_MAX}", ok and tp >= TP_LOW, warn=ok)  # quieter than -3 = WARN
    if F["endcard"]:
        g, lt = endcard(a.video, dur)
        add("end card (heuristic)", f"pill {g:.1%} light {lt:.0%}", "pill>=0.2% light>=50%", g >= 0.002 and lt >= 0.5)
    n, cps = cut_rate(a.video, dur, a.thr)
    rows.append(("cuts/s (info)", f"{n} / {cps:.2f}", f"shipped {CUT_REF[0]}-{CUT_REF[1]}", "INFO"))
    qc = None if a.no_qc else find_qc()
    if qc:
        rows += run_qc(qc, a.video, a.format == "motion")
    elif not a.no_qc:
        rows.append(("qc", "mopc_qc.py not found", "set $MOPC_QC", "WARN"))

    print(f"{a.video}  format={a.format}")
    print(f"{'check':22}{'value':>40}  {'house':30}result")
    for k, val, r, res_ in rows:
        print(f"{k:22}{str(val):>40}  {r:30}{res_}")
    print("Eyeball (not machine-checked): Onest Bold purple pills bottom y=1499, no text in top 250 / bottom 400,"
          " no hook/logo bug on testimonials, install-arc 4 tracks, cuts on pauses, no competitor names or"
          " third-party logos, 'subscribers' not 'customers'.")
    sys.exit(1 if any(r[3].startswith("FAIL") for r in rows) else 0)


if __name__ == "__main__":
    main()
