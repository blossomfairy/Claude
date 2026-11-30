#!/usr/bin/env python3
"""Inventory a MOPC footage folder with ffprobe -> CSV (duration, res, fps, codec, bit depth, colour tags, log/HDR guess).

  python mopc_ingest.py --root /path/to/footage [--out inventory.csv] [--depth 3] [--since 2026-11-01]
                        [--measure] [--sheets DIR]
--measure : sample one mid-clip frame with ffmpeg signalstats (luma range, saturation) to back the log guess.
--sheets  : also write a 6-frame contact sheet per clip into DIR (ffmpeg).
Reads files in place, never copies footage. Needs ffprobe (ffmpeg for --measure/--sheets). Stdlib only.
Ported from chatters-shoot-planner/scripts/ingest.py.
"""
import argparse, csv, datetime as dt, json, re, subprocess, sys
from pathlib import Path

VIDEO = {".mov", ".mp4", ".m4v", ".mxf", ".mts", ".avi", ".mkv"}
STILL = {".jpg", ".jpeg", ".png", ".heic", ".dng"}
AUDIO = {".wav", ".mp3", ".m4a", ".aac"}
LOG_NAMES = re.compile(r"s-?log|c-?log|d-?log|v-?log|f-?log|n-?log|log-?c|logc|apple ?log|\blog\d?\b", re.I)
COLS = ["file", "kind", "duration_s", "width", "height", "orientation", "fps", "codec", "profile", "pix_fmt", "bit_depth",
        "color_transfer", "color_primaries", "color_space", "audio_streams", "created", "luma_min", "luma_max", "sat_avg",
        "log_gamma_guess", "sheet"]


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
                       capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout else {}


def measure(p, t):
    """Luma range (0-255 scale) and mean saturation of one frame at t seconds."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{t:.2f}", "-i", str(p), "-frames:v", "1",
                        "-vf", "scale=640:-2,format=yuv420p,signalstats,metadata=print", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=120)
    g = lambda k: (m := re.search(rf"lavfi\.signalstats\.{k}=([\d.]+)", r.stderr)) and float(m.group(1))
    return g("YLOW"), g("YHIGH"), g("SATAVG")


def guess(v, tags_blob, name, ylo, yhi, sat):
    trc = (v.get("color_transfer") or "").lower()
    if trc == "arib-std-b67":
        return "HLG (HDR)"
    if trc == "smpte2084":
        return "PQ/HDR10"
    if LOG_NAMES.search(tags_blob) or LOG_NAMES.search(name):
        return "log (named in metadata/filename)"
    depth = int(v.get("bits_per_raw_sample") or 0) or (10 if "10" in (v.get("pix_fmt") or "") else 8)
    measured = ylo is not None and yhi is not None
    flat = measured and ylo >= 40 and yhi <= 200 and (sat or 0) < 10
    if depth >= 10:
        if flat:
            return "likely log (flat 10-bit frame)"
        return "10-bit, not flat (Rec.709/HLG untagged?)" if measured else "10-bit untagged: possible log, rerun with --measure"
    base = "SDR Rec.709" if trc in ("bt709", "smpte170m", "bt470bg", "iec61966-2-1") else "SDR 8-bit (untagged)"
    return base + ("; flat frame, check grade" if flat else "")


def sheet(p, dur, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    tiles = []
    for i in range(6):
        f = out.parent / f".{out.stem}_{i}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * (i + 0.5) / 6:.2f}", "-i", str(p), "-frames:v", "1",
                        "-vf", "scale=-2:240", str(f)], capture_output=True, timeout=120)
        if f.exists():
            tiles.append(f)
    if tiles:
        ins = sum((["-i", str(t)] for t in tiles), [])
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
                        "".join(f"[{i}:v]" for i in range(len(tiles))) + f"hstack=inputs={len(tiles)}", str(out)],
                       capture_output=True, timeout=120)
        for t in tiles:
            t.unlink(missing_ok=True)
    return str(out) if out.exists() else "failed"


def row(p, root, a):
    rel, ext = str(p.relative_to(root)), p.suffix.lower()
    r = dict.fromkeys(COLS, "")
    r["file"] = rel
    j = probe(p)
    streams = j.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")), {})
    fmt = j.get("format", {})
    r["kind"] = "still" if ext in STILL else ("audio" if ext in AUDIO or not v else "video")
    r["audio_streams"] = sum(1 for s in streams if s.get("codec_type") == "audio")
    r["created"] = (fmt.get("tags", {}).get("creation_time") or dt.date.fromtimestamp(p.stat().st_mtime).isoformat())[:10]
    if not j:
        r["log_gamma_guess"] = "probe failed"
        return r
    dur = float(fmt.get("duration") or 0)
    r["duration_s"] = round(dur, 2)
    if not v:
        return r
    rot = 0
    for sd in v.get("side_data_list", []):
        rot = int(sd.get("rotation", rot) or rot)
    rot = int(v.get("tags", {}).get("rotate", rot) or rot)
    w, h = v.get("width", 0), v.get("height", 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    num, _, den = (v.get("avg_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0
    if r["kind"] == "still":
        fps = 0
    r.update(width=w, height=h, orientation="9:16" if h > w else ("1:1" if h == w else "16:9"), fps=round(fps, 3),
             codec=v.get("codec_name", ""), profile=v.get("profile", ""), pix_fmt=v.get("pix_fmt", ""),
             bit_depth=v.get("bits_per_raw_sample") or ("10" if "10" in (v.get("pix_fmt") or "") else "8"),
             color_transfer=v.get("color_transfer", ""), color_primaries=v.get("color_primaries", ""),
             color_space=v.get("color_space", ""))
    ylo = yhi = sat = None
    if a.measure and r["kind"] == "video" and dur > 0:
        ylo, yhi, sat = measure(p, dur / 2)
        r.update(luma_min=ylo, luma_max=yhi, sat_avg=sat)
    blob = json.dumps(fmt.get("tags", {})) + json.dumps(v.get("tags", {}))
    r["log_gamma_guess"] = guess(v, blob, p.name, ylo, yhi, sat) if r["kind"] == "video" else ""
    if a.sheets and r["kind"] == "video" and dur > 0:
        r["sheet"] = sheet(p, dur, Path(a.sheets) / f"{p.stem}.jpg")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", default="-")
    ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--since")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--sheets")
    a = ap.parse_args()
    root = Path(a.root)
    since = dt.datetime.fromisoformat(a.since).timestamp() if a.since else 0
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO | STILL | AUDIO
                   and len(p.relative_to(root).parts) <= a.depth and p.stat().st_mtime >= since)
    fh = sys.stdout if a.out == "-" else open(a.out, "w", newline="", encoding="utf-8")
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    for p in files:
        w.writerow(row(p, root, a))
    if fh is not sys.stdout:
        fh.close()
        print(f"{len(files)} files -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
