"""Version C, "Who's on your list?": Friends & Family Event (25% off* select hair care) as gift reveals, then Asma's
ash-blonde layers as the gift to yourself (2026-12-17). Real Chatters footage only: Asma's video + photos, Chatters' flyer and
official F&F ad (FB screen recording). Product scenes are clean stills from the ad, tight full-height crop (no FB icons,
no "4 DAYS ONLY" banner: it is in the recording's vignette and clashes with "3 days left"), slow push.
Cuts on the half-note pulse of Jingle Bells (92 BPM, build_music.py). Video windows avoid mirror faces.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(f"{D}/../../asma_flash_sale/src")
# Adobe Stock 549330107 "Hands tie a gift wrapping bow." (free, real camera, no faces); raw file kept outside the repo
STOCK = os.environ.get("STOCK_DIR", "/tmp/claude-0/s/092276988535/scratchpad/C/raw") + "/AdobeStock_549330107.mov"
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.05:saturation=1.03:gamma=1.01"
VID = f"{SRC}/asma_blonde_video.mp4"
# (beat_start, beat_end, source, t0)
SEG = [
    (0, 4, "gift", 9.5),         # hook: stock hands finishing a gift bow (9:16 crop on the box)
    (4, 6, "ad", 5.2),           # gift 1: Redken Extreme conditioner, 25% badge
    (6, 8, "ad", 6.3),           # gift 2: Moroccanoil Hydrating shampoo
    (8, 10, "ad", 7.4),          # gift 3: milk_shake Incredible Milk
    (10, 12, "ad", 8.6),         # gift 4: Bio Ionic curling iron
    (12, 16, "flyer", 0),        # Chatters' own F&F flyer
    (16, 19, "v", 9.2),          # turn: "...and one for you."
    (19, 21, "p2_close", 0),
    (21, 23, "v", 16.2),
    (23, 26, "p1_wide", 0),      # "Hair by Asma"
    (26, 28, "v", 11.0),
    (28, 30, "p3_station", 0),
    (30, 38, "v", 21.0),         # CTA lands on the C resolution of the chorus
]
CTA_AT, TOTAL = 30 * B, 38 * B


def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f):
    ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def title(line, sub=None, sub_script=True, y=.20, size=116):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .05)), 135)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        f = ht.script(88) if sub_script else ht.fit(sub, lambda s: ht.sans(s, "SemiBold"), 44, int(W * .88))
        txt(img, y + (.063 if sub_script else .05), sub, f)
    return img


def tag(s, y=.80):
    """Gift-tag line in the house script, low over the box (the ad's badge sits top-left)."""
    img = ht.canvas()
    scrim(img, H * (y - .06), H * (y + .06), 175)
    txt(img, y, s, ht.fit(s, ht.script, 116, int(W * .86)))
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .54, H * .95, 140)
    sans = lambda w: (lambda s: ht.sans(s, w))  # noqa: E731
    rows = [("Check off your list.", .615, ht.fit("Check off your list.", ht.serif, 104, int(W * .84))),
            ("Friends & Family: 25% off* select hair care, in store & online", .662,
             ht.fit("Friends & Family: 25% off* select hair care, in store & online", sans("SemiBold"), 42, int(W * .88))),
            ("and book Asma for you", .712, ht.fit("and book Asma for you", ht.script, 84, int(W * .8))),
            ("chatters.ca  ·  306-931-3010", .765, ht.fit("chatters.ca  ·  306-931-3010", sans("Bold"), 50, int(W * .88))),
            ("Lawson Heights Mall, Saskatoon", .80, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.34)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .848) - lg.height // 2))
    txt(img, .89, "*Exclusions apply. Select brands, see chatters.ca.", ht.sans(30, "SemiBold"))
    return img


# (start, end, overlay, fade-in?)
O = [(0.0, 4 * B - .05, title("3 days left", "to check off your list"), False),
     (4 * B + .08, 6 * B - .05, tag("for the host"), True),
     (6 * B + .08, 8 * B - .05, tag("for your bestie"), True),
     (8 * B + .08, 10 * B - .05, tag("for the roommate"), True),
     (10 * B + .08, 12 * B - .05, tag("for the one who has everything"), True),
     (16 * B + .1, 19 * B - .05, title("...and one for you."), True),
     (23 * B + .1, 26 * B - .05, title("Hair by Asma", "Chatters Lawson Heights"), True),
     (CTA_AT + .2, TOTAL + 1, cta(), True)]


def alpha(t, a, b, fin, f=.25):
    if t < a or t > b:
        return 0.0
    return max(0.0, min(1.0, (t - a) / f if fin else 1.0, (b - t) / f))


def over(fr, ov, a):
    if a <= 0:
        return
    if a < 1:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(ov)


def photo(name):
    im = Image.open(f"{SRC}/{'flyer_friends_family' if name == 'flyer' else name}.jpg").convert("RGB")
    w, h = im.size
    cw = min(w, round(h * 9 / 16))
    x0 = min(w - cw, round(w * .275)) if name == "flyer" else (w - cw) // 2  # flyer: keep the whole jumbo-bottles badge
    im = im.crop((x0, 0, x0 + cw, h))
    return im.resize((W, H), Image.LANCZOS)


def ad_still(t0):
    """One clean frame of the official ad's product scene (static card), 576x704 source: full-height crop x 52-404,
    y 32-656 keeps the 25% badge, product and gift tag; drops the logo stub, the FB like/comment icons (x > 515)
    and the red banner in the vignette rows. 9:16, ~3x Lanczos upscale with a light unsharp."""
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{SRC}/chatters_ff_ad_screenrec.mov", "-frames:v", "1",
                        "-vf", "crop=352:624:52:32", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (352, 624), b).resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(2, 60, 2))


def frames(src, t0, n):
    if src not in ("v", "gift"):
        f = ad_still(t0) if src == "ad" else photo(src)
        for _ in range(n):
            yield f
        return
    inp, vf = (STOCK, "crop=1216:2160:1150:0,") if src == "gift" else (VID, "")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", inp, "-frames:v", str(n),
                          "-vf", f"fps={FPS},{vf}scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = Image.frombytes("RGB", (W, H), b)
        yield last
    p.stdout.close()
    p.wait()


def push(img, z):
    w, h = W / z, H / z
    return img.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))


out = f"{D}/CHATTERS_asma_ff_C_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .012 if src == "flyer" else (.03 if src == "ad" else (.045 if src not in ("v", "gift") else .02))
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
print(f"asma_ff_C: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
