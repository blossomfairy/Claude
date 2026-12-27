"""Mux a licensed Adobe Stock music track (free, isGenTech=false) under a silent reel.
Picks the start offset so a strong downbeat lands on the CTA cut, fades the tail, two-pass loudnorm -14 LUFS / -2.5 dBTP.
usage: mux_stock.py SILENT.mp4 track.wav CTA_seconds OUT.mp4"""
import json, subprocess, sys
import librosa, numpy as np

silent, track, cta, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent],
                           capture_output=True, text=True).stdout)
y, sr = librosa.load(track, sr=22050, mono=True)
env = librosa.onset.onset_strength(y=y, sr=sr)
_, beats = librosa.beat.beat_track(onset_envelope=env, sr=sr)
bt = librosa.frames_to_time(beats, sr=sr)
best, start = -1, 0.0
for i, t in enumerate(bt):
    s = t - cta
    if s < 0 or s + dur > len(y) / sr:
        continue
    score = env[beats[i]]
    if score > best:
        best, start = score, s
fade = 1.4
af = f"atrim=start={start:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={dur - fade:.3f}:d={fade}"
m = subprocess.run(["ffmpeg", "-v", "info", "-i", track, "-af", af + ",loudnorm=I=-14:TP=-2.5:LRA=11:print_format=json",
                    "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = (f"loudnorm=I=-14:TP=-2.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", track, "-filter_complex", f"[1:a]{af},{ln},aresample=192000,volume=-1dB,alimiter=limit=0.56:level=false:attack=2:release=60,aresample=48000[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest",
                "-movflags", "+faststart", out], check=True)
print(f"{out}: track start {start:.2f}s, downbeat on CTA {cta:.2f}s")
