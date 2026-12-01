#!/usr/bin/env python3
"""Build the Switch Kit "Before you buy a dish" people spot from licensed Adobe Stock clips.

Usage: python3 build_stock_spot.py STOCK_DIR OUT_DIR [--formats 9x16,16x9]
STOCK_DIR holds <adobe_id>.mov clips, music_511566836.wav, and the motion-reel render
mopc_switch_before_you_buy_<fmt>.mp4 (its last 2.5 s is reused as the end card).
Renders go to OUT_DIR, never into the repo.
"""
import argparse, glob, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

PURPLE, NAVY, GREEN, WHITE = (120, 80, 157), (40, 64, 120), (153, 193, 92), (255, 255, 255)

# (adobe_id, in_s, dur_s, caption, note). In/out points chosen from timestamped contact sheets.
# Every shot must read as rural Pictou County in winter (user rule 2026-11-30). Rejected and why:
# 411355774 (Midwest silos, flat), 2060575321 (European flat, summer clothes), 273275661 (man looks bored at TV),
# 763453035 (young hands, not needed), 531286984 (summer foliage), 1874984962 (lakeside suburb, kept as spare).
SHOTS = [
    ("411359779", 0.0, 3.0, "Thinking about a satellite dish?", "rolling snowy farmland, mixed treeline, golden hour"),
    ("497291776", 0.3, 2.9, "Check your address first.", "senior woman alone at snowy window, mustard sweater (cut before man enters at 3.3s)"),
    ("431439508", 2.9, 3.1, "Call our local team: 1-833-727-2256", "she's on the phone, he points at the laptop"),
    ("239313811", 3.4, 3.2, "Fibre is reaching roads across Pictou County.", "top-down spruce forest road in snow"),
    ("332597106", 2.6, 3.0, "We do the switch. You connect with your loved ones.", "senior waves at tablet; screen faces away"),
]
# Native vertical set (user 2026-11-30: "images already reel size, not YouTube"). (id, in, dur, caption, note, zoom)
VSHOTS = [
    ("705964874", 0.0, 3.0, "Thinking about a satellite\u00a0\U0001F47D dish?", "woman at window, snowy branches, tea, candle (user: alien emoji = not from Canada)", 1.0),
    ("687746285", 5.6, 3.0, "Fibre is reaching roads across Pictou County.", "snowy tree-lined country road POV; zoom crops dashboard; skips shed at 2.8s", 1.12),
    ("705693110", 3.4, 3.2, "Check your address first. Call 1-833-727-2256", "senior woman on phone at home, red cardigan", 1.0),
    ("2067654915", 1.25, 3.3, "We do the switch. You connect with your loved ones.", "couple in winter sweaters laughing at phone, wood windows", 1.0),
]
# "Got Starlink? Fair enough." people reel (Starlink naming allowed, user 2026-11-30); different segments/clips from the reel above.
VSHOTS_FAIR = [
    ("705964874", 5.0, 3.0, "Got Starlink? Fair enough.", "same woman, now sipping tea, content", 1.0),
    ("708014566", 2.0, 3.0, "It made sense when nothing reached your road.", "snowy spruce forest aerial: remoteness", 1.0),
    ("2060585073", 0.0, 3.1, "Now fibre may be at your road. We do the switch for you.", "installer in work overalls explaining a clipboard checklist; face out of frame", 1.0),
    ("2067654915", 5.0, 3.3, "You connect with your loved ones.", "couple in winter sweaters laughing at a phone", 1.0),
]
# Upgraded home wireless vs Starlink (client meeting 2026-11-26: "Starlink buster", nearly 30 towers, free month +
# free installation if ordered before Dec 31). Offer wording + Starlink TV/phone claim still to verify.
VSHOTS_WIRELESS = [
    ("687746285", 16.6, 3.0, "No fibre on your road yet?", "snowy tree-lined country road POV (dash cropped)", 1.12),
    ("708014566", 8.0, 3.4, "Our new home wireless fills the gaps from nearly 30 local towers.", "snowy spruce forest aerial", 1.0),
    ("830861455", 4.0, 3.2, "TV and home phone too. Starlink doesn't offer those.", "grandmother and kids on couch watching TV; zoom crops TV edge", 1.15),
    ("1764872782", 2.9, 3.4, "Order by Dec 31: a free month + free installation [TBC]", "family selfie by the Christmas tree", 1.0),
]
# "Stay sovereign" (user 2026-12-01): original dish Reel, same shots and music; new hook, "Stay sovereign.",
# and a Starlink-style dish (Adobe Stock 1093727994, cutout, no logo) composited into the snowy yard behind the
# woman at the window. 705964874s.mov = 705964874.mov with that overlay (see SHOTLIST/Switch Kit notes).
VSHOTS_SOVEREIGN = [
    # user 2026-12-01: hook stays longer, including over the dish clip (placed above the dishes, never on them);
    # "Stay sovereign." only when the road appears.
    ("705964874s", 0.0, 4.8, "Thinking about a foreign satellite dish?", "woman at window; dish outside in the snow", 1.0),
    # user-supplied time-lapse (DISHYtech, Starlink dishes in a blizzard, 2:00-2:30) sped 15x to 2 s, cropped
    # vertical around the dishes (dishes y ~1020-1410). Third-party footage: needs the creator's permission.
    ("dishy_blizzard", 0.0, 2.0, "Thinking about a foreign satellite dish?", "dishes getting buried in a blizzard", 1.0, 620),
    ("687746285", 5.6, 1.6, "Stay sovereign.", "road appears: snowy country road POV (original shot)", 1.12),
    ("687746285", 7.2, 2.4, "FirstHome Wireless is reaching homes across Pictou County.", "same road shot continues", 1.12),
] + VSHOTS[2:]
END_SEC = 2.5
SIZES = {"9x16": (1080, 1920), "16x9": (1920, 1080)}


def font(size):
    for p in glob.glob(os.path.expanduser("~/.claude/skills/**/Montserrat-wght.ttf"), recursive=True):
        f = ImageFont.truetype(p, size)
        try:
            f.set_variation_by_name("Bold")
        except Exception:
            pass
        return f
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)


def wrap(text, f, max_w):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if run_len(t, f, f.size) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > 1 and len(lines[-1].split(" ")) == 1:  # no orphan last word: move one word down
        prev = lines[-2].split(" ")
        if len(prev) > 1:
            lines[-2], lines[-1] = " ".join(prev[:-1]), prev[-1] + " " + lines[-1]
    return lines


EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def is_emoji(ch):
    return ord(ch) >= 0x1F000 or 0x2600 <= ord(ch) <= 0x27BF


def emoji_img(ch, size):
    f = ImageFont.truetype(EMOJI_FONT, 109)
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * size / im.height), size), Image.LANCZOS)


def run_len(text, f, size):
    return sum(size * 1.05 if is_emoji(c) else f.getlength(c) for c in text) if any(is_emoji(c) for c in text) else f.getlength(text)


def draw_run(img, d, x, y, text, f, size):
    for c in text:
        if is_emoji(c):
            e = emoji_img(c, int(size * 0.95))
            img.alpha_composite(e, (int(x), int(y + size * 0.1)))
            x += size * 1.05
        else:
            d.text((x, y), c, font=f, fill=WHITE)
            x += f.getlength(c)


def pill_png(text, W, H, y_center, size, path):
    """Purple pill, white Montserrat Bold, centred at y_center (house style: purple pill captions)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(size)
    lines = wrap(text, f, int(W * 0.78))
    lh = int(size * 1.25)
    tw = max(run_len(l, f, size) for l in lines)
    pw, ph = int(tw + size * 1.2), lh * len(lines) + int(size * 0.7)
    x0, y0 = (W - pw) // 2, int(y_center - ph / 2)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=int(size * 0.6), fill=PURPLE + (240,))
    for i, l in enumerate(lines):
        draw_run(img, d, (W - run_len(l, f, size)) / 2, y0 + size * 0.35 + i * lh, l, f, size)
    img.save(path)


def phone_ui_png(W, H, path):
    """MOPC address-check screen shown through the keyed phone (source frame 1080x1920)."""
    img = Image.new("RGB", (1080, 1920), NAVY)
    d = ImageDraw.Draw(img)
    f1, f2, f3 = font(46), font(30), font(34)
    d.text((215, 520), "MOPC Network", font=f1, fill=WHITE)
    d.text((215, 600), "Check your address", font=f2, fill=WHITE)
    d.rounded_rectangle([200, 670, 640, 740], radius=14, fill=WHITE)
    d.text((222, 690), "123 Your Road", font=f2, fill=(120, 120, 120))
    d.rounded_rectangle([200, 770, 640, 845], radius=36, fill=GREEN)
    d.text((300, 788), "Check address", font=f3, fill=WHITE)
    img.save(path)


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def build_shot(stock, s, fmt, tmp, idx):
    aid, t0, dur, cap, _ = s
    W, H = SIZES[fmt]
    src = os.path.join(stock, f"{aid}.mov")
    cap_png = os.path.join(tmp, f"cap{idx}_{fmt}.png")
    if fmt == "9x16":
        pill_png(cap, W, H, 1400, 58 if idx else 64, cap_png)
    else:
        pill_png(cap, W, H, 905, 52, cap_png)
    out = os.path.join(tmp, f"shot{idx}_{fmt}.mp4")
    base = f"trim=start={t0}:duration={dur},setpts=PTS-STARTPTS,fps=30"
    vertical_src = aid == "763453035"
    if vertical_src:  # key the green screen, show the MOPC UI behind it
        ui = os.path.join(tmp, "phone_ui.png")
        phone_ui_png(W, H, ui)
        keyed = (f"[0:v]{base},scale=1080:1920,chromakey=0x2fd23d:0.16:0.06,despill=green[k];"
                 f"[2:v]scale=1080:1920,loop=-1:1,trim=duration={dur}[ui];[ui][k]overlay[ph];")
        if fmt == "9x16":
            fc = keyed + "[ph]null[v0];"
        else:
            fc = keyed + ("[ph]split[a][b];[a]scale=1920:-2,crop=1920:1080,boxblur=30,eq=brightness=-0.12[bg];"
                          "[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0[v0];")
        inputs = ["-i", src, "-i", cap_png, "-i", ui]
    else:
        if fmt == "9x16":  # house style: sharp centre band + blur fill
            fc = (f"[0:v]{base},split[a][b];[a]scale=-2:1920,crop=1080:1920,boxblur=30,eq=brightness=-0.15[bg];"
                  "[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2[v0];")
        else:
            fc = f"[0:v]{base},scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080[v0];"
        inputs = ["-i", src, "-i", cap_png]
    fc += "[v0][1:v]overlay=0:0,format=yuv420p[v]"
    run(["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-an", "-t", str(dur),
         "-c:v", "libx264", "-crf", "18", "-preset", "medium", out])
    return out


def build_vshot(stock, s, tmp, idx):
    aid, t0, dur, cap, _, zoom = s[:6]
    cap_png = os.path.join(tmp, f"vcap{idx}.png")
    pill_png(cap, 1080, 1920, s[6] if len(s) > 6 else 1400, 62 if idx == 0 else 58, cap_png)
    w, h = int(1080 * zoom) // 2 * 2, int(1920 * zoom) // 2 * 2
    fc = (f"[0:v]trim=start={t0}:duration={dur},setpts=PTS-STARTPTS,fps=30,"
          f"scale={w}:{h}:force_original_aspect_ratio=increase,crop=1080:1920:(iw-1080)/2:0[v0];"
          "[v0][1:v]overlay=0:0,format=yuv420p[v]")
    out = os.path.join(tmp, f"vshot{idx}.mp4")
    run(["ffmpeg", "-y", "-i", os.path.join(stock, f"{aid}.mov"), "-i", cap_png, "-filter_complex", fc,
         "-map", "[v]", "-an", "-t", str(dur), "-c:v", "libx264", "-crf", "18", "-preset", "medium", out])
    return out


def finish(stock, tmp, parts, total, out):
    lst = os.path.join(tmp, os.path.basename(out) + ".txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    music = os.path.join(stock, "music_511566836.wav")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", music, "-filter_complex",
         f"[1:a]atrim=0:{total},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st={total-1.2}:d=1.2,"
         "loudnorm=I=-15:TP=-1.5:LRA=11[a]", "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "18",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", str(total), out])
    print(out, f"{total:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stock")
    ap.add_argument("out")
    ap.add_argument("--formats", default="9x16,16x9")
    ap.add_argument("--vertical", action="store_true", help="native 9:16 stock set (VSHOTS), Reels only")
    ap.add_argument("--set", default="dish", choices=["dish", "fair", "wireless", "sovereign"], help="which vertical reel")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    if a.vertical:
        shots, name = {"dish": (VSHOTS, "before_you_buy"), "fair": (VSHOTS_FAIR, "fair_enough"),
                       "wireless": (VSHOTS_WIRELESS, "wireless_vs_starlink"),
                       "sovereign": (VSHOTS_SOVEREIGN, "stay_sovereign")}[a.set]
        parts = [build_vshot(a.stock, s, tmp, i) for i, s in enumerate(shots)]
        end = os.path.join(tmp, "vend.mp4")
        end_sec = END_SEC
        if a.set == "sovereign":  # house-style end card (user 2026-12-01: "end card is wrong"): logo, tagline, green
            end_sec = 3.0         # "Check your address" pill, mopcnetwork.ca, 1-833-727-2256 (build_tv_reel.end_card)
            run(["ffmpeg", "-y", "-loop", "1", "-i", os.path.join(a.stock, "endcard_sovereign.png"), "-t", str(end_sec), "-vf",
                 "fps=30,zoompan=z='1.04-0.04*on/90':d=1:s=1080x1920:fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", end])
        else:
            run(["ffmpeg", "-y", "-sseof", f"-{END_SEC}", "-i", os.path.join(a.stock, "mopc_switch_before_you_buy_9x16.mp4"),
                 "-an", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", end])
        finish(a.stock, tmp, parts + [end], sum(s[2] for s in shots) + end_sec,
               os.path.join(a.out, f"mopc_switch_reel_{name}_9x16.mp4"))
        return
    for fmt in a.formats.split(","):
        parts = [build_shot(a.stock, s, fmt, tmp, i) for i, s in enumerate(SHOTS)]
        end_src = os.path.join(a.stock, f"mopc_switch_before_you_buy_{fmt}.mp4")
        end = os.path.join(tmp, f"end_{fmt}.mp4")
        run(["ffmpeg", "-y", "-sseof", f"-{END_SEC}", "-i", end_src, "-an", "-vf", "fps=30,format=yuv420p",
             "-c:v", "libx264", "-crf", "18", end])
        parts.append(end)
        lst = os.path.join(tmp, f"list_{fmt}.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        total = sum(s[2] for s in SHOTS) + END_SEC
        out = os.path.join(a.out, f"mopc_switch_people_before_you_buy_{fmt}.mp4")
        music = os.path.join(a.stock, "music_511566836.wav")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", music, "-filter_complex",
             f"[1:a]atrim=0:{total},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st={total-1.2}:d=1.2,"
             "loudnorm=I=-15:TP=-1.5:LRA=11[a]", "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "18",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", str(total), out])
        print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
