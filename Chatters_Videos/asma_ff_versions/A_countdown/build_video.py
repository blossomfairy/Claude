"""Version A "Countdown": Asma's ash-blonde layers + Friends & Family Event (25% off*), urgency-first (2026-12-17).
Hook "3 days left." on frame 1 (no fade), 1- and 2-beat straight cuts at 92 BPM, the official ad's product cards with
their own 25% badges, a "3 / days / left." build before the CTA, ending on "Ends in 3 days."
Real footage only (Asma's video + photos, Chatters flyer, official ad screen recording). Video windows avoid mirror
faces (6.5-8.5, 13-15.5, 19.5-20.5 s). "3 days left" is the user's count; no end date is written."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.abspath(f"{D}/../../asma_flash_sale/src")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.05:saturation=1.03:gamma=1.01"
VID = f"{S}/asma_blonde_video.mp4"
# raw stock lives outside the repo (see PROVENANCE.json)
STOCK = os.path.join(os.environ.get("STOCK_DIR", "/tmp/claude-0/s/092276988535/scratchpad/A/raw"), "stock_549330107.mov")
# (beat_start, beat_end, source, t0)
SEG = [
    (0, 3, "v", 0.3),          # HOOK: back view, "3 days left." from frame 1
    (3, 4, "v", 3.2),          # hand lifts the layers
    (4, 5, "p2_close", 0),     # close on the ash tones
    (5, 6, "stock", 5.0),      # Adobe Stock 549330107 (free, real footage): hands fluff a gold gift bow -> into the F&F card
    (6, 8, "ad", 0.25),        # official ad: F&F 25% card with products
    (8, 9, "ad", 4.75),        # Redken card, 25% badge
    (9, 10, "ad", 5.85),       # Moroccanoil
    (10, 11, "ad", 7.05),      # milk_shake
    (11, 12, "ad", 8.25),      # curling iron
    (12, 14, "v", 16.2),       # back view + "25% off* hair care"
    (14, 15, "v", 4.6),        # layers fall back
    (15, 16, "p3_station", 0),  # finished hair at the station
    (16, 18, "flyer", 0),      # Chatters' own F&F flyer
    (18, 20, "v", 11.0),       # last hand-through
    (20, 22, "p1_wide", 0),    # finished shape + "Hair by Asma"
    (22, 24, "ad", 9.45),      # official ad: SHOP NOW / IN-STORE AND ONLINE
    (24, 25, "v", 17.6),       # countdown: "3"
    (25, 26, "v", 1.9),        # "days"
    (26, 27, "v", 10.0),       # "left."
    (27, 35, "v", 21.0),       # CTA over the live finish
]
CTA_BEAT = 27
CTA_AT, TOTAL = CTA_BEAT * B, 35 * B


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
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .04)), 105)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        f = ht.script(88) if sub_script else ht.fit(sub, sans(), 44, int(W * .88))
        txt(img, y + (.063 if sub_script else .05), sub, f)
    return img


def hook():
    img = ht.canvas()
    scrim(img, H * .13, H * .37, 125)
    txt(img, .215, "3 days left.", ht.fit("3 days left.", ht.serif, 168, int(W * .86)))
    txt(img, .29, "Friends & Family Event", ht.script(92))
    return img


def word(s, y, size=150, with_scrim=False):
    img = ht.canvas()
    if with_scrim:
        scrim(img, H * .15, H * .52, 120)
    txt(img, y, s, ht.serif(size))
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .56, H * .95, 140)
    rows = [("Ends in 3 days.", .645, ht.fit("Ends in 3 days.", ht.serif, 112, int(W * .84))),
            ("Friends & Family: 25% off* select hair care", .695, None),
            ("Book Asma  ·  chatters.ca  ·  306-931-3010", .738, None),
            ("Lawson Heights Mall, Saskatoon", .774, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f or ht.fit(s, sans("Bold" if "Book" in s else "SemiBold"), 46 if "Book" in s else 44, int(W * .88)))
    lg = ht.logo("white", 0.36)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .833) - lg.height // 2))
    txt(img, .885, "*Exclusions apply. Select brands, in store & online.", ht.sans(30, "SemiBold"))
    return img


# (start, end, overlay, fade-in?)
CD = [24 * B, 25 * B, 26 * B]
O = [(0.0, 3 * B - .04, hook(), False),
     (12 * B, 14 * B - .04, title("25% off* hair care", "Redken · Matrix · Biolage & more · select jumbo bottles",
                                  sub_script=False, size=108), False),
     (20 * B + .08, 22 * B - .04, title("Hair by Asma", "Chatters Lawson Heights"), True),
     (CD[0], CTA_AT - .04, word("3", .23, 230, True), False),
     (CD[1], CTA_AT - .04, word("days", .33), False),
     (CD[2], CTA_AT - .04, word("left.", .42), False),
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
    im = Image.open(f"{S}/{'flyer_friends_family' if name == 'flyer' else name}.jpg").convert("RGB")
    w, h = im.size
    cw = min(w, round(h * 9 / 16))
    x0 = min(w - cw, round(w * .275)) if name == "flyer" else (w - cw) // 2
    return im.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS)


def ad_cover(t0, n, x0):
    """Busy product scenes: no edge fill. Crop a full-height 9:16 column (x0..x0+382 of 576, y 0-680: still clear of the
    FB icons at x>518 and the vignette rows >680) and scale to cover 1080x1920."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{S}/chatters_ff_ad_screenrec.mov",
                          "-frames:v", str(n), "-vf", f"fps={FPS},crop=382:680:{x0}:0,scale={W}:{H}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = Image.frombytes("RGB", (W, H), b)
        yield last
    p.stdout.close()
    p.wait()


def ad_frames(t0, n):
    """Official ad (576x704 FB screen recording): crop x 69-507, y 0-680 (drops like/comment icons and the dark vignette),
    scale to 1080 wide, extend top/bottom with each frame's own edge colour and a 60 px feather."""
    ah = round(680 * 1080 / 438) // 2 * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{S}/chatters_ff_ad_screenrec.mov",
                          "-frames:v", str(n), "-vf", f"fps={FPS},crop=438:680:69:0,scale=1080:{ah}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    m = Image.new("L", (W, ah), 255)
    d = ImageDraw.Draw(m)
    for i in range(60):
        d.line((0, i, W, i), fill=int(255 * i / 60))
        d.line((0, ah - 1 - i, W, ah - 1 - i), fill=int(255 * i / 60))
    y0, last = (H - ah) // 2, None
    for _ in range(n):
        b = p.stdout.read(W * ah * 3)
        if len(b) == W * ah * 3:
            im = Image.frombytes("RGB", (W, ah), b)
            top = im.crop((0, 0, W, 6)).resize((1, 1), Image.BOX).getpixel((0, 0))
            bot = im.crop((0, ah - 6, W, ah)).resize((1, 1), Image.BOX).getpixel((0, 0))
            bg = Image.new("RGB", (W, H), top)
            bg.paste(bot, (0, H // 2, W, H))
            bg.paste(im, (0, y0), m)
            last = bg
        yield last
    p.stdout.close()
    p.wait()


def frames(src, t0, n):
    if src == "ad":
        yield from (ad_frames(t0, n) if t0 > 9.3 else ad_cover(t0, n, 120 if t0 < 2.3 else 66))
        return
    if src not in ("v", "stock"):
        f = photo(src)
        for _ in range(n):
            yield f
        return
    src_f, crop = (STOCK, "crop=ih*9/16:ih,") if src == "stock" else (VID, "")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", src_f, "-frames:v", str(n),
                          "-vf", f"fps={FPS},{crop}scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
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


if __name__ == "__main__":
    out = f"{D}/CHATTERS_asma_ff_A_SILENT.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
        stdin=subprocess.PIPE)
    total = 0
    for a, b, src, t0 in SEG:
        f0, f1 = round(a * B * FPS), round(b * B * FPS)
        zmax = .012 if src in ("flyer", "ad") else (.04 if src not in ("v", "stock") else .02)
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
    print(f"A_countdown: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s (beat {CTA_BEAT})")
