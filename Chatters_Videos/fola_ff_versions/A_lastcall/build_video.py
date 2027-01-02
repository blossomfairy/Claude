"""Version A "LAST CALL": Fola's work + Friends & Family Event (25% off* select retail hair care), urgency-first (2026-12-17).
Hook "Last day: Sunday." on frame 1 (no fade) over the silver pixie, a 1-beat run of Fola's work (pixie, balayage waves,
boho braids) at 92 BPM, "Hair by Fola", pivot "Keep the look at home." into the official ad product cards + SHOP NOW, CTA on beat 20.
Real footage only (Fola's own IG clips/photos, Chatters flyer, official ad screen recording). All burned text, pills and
IG icons are cropped out; no client faces (side-profile windows skipped). The 25% is never tied to Fola's services."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
F = os.path.abspath(f"{D}/../../stylist_highlight/fola/src")
S = os.path.abspath(f"{D}/../../asma_flash_sale/src")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.05:saturation=1.03:gamma=1.01"
# clip -> ffmpeg crop to a clean 9:16 window (removes burned captions, pills, IG icons)
CLIP = {
    "pixie": ("fola_ig_short_cut.mp4", "crop=506:900:107:0"),        # 720x900, clean back views
    "waves": ("fola_ig_waves.mp4", "crop=396:704:162:396"),          # y .31-.86: top text, IG icon + @handle (y .2-.29), caption out
    "magic": ("fola_ig_magic.mp4", "crop=396:704:162:396"),          # full-bleed frame; IG icon + @handle (y .23-.29) out
    "braids": ("fola_ig_braids.mp4", "crop=446:792:137:0"),          # bottom 12% (AFTER pill) out
}
# (beat_start, beat_end, source, t0)
SEG = [
    (0, 3, "pixie", 0.8),       # HOOK: silver pixie back view, "Last day: Sunday." from frame 1
    (3, 4, "pixie", 14.6),      # pixie, second angle
    (4, 5, "waves", 1.0),       # balayage waves
    (5, 6, "braids", 0.6),      # boho braids, top down
    (6, 7, "magic", 7.1),       # soft balayage
    (7, 8, "braids", 4.2),      # braids full length
    (8, 9, "waves", 3.4),       # waves, second look
    (9, 10, "c6_after", 0),     # silver short cut still
    (10, 11, "c5_after", 0),    # curls still
    (11, 13, "c3_after", 0),    # "Hair by Fola"
    (13, 15, "pixie", 16.0),    # pivot: "Keep the look at home."
    (15, 16, "ad", 4.75),       # official ad product cards with their own 25% badges
    (16, 17, "ad", 5.85),       # (F&F card 0-2.2 s and the flyer both print "4 DAYS ONLY!" -> not used on a last-day post)
    (17, 18, "ad", 7.05),
    (18, 20, "ad", 9.45),       # official ad: SHOP NOW / IN-STORE AND ONLINE
    (20, 32, "waves", 0.5),     # CTA over the live waves (0.5-8.3 s, before the outro)
]
CTA_BEAT = 20
CTA_AT, TOTAL = CTA_BEAT * B, 32 * B


def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f):
    ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def sans(wt="SemiBold"):
    return lambda s: ht.sans(s, wt)


def title(line, sub=None, sub_script=True, y=.20, size=116):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .04)), 110)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .84)))
    if sub:
        f = ht.script(86) if sub_script else ht.fit(sub, sans(), 46, int(W * .84))
        txt(img, y + (.063 if sub_script else .052), sub, f)
    return img


def hook():
    img = ht.canvas()
    scrim(img, H * .12, H * .36, 130)
    txt(img, .205, "Last day: Sunday.", ht.fit("Last day: Sunday.", ht.serif, 150, int(W * .84)))
    txt(img, .28, "Friends & Family Event", ht.script(92))
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .38, H * .83, 150)
    rows = [("Last day: Sunday.", .455, ht.fit("Last day: Sunday.", ht.serif, 120, int(W * .84))),
            ("Friends & Family: 25% off* select hair care", .508, None),
            ("in store & online", .540, ht.sans(44, "SemiBold")),
            ("Book Fola  ·  chatters.ca  ·  306-931-3010", .588, None),
            ("Lawson Heights Mall, Saskatoon", .624, ht.sans(42, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f or ht.fit(s, sans("Bold" if "Book" in s else "SemiBold"), 48 if "Book" in s else 46, int(W * .84)))
    lg = ht.logo("white", 0.34)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .69) - lg.height // 2))
    txt(img, .757, "*Exclusions apply. Select brands, see chatters.ca.", ht.sans(30, "SemiBold"))
    return img


# (start, end, overlay, fade-in?)
O = [(0.0, 3 * B - .04, hook(), False),
     (11 * B + .08, 13 * B - .04, title("Hair by Fola", "Senior Stylist · Chatters Lawson Heights",
                                         sub_script=False), True),
     (13 * B, 15 * B - .04, title("Keep the look at home.", "Friends & Family: 25% off* select hair care",
                                   sub_script=False, size=104), False),
     (CTA_AT + .15, TOTAL + 1, cta(), True)]


def alpha(t, a, b, fin, f=.2):
    if t < a or t > b:
        return 0.0
    return max(0.0, min(1.0, (t - a) / f if fin else 1.0, (b - t) / .1))


def over(fr, ov, a):
    if a <= 0:
        return
    if a < 1:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(ov)


def photo(name):
    if name == "flyer":
        im = Image.open(f"{S}/flyer_friends_family.jpg").convert("RGB")
    else:
        im = Image.open(f"{F}/{name}.jpg").convert("RGB")
    w, h = im.size
    cw = min(w, round(h * 9 / 16))
    ch = round(cw * 16 / 9)
    x0 = min(w - cw, round(w * .275)) if name == "flyer" else (w - cw) // 2
    return im.crop((x0, 0, x0 + cw, min(h, ch))).resize((W, H), Image.LANCZOS)


def pipe(cmd, n, size):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(size[0] * size[1] * 3)
        if len(b) == size[0] * size[1] * 3:
            last = Image.frombytes("RGB", size, b)
        yield last
    p.stdout.close()
    p.wait()


def ad_cover(t0, n, x0):
    """Busy product scenes: full-height 9:16 column (x0..x0+382 of 576, y 0-680), clear of FB icons and vignette."""
    yield from pipe(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{S}/chatters_ff_ad_screenrec.mov", "-frames:v", str(n),
                     "-vf", f"fps={FPS},crop=382:680:{x0}:0,scale={W}:{H}:flags=lanczos", "-f", "rawvideo",
                     "-pix_fmt", "rgb24", "-"], n, (W, H))


def ad_frames(t0, n):
    """Official ad: crop x 69-507, y 0-680, scale to 1080 wide, extend top/bottom with the frame's own edge colour."""
    ah = round(680 * 1080 / 438) // 2 * 2
    m = Image.new("L", (W, ah), 255)
    d = ImageDraw.Draw(m)
    for i in range(60):
        d.line((0, i, W, i), fill=int(255 * i / 60))
        d.line((0, ah - 1 - i, W, ah - 1 - i), fill=int(255 * i / 60))
    y0 = (H - ah) // 2
    for im in pipe(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{S}/chatters_ff_ad_screenrec.mov", "-frames:v", str(n),
                    "-vf", f"fps={FPS},crop=438:680:69:0,scale=1080:{ah}:flags=lanczos", "-f", "rawvideo",
                    "-pix_fmt", "rgb24", "-"], n, (W, ah)):
        top = im.crop((0, 0, W, 6)).resize((1, 1), Image.BOX).getpixel((0, 0))
        bot = im.crop((0, ah - 6, W, ah)).resize((1, 1), Image.BOX).getpixel((0, 0))
        bg = Image.new("RGB", (W, H), top)
        bg.paste(bot, (0, H // 2, W, H))
        bg.paste(im, (0, y0), m)
        yield bg


def frames(src, t0, n):
    if src == "ad":
        yield from (ad_frames(t0, n) if t0 > 9.3 else ad_cover(t0, n, 120 if t0 < 2.3 else 66))
        return
    if src not in CLIP:
        f = photo(src)
        for _ in range(n):
            yield f
        return
    fn, crop = CLIP[src]
    yield from pipe(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{F}/{fn}", "-frames:v", str(n),
                     "-vf", f"fps={FPS},{crop},scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo",
                     "-pix_fmt", "rgb24", "-"], n, (W, H))


def push(img, z):
    w, h = W / z, H / z
    return img.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))


if __name__ == "__main__":
    out = f"{D}/CHATTERS_fola_ff_A_SILENT.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
        stdin=subprocess.PIPE)
    total = 0
    for a, b, src, t0 in SEG:
        f0, f1 = round(a * B * FPS), round(b * B * FPS)
        zmax = .012 if src in ("flyer", "ad") else (.035 if src not in CLIP else .02)
        for i, img in enumerate(frames(src, t0, f1 - f0)):
            p = i / max(1, f1 - f0 - 1)
            fr = push(img, 1.0 + zmax * p * p * (3 - 2 * p)).convert("RGBA")
            tt = (f0 + i) / FPS
            for oa, ob, im, fin in O:
                over(fr, im, alpha(tt, oa, ob, fin))
            ff.stdin.write(fr.convert("RGB").tobytes())
            total += 1
    ff.stdin.close()
    ff.wait()
    print(f"A_lastcall: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s (beat {CTA_BEAT})")
