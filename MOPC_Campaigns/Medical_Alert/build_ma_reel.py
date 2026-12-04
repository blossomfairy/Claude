#!/usr/bin/env python3
"""TELUS Medical Alert Reels (9:16) for MOPC's January 2027 relaunch. DRAFTS pending client sign-off.

Usage: python3 build_ma_reel.py STOCK_DIR OUT_DIR --font Onest.ttf --logo mopc_logo.png [--set family|independence|local|all]
STOCK_DIR holds <adobe_id>.mov and the music files. Copy uses only wording from mopcnetwork.ca/telus-medical-alert/
and /svs/ (seen 2026-12-04): no prices, no deadline, no fall-detection, battery or coverage claims, no TELUS logo.
"""
import argparse, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "StreamMSC_TV"))
from build_tv_reel import font, pill, W, H, NAVY, GREEN, WHITE, BG  # noqa: E402

# <id>_p<t> = that Adobe Stock clip from <t> s with the TELUS pendant composited on the neck (add_pendant.py).
# <id>_ai = that clip with the pendant added by an AI video edit (Higgsfield Seedance 2.5 video_edit).
# shot: (adobe_id, in_s, dur_s, caption, caption_y_centre[, caption_x_centre[, size]])
SETS = {
    "family": ("m_thinking.wav", 2.0, [
        ("512562586", 0.5, 3.6, "Mom lives on her own?\nYou still worry.", 1250, 720),
        ("1938553758_p2", 0, 3.6, "More independence,\nless worry.", 260),
        ("1938553758_p14", 0, 4.2, "24/7 access to help\nfrom a trained TELUS operator.", 260),
    ]),
    "independence": ("m_promise.wav", 0.0, [
        ("931681599", 1.0, 3.8, "New year. Same home.\nStill your way.", 250),
        ("1757441847", 3.0, 4.2, "The caregiver app is included,\nso family stays in the loop.", 250),
        ("507539668_p5", 0, 3.6, "24/7 access to help,\none press away.", 250),
    ]),
    "local": ("m_rio.wav", 0.0, [
        ("2060569823", 1.0, 3.8, "Who helps you set it up?\nOur local team.", 980, 400, 46),
        ("1801852596", 2.0, 4.0, "Senior Valet:\nin-home setup help, step by step.", 250),
        ("770771672_ai", 0, 3.7, "Wear it around your neck.", 330),
    ]),
}
END_SEC = 3.6
XF = 0.3  # alpha dissolve into the end card (house style: no white flash, hard cuts between shots)


def end_card(fpath, logo, out):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    lg = Image.open(logo).convert("RGBA")
    lw = 620
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    img.paste(lg, ((W - lw) // 2, 520), lg)
    y = 520 + lg.height + 90
    for t, s in (("TELUS Medical Alert", 64), ("For eligible MOPC subscribers.", 46)):
        f = font(fpath, s)
        d.text((W / 2 - f.getlength(t) / 2, y), t, font=f, fill=NAVY)
        y += int(s * 1.6)
    y += 60
    f2 = font(fpath, 62)
    t = "Ask our local team"
    pw, ph = int(f2.getlength(t) + 110), 128
    d.rounded_rectangle([(W - pw) / 2, y, (W + pw) / 2, y + ph], radius=64, fill=GREEN)
    d.text((W / 2 - f2.getlength(t) / 2, y + 30), t, font=f2, fill=WHITE)
    y += ph + 70
    f3 = font(fpath, 56)
    t = "1-833-727-2256"
    d.text((W / 2 - f3.getlength(t) / 2, y), t, font=f3, fill=NAVY)
    img.save(out)


def disclose(png, fpath, text="Models shown. Dramatization."):
    im = Image.open(png).convert("RGBA")
    x0, y0, x1, y1 = im.getchannel("A").getbbox()
    f = font(fpath, 30)
    tw = f.getlength(text)
    d = ImageDraw.Draw(im)
    cx, y = (x0 + x1) / 2, y1 + 18
    d.rounded_rectangle([cx - tw / 2 - 16, y, cx + tw / 2 + 16, y + 46], radius=23, fill=(0, 0, 0, 120))
    d.text((cx - tw / 2, y + 7), text, font=f, fill=WHITE)
    im.save(png)


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def build(name, stock, out_dir, fpath, logo, tmp):
    music, mstart, shots = SETS[name]
    parts = []
    for i, (aid, t0, dur, cap, yc, *opt) in enumerate(shots):
        png = os.path.join(tmp, f"{name}_cap{i}.png")
        pill(cap, fpath, opt[1] if len(opt) > 1 else 54, yc, png, xc=opt[0] if opt else W / 2)
        if "_p" in aid:  # composited pendant: on-screen disclosure (legal red-team 2026-12-04)
            disclose(png, fpath)
        elif "_ai" in aid:  # pendant added by AI video edit (Seedance): label as AI
            disclose(png, fpath, "Models shown. Made with AI.")
        out = os.path.join(tmp, f"{name}_s{i}.mp4")
        fc = (f"[0:v]trim=start={t0}:duration={dur},setpts=PTS-STARTPTS,fps=30,"
              f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"zoompan=z='1+0.03*on/({dur}*30)':d=1:s={W}x{H}:fps=30,"
              f"null[v0];[1:v]format=rgba,fade=t=in:st=0.2:d=0.3:alpha=1[c];"
              f"[v0][c]overlay=0:0,format=yuv420p[v]")
        vin = ["-i", os.path.join(stock, aid + ".mov")]
        run(["ffmpeg", "-y", *vin, "-loop", "1", "-t", str(dur), "-i", png,
             "-filter_complex", fc, "-map", "[v]", "-an", "-t", str(dur), "-c:v", "libx264", "-crf", "18", out])
        parts.append(out)
    ec_png = os.path.join(tmp, "endcard.png")
    end_card(fpath, logo, ec_png)
    ec = os.path.join(tmp, f"{name}_end.mp4")
    run(["ffmpeg", "-y", "-loop", "1", "-i", ec_png, "-t", str(END_SEC), "-vf",
         "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", ec])
    lst = os.path.join(tmp, f"{name}.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    body = os.path.join(tmp, f"{name}_body.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body])
    shot_len = sum(s[2] for s in shots)
    total = shot_len + END_SEC - XF
    out = os.path.join(out_dir, f"mopc_medical_alert_{name}_9x16_DRAFT.mp4")
    run(["ffmpeg", "-y", "-i", body, "-i", ec, "-ss", str(mstart), "-i", os.path.join(stock, music), "-filter_complex",
         f"[0:v][1:v]xfade=transition=fade:duration={XF}:offset={shot_len - XF},format=yuv420p[v];"
         f"[2:a]atrim=0:{total},asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st={total - 1.2}:d=1.2,"
         "loudnorm=I=-15.5:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.84:level=false[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", "-t", str(total), out])
    print(out, f"{total:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stock"); ap.add_argument("out")
    ap.add_argument("--font", required=True); ap.add_argument("--logo", required=True)
    ap.add_argument("--set", default="all", choices=list(SETS) + ["all"])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for n in (SETS if a.set == "all" else [a.set]):
            build(n, a.stock, a.out, a.font, a.logo, tmp)


if __name__ == "__main__":
    main()
