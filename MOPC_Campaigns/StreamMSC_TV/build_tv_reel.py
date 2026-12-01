#!/usr/bin/env python3
"""Stream MSC TV Reels (9:16) from fresh licensed Adobe Stock (none reused from earlier MOPC ads).

Usage: python3 build_tv_reel.py STOCK_DIR OUT_DIR --font Onest.ttf --logo mopc_logo.png [--set reel|bumper]
STOCK_DIR holds <adobe_id>.mov and music_481020793.wav. Renders go to OUT_DIR, never into the repo.
Copy uses only user-verified Stream MSC wording (memory mopc-tv-stream-msc, 2026-11-27).
"""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
NAVY, GREEN, WHITE, BG = (40, 64, 120), (0x99, 0xC1, 0x5C), (255, 255, 255), (0xF0, 0xF1, 0xF4)
GRAD_A, GRAD_B = (0x4B, 0x1F, 0x6C), (0x79, 0x4E, 0x9E)
MUSIC, MUSIC_IN = "music_481020793.wav", 1.0  # Adobe Stock 481020793 "A Cup Of Warm Tea"; 1 s silent lead-in

# (adobe_id, in_s, dur_s, caption, caption_centre_y, note). In points from 1 fps contact sheets.
REEL = [
    ("518203434", 9.5, 4.2, "Long winter nights\nin Pictou County.\nWhat's on Stream MSC TV?", 760,
     "red wooden houses, snow, sunset; after the snow spray settles"),
    ("835039122", 0.2, 4.4, [("Live channels,\nstreaming apps\nand on-demand.", 560, 0, 2.2), ("Featuring the TiVo experience:\nuniversal search\nand a voice remote.", 560, 2.2, 4.4)], 560,
     "thumb on remote; ends before the TV lights up with programme content at ~5 s"),
    ("1231746635", 2.0, 3.8, "", 0,
     "family on sofa; no caption: adults' faces y<871 and the sleeping child y>1070 leave no clear band"),
]
BUMPER = [
    ("1755752697", 2.0, 3.2, "Pictou County: Stream MSC TV.\nLive channels and\nstreaming apps.", 1075,
     "hug in Christmas sweaters; faces y 490-898, caption below them"),
]
# Christmas sets (2026-12-01): new stock + licensed Christmas music, never used before.
MOVIE_NIGHT = [
    ("530388727", 6.0, 4.4, "Christmas movie night\nin Pictou County?", 700,
     "red mug of cocoa with candy cane, tree bokeh"),
    ("471901149", 2.0, 5.2, "Stream MSC TV:\nlive channels,\nstreaming apps\nand on-demand.", 400,
     "woman in profile, face x>540 at its most forward: caption in the empty upper-left over the shelves", 215, 44),
]
SHOP_LOCAL = [
    ("539522346", 4.0, 3.8, "Shopping local\nthis Christmas?", 908,
     "woman in Santa hat and sweater wrapping a red gift"),
    ("865716964", 2.0, 3.6, "Your internet\ncan be local too.", 760,
     "frosted trees along a river from above; reads as rural Maritime"),
    ("1181382428", 4.0, 4.0, "Owned by the\nMunicipality of Pictou County.\nLocal team. Local phone line.", 380,
     "family hugging; faces y>512, caption above heads"),
]
# FirstHome Wireless (2026-12-01): "a good option when fibre isn't at your address". Facts from the
# Municipality's release of 2026-11-26 (munpict.ca): community-owned towers, unlimited data, TV + home phone add-ons.
FHW_NO_FIBRE = [
    ("557785120", 9.0, 4.0, "Fibre not on\nyour road yet?", 700,
     "snow-covered trees along a rural road from the driver's seat; 9-13 s avoids a foreign road sign at ~6 s"),
    ("835345790", 3.0, 4.2, "FirstHome Wireless, from our\ncommunity-owned towers.", 1090,
     "older couple on the sofa; faces y<951 incl. hair margin, caption on their laps", None, 48),
    ("625906708", 2.0, 4.2, "No data caps.\nTV and home phone too.", 430,
     "dad and kids streaming on a tablet in a blanket fort; faces y>870, caption over the plaid blanket"),
]
# "Stay sovereign" re-cut of the Switch Kit dish Reel (user 2026-12-01): same shots as PC v4, plus a
# Starlink-style dish photo (Adobe Stock 1093727994, no logo visible) and new audio.
GRADE = {"332597106": "eq=gamma=1.18:contrast=0.97,"}  # PC v4 shadow lift (mopc_qc expo)
SOVEREIGN = [
    ("1093727994", 0.0, 3.4, "Thinking about a foreign\nsatellite dish?", 470,
     "flat satellite-internet dish on a rooftop, foggy; still photo with slow push-in; dish y>750"),
    ("705964874", 0.0, 2.8, "Stay sovereign.", 400,
     "woman at snowy window with tea; face y 600-800, caption over the snowy branches"),
    ("239313811", 1.0, 3.0, "Fibre is reaching roads\nacross Pictou County.", 560,
     "top-down snowy spruce road (PC v4)"),
    ("488952206", 1.0, 3.2, "Check your address first.\nCall 1-833-727-2256", 1040,
     "grey-haired woman laughing on the phone (PC v4 T13); face/phone y<850, caption on her sweater"),
    ("332597106", 3.0, 3.6, "We do the switch.\nYou connect with your loved ones.", 1290,
     "senior man at tablet; chin reaches y~1170 as he leans in, tablet y>1380: 2-line pill between", None, 50),
]
SETS = {  # name: (shots, music file, music in-point, end-card line, output name)
    "reel": (None, MUSIC, MUSIC_IN, "Stream MSC TV", "winter_night_in"),
    "bumper": (None, MUSIC, MUSIC_IN, "Stream MSC TV", "bumper_6s"),
    "movie": (MOVIE_NIGHT, "music_519147383.wav", 0.6, "Stream MSC TV", "christmas_movie_night"),
    "fhw": (FHW_NO_FIBRE, "music_1536842194.wav", 0.0,  # Adobe Stock 1536842194 "Happy Bells Christmas (loop1)", looped; user: "more cheerful and Christmas"
            "FirstHome Wireless", "firsthome_wireless_no_fibre"),
    "sovereign": (SOVEREIGN, "music_692538272.wav", 15.0, "Built by us. For us.", "switch_stay_sovereign"),  # Adobe Stock 692538272 "Santa's Magic Sleigh"
    "local": (SHOP_LOCAL, "music_2244553682.wav", 0.0, "Built by us. For us.", "christmas_shop_local"),
}
CROPX = {"471901149": "iw*0.52"}
ZOOM = {"557785120": 1.22}  # top-aligned crop: cuts the car dashboard out of the frame
END_SEC, XF = 3.5, 0.4


def font(path, size):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    return f


def pill(text, fpath, size, yc, out, fill_a=GRAD_A, fill_b=GRAD_B, xc=W / 2):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = font(fpath, size)
    lines = text.split("\n")
    lh = int(size * 1.25)
    tw = max(f.getlength(l) for l in lines)
    pw, ph = int(tw + size * 1.3), lh * len(lines) + int(size * 0.75)
    x0, y0 = int(xc - pw / 2), int(yc - ph / 2)
    grad = Image.new("RGBA", (pw, ph))
    gd = ImageDraw.Draw(grad)
    for x in range(pw):
        t = x / max(pw - 1, 1)
        gd.line([(x, 0), (x, ph)], fill=tuple(int(fill_a[k] + (fill_b[k] - fill_a[k]) * t) for k in range(3)) + (240,))
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=int(size * 0.6), fill=255)
    img.paste(grad, (x0, y0), mask)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        d.text((xc - f.getlength(l) / 2, y0 + size * 0.36 + i * lh), l, font=f, fill=WHITE)
    img.save(out)


def end_card(fpath, logo, out, tag="Stream MSC TV"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    lg = Image.open(logo).convert("RGBA")
    lw = 640
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    img.paste(lg, ((W - lw) // 2, 560), lg)
    f1, f2, f3 = font(fpath, 60), font(fpath, 64), font(fpath, 48)
    y = 560 + lg.height + 90
    for t in [tag]:
        d.text((W / 2 - f1.getlength(t) / 2, y), t, font=f1, fill=NAVY)
    y += 150
    t = "Check your address"
    pw, ph = int(f2.getlength(t) + 110), 130
    d.rounded_rectangle([(W - pw) / 2, y, (W + pw) / 2, y + ph], radius=65, fill=GREEN)
    d.text((W / 2 - f2.getlength(t) / 2, y + 30), t, font=f2, fill=WHITE)
    y += ph + 70
    for t in ["mopcnetwork.ca", "1-833-727-2256"]:
        d.text((W / 2 - f3.getlength(t) / 2, y), t, font=f3, fill=NAVY)
        y += 72
    img.save(out)


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def shot(stock, s, fpath, tmp, i):
    aid, t0, dur, cap, yc, _ = s[:6]
    size = s[7] if len(s) > 7 else (54 if i else 58)
    # cap is a string, or a list of (text, y_centre, t_start, t_end) shown in turn on one shot; "" = no caption
    caps = cap if isinstance(cap, list) else ([(cap, yc, 0, dur)] if cap else [])
    pngs = []
    for k, (txt, y, a0, a1) in enumerate(caps):
        pngs.append((os.path.join(tmp, f"cap{i}_{k}.png"), a0, a1))
        pill(txt, fpath, size, y, pngs[-1][0], xc=s[6] if len(s) > 6 and s[6] else W / 2)
    out = os.path.join(tmp, f"shot{i}.mp4")
    fc = (f"[0:v]setparams=color_trc=bt709,{GRADE.get(aid, '')}trim=start={t0}:duration={dur},setpts=PTS-STARTPTS,fps=30,"
          f"scale={int(W * ZOOM.get(aid, 1)) // 2 * 2}:{int(H * ZOOM.get(aid, 1)) // 2 * 2}:force_original_aspect_ratio=increase,"
          f"crop={W}:{H}:{CROPX.get(aid, '(iw-ow)/2')}:0,"
          f"zoompan=z='1+0.04*on/({dur}*30)':d=1:s={W}x{H}:fps=30[v0];")
    prev = "[v0]"
    for k, (_, a0, a1) in enumerate(pngs):
        fc += f"{prev}[{k + 1}:v]overlay=0:0:enable='between(t,{a0},{a1})'[o{k}];"
        prev = f"[o{k}]"
    fc += f"{prev}format=yuv420p[v]"
    cap_in = sum([["-i", q] for q, _, _ in pngs], [])
    src = os.path.join(stock, f"{aid}.mov")
    src_in = ["-i", src] if os.path.exists(src) else ["-loop", "1", "-framerate", "30", "-i", os.path.join(stock, f"{aid}.jpg")]
    run(["ffmpeg", "-y", *src_in, *cap_in, "-filter_complex", fc,
         "-map", "[v]", "-an", "-t", str(dur), "-c:v", "libx264", "-crf", "18", out])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stock"); ap.add_argument("out")
    ap.add_argument("--font", required=True); ap.add_argument("--logo", required=True)
    ap.add_argument("--set", default="reel", choices=list(SETS))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    shots, music, music_in, tag, name = SETS[a.set]
    shots = shots or (REEL if a.set == "reel" else BUMPER)
    parts = [shot(a.stock, s, a.font, tmp, i) for i, s in enumerate(shots)]
    ec_png, ec = os.path.join(tmp, "end.png"), os.path.join(tmp, "end.mp4")
    end_card(a.font, a.logo, ec_png, tag)
    end_d = 3.2 if a.set == "bumper" else END_SEC
    run(["ffmpeg", "-y", "-loop", "1", "-i", ec_png, "-t", str(end_d), "-vf",
         f"fps=30,zoompan=z='1.04-0.04*on/({end_d}*30)':d=1:s={W}x{H}:fps=30,format=yuv420p",
         "-c:v", "libx264", "-crf", "18", ec])
    # chain xfades: body shots, then fade to the end card
    durs = [s[2] for s in shots] + [end_d]
    inputs = sum([["-i", p] for p in parts + [ec]], [])
    fc, prev, off = "", "[0:v]", 0.0
    for k in range(1, len(durs)):
        off += durs[k - 1] - XF
        trans = "fadewhite" if k == len(durs) - 1 else "fade"
        fc += f"{prev}[{k}:v]xfade=transition={trans}:duration={XF}:offset={off:.3f}[x{k}];"
        prev = f"[x{k}]"
    total = sum(durs) - XF * (len(durs) - 1)
    body = os.path.join(tmp, "body.mp4")
    run(["ffmpeg", "-y", *inputs, "-filter_complex", fc + f"{prev}format=yuv420p[v]", "-map", "[v]",
         "-c:v", "libx264", "-crf", "18", body])
    prefix = "mopc_streammsc" if a.set in ("reel", "bumper", "movie") else "mopc"
    out = os.path.join(a.out, f"{prefix}_{name}_9x16.mp4")
    run(["ffmpeg", "-y", "-i", body, "-stream_loop", "-1", "-ss", str(music_in), "-i", os.path.join(a.stock, music), "-filter_complex",
         f"[1:a]atrim=0:{total},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st={total-1.2}:d=1.2,"
         "loudnorm=I=-15.5:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.84:level=false[a]", "-map", "0:v", "-map", "[a]",
         "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         "-t", f"{total:.3f}", out])
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
