"""Asma's ash-blonde layers + Friends & Family Event (25% off*) urgency reel (2026-12-17).
Real Chatters Lawson Heights footage only (Asma's video + 3 photos, user uploads). Sale facts verified on chatters.ca
2026-12-17: 25% off select brands (Redken, Pureology, Moroccanoil, milk_shake, Loma, AG Care, DESIGNME, Biolage, Matrix,
Drybar, Holiday Kits), "*Exclusions apply". Chatters flyer: "Friends & Family Event, 25% off*, 4 days only, Redken/Matrix/Biolage +more, select jumbo bottles included". "3 days left" is the user's count.
Natural look: full-bleed shots, straight cuts every 2 beats (92 BPM) for urgency, slow push, house serif/script,
feathered scrim, no pills/boxes/flashes. Video windows avoid mirror faces (6.5-8.5, 13-15.5, 19.5-20.5 s)."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.05:saturation=1.03:gamma=1.01"
VID = f"{D}/src/asma_blonde_video.mp4"
# (beat_start, beat_end, source, video t0)
SEG = [
    (0, 3, "v", 0.3),            # back view, salon behind
    (3, 5, "v", 3.2),            # hand lifts the layers
    (5, 7, "p2_close", 0),       # photo: close on the ash tones
    (7, 9, "v", 9.2),            # hand runs through the colour
    (9, 12, "flyer", 0),         # Chatters' own Friends & Family flyer (user upload 2026-12-17), centre 9:16 column
    (12, 14, "v", 16.2),         # back view, stations + plants
    (14, 16, "v", 4.6),          # the layers falling back into place
    (16, 19, "p1_wide", 0),      # photo: the finished shape
    (19, 21, "v", 11.0),         # last hand-through
    (21, 23, "ad", 9.6),         # official Chatters F&F ad (FB screen recording): "SHOP NOW / IN-STORE AND ONLINE", FB icons cropped
    (23, 31, "v", 21.0),         # CTA over the live finish
]
CTA_AT, TOTAL = 23 * B, 31 * B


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
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .04)), 105)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        f = ht.script(88) if sub_script else ht.fit(sub, lambda s: ht.sans(s, "SemiBold"), 44, int(W * .88))
        txt(img, y + (.063 if sub_script else .05), sub, f)
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .56, H * .95, 140)
    rows = [("Ends in 3 days.", .645, ht.fit("Ends in 3 days.", ht.serif, 104, int(W * .84))),
            ("Friends & Family: 25% off* select hair care, in store & online", .695, ht.fit("Friends & Family: 25% off* select hair care, in store & online",
                                                                       lambda s: ht.sans(s, "SemiBold"), 42, int(W * .88))),
            ("Book Asma  ·  chatters.ca  ·  306-931-3010", .74, ht.fit("Book Asma  ·  chatters.ca  ·  306-931-3010",
                                                                     lambda s: ht.sans(s, "Bold"), 46, int(W * .88))),
            ("Lawson Heights Mall, Saskatoon", .776, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.36)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .835) - lg.height // 2))
    txt(img, .885, "*Exclusions apply. Select brands, see chatters.ca.", ht.sans(30, "SemiBold"))
    return img


# (start, end, overlay, fade-in?)
O = [(0.0, 3 * B - .05, title("3 days left.", "Friends & Family Event"), False),
     (12 * B + .1, 14 * B - .05, title("25% off* hair care", "Redken · Matrix · Biolage & more · select jumbo bottles",
                                       sub_script=False, size=104), True),
     (16 * B + .1, 19 * B - .05, title("Hair by Asma", "Chatters Lawson Heights"), True),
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
    im = Image.open(f"{D}/src/{'flyer_friends_family' if name == 'flyer' else name}.jpg").convert("RGB")
    w, h = im.size
    cw = min(w, round(h * 9 / 16))
    x0 = min(w - cw, round(w * .275)) if name == "flyer" else (w - cw) // 2  # flyer: keep the whole jumbo-bottles badge
    im = im.crop((x0, 0, x0 + cw, h))
    return im.resize((W, H), Image.LANCZOS)


def ad_frames(t0, n):
    """Official ad, 576x704 FB screen recording: crop x 69-507, y 0-680 (drops the like/comment icons, keeps the text centred),
    scale to 1080 wide, extend top/bottom with each frame's own edge colour (plain beige card) and a 60 px feather."""
    ah = round(680 * 1080 / 438) // 2 * 2  # rows 680-704 hold the recording's dark vignette
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{D}/src/chatters_ff_ad_screenrec.mov",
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
        yield from ad_frames(t0, n)
        return
    if src != "v":
        f = photo(src)
        for _ in range(n):
            yield f
        return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", VID, "-frames:v", str(n),
                          "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos,{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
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


out = f"{D}/CHATTERS_asma_flash_sale_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .012 if src in ("flyer", "ad") else (.045 if src != "v" else .02)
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
print(f"asma_flash_sale: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
