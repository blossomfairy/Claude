"""Version B "Fola Showcase": work-first, premium and calm (2026-12-17).
Hook: "Hair by Fola" over a before | after split (afro -> boho braids) on frame 1; four transformations breathe with
slow pushes; short Fola portrait ("Fola · Senior Stylist"); pivot "Sunday is the last day of Friends & Family" over the
Chatters flyer + official ad product cards; CTA to book Fola. Sale = retail hair care only, never Fola's services.
Own assets only (Fola's IG clips/stills, approved portrait, Chatters flyer/ad); burned text/icons cropped away.
E_lofi bed, 92 BPM, cuts on beats."""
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
GRADE = "eq=contrast=1.04:saturation=1.03"
# video crops (720x1280 / 720x900 sources): waves x 15-475 / y 320-1138 drops top text, bottom caption, IG icon + @handle
# (x>=485, y 290-390); short cut 9:16 centre column
VCROP = {"waves": (f"{F}/fola_ig_waves.mp4", "crop=460:818:15:320"),
         "short": (f"{F}/fola_ig_short_cut.mp4", "crop=506:900:107:0")}
# (beat_start, beat_end, source, video t0)
SEG = [
    (0, 3, "split", 0),          # hook: before | after, "Hair by Fola"
    (3, 7, "c4_after", 0),       # boho braids, slow push
    (7, 9, "c1_before", 0),      # flat, grown-out colour
    (9, 12, "waves", 0.6),       # -> soft dimensional waves (live, before label at 0-0.4 s skipped)
    (12, 14, "c6_before", 0),    # silver bob
    (14, 18, "short", 1.0),      # -> silver pixie, back view (side views with ear/cheek skipped)
    (18, 20, "c3_before", 0),
    (20, 23, "c3_after", 0),
    (23, 27, "portrait", 0),     # Fola (staff, approved Nov highlight)
    (27, 30, "ad", 4.7),         # pivot: "Sunday is the last day" over official ad product cards w/ 25% badges
    (30, 33, "flyer", 0),        # Chatters F&F flyer, no overlay (its own header carries it)
    (33, 35, "ad", 9.3),         # SHOP NOW / in-store and online
    (35, 45, "c2_after", 0),     # CTA
]
CTA_AT, TOTAL = 35 * B, 45 * B


def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f, x=W // 2):
    ht.shadow_text(img, (x, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def title(line, sub=None, y=.20, size=116, sub_size=88):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .04)), 140)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        txt(img, y + .063, sub, ht.fit(sub, ht.script, sub_size, int(W * .86)))
    return img


def label(s, y=.72, x=W // 2, a=110):
    img = ht.canvas()
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((x - 260, H * (y - .05), x + 260, H * (y + .025)), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(50)))
    img.alpha_composite(sh)
    txt(img, y, s, ht.script(84), x)
    return img


def hook():
    img = title("Hair by Fola", "Chatters Lawson Heights", y=.19, size=128, sub_size=76)
    for s, x in (("Before", W // 4), ("After", 3 * W // 4)):
        img.alpha_composite(label(s, .74, x))
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .37, H * .81, 165)
    sans = lambda w: (lambda s: ht.sans(s, w))
    rows = [("Sunday is the last day", .445, ht.fit("Sunday is the last day", ht.serif, 104, int(W * .84))),
            ("Friends & Family: 25% off* select hair care,", .498, ht.fit(
                "Friends & Family: 25% off* select hair care,", sans("SemiBold"), 42, int(W * .84))),
            ("in store & online", .530, ht.sans(42, "SemiBold")),
            ("Book Fola  ·  chatters.ca  ·  306-931-3010", .592, ht.fit(
                "Book Fola  ·  chatters.ca  ·  306-931-3010", sans("Bold"), 48, int(W * .84))),
            ("Lawson Heights Mall, Saskatoon", .630, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.34)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .695) - lg.height // 2))
    d = "*Exclusions apply. Select brands, see chatters.ca."
    txt(img, .770, d, ht.fit(d, sans("SemiBold"), 30, int(W * .84)))
    return img


# (start, end, overlay, fade-in?)
O = [(0.0, 3 * B - .05, hook(), False),
     (7 * B + .1, 9 * B - .05, label("Before"), True),
     (12 * B + .1, 14 * B - .05, label("Before"), True),
     (18 * B + .1, 20 * B - .05, label("Before"), True),
     (23 * B + .2, 27 * B - .05, title("Fola", "Senior Stylist  ·  Chatters Lawson Heights", y=.70, size=150, sub_size=70), True),
     (27 * B + .1, 30 * B - .05, title("Sunday is the last day", "of Friends & Family", y=.16, size=100), True),
     (CTA_AT + .2, TOTAL + 1, cta(), True)]


def alpha(t, a, b, fin, f=.3):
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


def cover(im, w, h, cx=.5):
    """Scale to cover w x h, crop around horizontal centre cx."""
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0 = min(max(0, round(im.width * cx - w / 2)), im.width - w)
    y0 = (im.height - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def photo(name):
    if name == "flyer":  # 9:16 column at x0=.275 w keeps the whole jumbo-bottles badge
        im = Image.open(f"{S}/flyer_friends_family.jpg").convert("RGB")
        w, h = im.size
        cw = round(h * 9 / 16)
        x0 = min(w - cw, round(w * .275))
        return im.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS)
    if name == "split":
        img = Image.new("RGB", (W, H))
        img.paste(cover(Image.open(f"{F}/c4_before.jpg").convert("RGB"), W // 2, H), (0, 0))
        img.paste(cover(Image.open(f"{F}/c4_after.jpg").convert("RGB"), W // 2, H), (W // 2, 0))
        ImageDraw.Draw(img).rectangle((W // 2 - 2, 0, W // 2 + 1, H), fill=ht.TITLE_WHITE)  # hairline seam
        return img
    cx = .42 if name == "portrait" else .5
    return cover(Image.open(f"{F}/{name}.jpg").convert("RGB"), W, H, cx)


def ad_frames(t0, n):
    """Official ad, 576x704 FB screen recording: crop x 69-507, y 0-680, scale to 1080 wide,
    extend top/bottom with each frame's own edge colour and a 60 px feather (from asma_flash_sale)."""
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
        yield from ad_frames(t0, n)
        return
    if src not in VCROP:
        f = photo(src)
        for _ in range(n):
            yield f
        return
    path, crop = VCROP[src]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", path, "-frames:v", str(n),
                          "-vf", f"fps={FPS},{crop},scale={W}:{H}:flags=lanczos,{GRADE}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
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


out = f"{D}/CHATTERS_fola_ff_B_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .012 if src in ("flyer", "ad") else (.015 if src in VCROP or src == "split" else .035)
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
print(f"B_showcase: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
