"""Version B "The Glow-Up First": Asma's ash-blonde work leads (calm, 2-3 beat shots), pivot to the F&F sale, CTA to book Asma (2026-12-17).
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
S = os.path.abspath(f"{D}/../../asma_flash_sale/src")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.05:saturation=1.03:gamma=1.01"
VID = f"{S}/asma_blonde_video.mp4"
# licensed stock lives outside the repo: STOCK_DIR=/tmp/claude-0/s/092276988535/scratchpad/B/raw
STOCK = os.path.join(os.environ.get("STOCK_DIR", "/tmp/claude-0/s/092276988535/scratchpad/B/raw"), "stock_549330107.mov")
# (beat_start, beat_end, source, video t0) -- face-free windows only: 0-6, 9-12.5, 16-19, 21-26 s
SEG = [
    (0, 3, "v", 0.3),            # hook over the back view
    (3, 5, "v", 3.6),            # hand lifts the layers
    (5, 8, "p2_close", 0),       # close on the ash tones
    (8, 11, "v", 9.3),           # hand runs through the colour
    (11, 13, "v", 16.3),         # back view, stations + plants
    (13, 16, "p1_wide", 0),      # the finished shape: "Hair by Asma"
    (16, 18, "stock", 5.0),      # pivot: Adobe Stock 549330107, hands tying a gift bow (no faces; see PROVENANCE.json)
    (18, 21, "flyer", 0),        # Chatters' Friends & Family flyer
    (21, 23, "ad", 5.0),         # official ad: gift boxes, 25% OFF, in-store & online
    (23, 26, "ad", 9.3),         # official ad: SHOP NOW / IN-STORE AND ONLINE
    (26, 34, "v", 21.0),         # CTA over the live finish (21.0-26.2 s)
]
CTA_AT, TOTAL = 26 * B, 34 * B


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
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .04)), 140)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        f = ht.script(88) if sub_script else ht.fit(sub, lambda s: ht.sans(s, "SemiBold"), 44, int(W * .88))
        txt(img, y + (.063 if sub_script else .05), sub, f)
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .53, H * .95, 140)
    sans = lambda w: (lambda s: ht.sans(s, w))
    rows = [("Book with Asma", .615, ht.fit("Book with Asma", ht.serif, 112, int(W * .84))),
            ("chatters.ca  ·  306-931-3010", .672, ht.fit("chatters.ca  ·  306-931-3010", sans("Bold"), 50, int(W * .88))),
            ("Lawson Heights Mall, Saskatoon", .708, ht.sans(40, "SemiBold")),
            ("3 days left: 25% off* select hair care", .752, ht.fit("3 days left: 25% off* select hair care", sans("SemiBold"), 42, int(W * .88)))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.36)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .822) - lg.height // 2))
    txt(img, .875, "*Exclusions apply. Select retail brands, not salon services.", ht.fit(
        "*Exclusions apply. Select retail brands, not salon services.", sans("SemiBold"), 30, int(W * .88)))
    return img


# (start, end, overlay, fade-in?)
O = [(0.0, 3 * B - .05, title("3 days left", "to treat yourself."), False),
     (5 * B + .15, 8 * B - .05, title("Soft ash blonde", "long layers", y=.74, size=104), True),
     (13 * B + .15, 16 * B - .05, title("Hair by Asma", "Chatters Lawson Heights"), True),
     (16 * B + .1, 18 * B - .05, title("Keep the glow at home.", "Friends & Family Event", size=96), True),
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
    im = Image.open(f"{S}/{'flyer_friends_family' if name == 'flyer' else name}.jpg").convert("RGB")
    w, h = im.size
    cw = min(w, round(h * 9 / 16))
    x0 = min(w - cw, round(w * .275)) if name == "flyer" else (w - cw) // 2  # flyer: keep the whole jumbo-bottles badge
    im = im.crop((x0, 0, x0 + cw, h))
    return im.resize((W, H), Image.LANCZOS)


def ad_frames(t0, n):
    """Official ad, 576x704 FB screen recording: crop x 69-507, y 0-680 (drops the like/comment icons, keeps the text centred),
    scale to 1080 wide, extend top/bottom with each frame's own edge colour (plain beige card) and a 60 px feather."""
    ah = round(680 * 1080 / 438) // 2 * 2  # rows 680-704 hold the recording's dark vignette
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
        yield from ad_frames(t0, n)
        return
    if src not in ("v", "stock"):
        f = photo(src)
        for _ in range(n):
            yield f
        return
    vf = f"fps={FPS},scale={W}:{H}:flags=lanczos,{GRADE}"
    if src == "stock":  # 1920x1080 -> centre 9:16 column, slightly warmer/softer grade to sit with the salon footage
        vf = f"fps={FPS},crop=ih*9/16:ih,scale={W}:{H}:flags=lanczos,eq=contrast=1.02:saturation=0.95"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", STOCK if src == "stock" else VID, "-frames:v", str(n),
                          "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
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


out = f"{D}/CHATTERS_asma_ff_B_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .012 if src in ("flyer", "ad") else (.018 if src in ("v", "stock") else .035)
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
print(f"B_glowup: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
