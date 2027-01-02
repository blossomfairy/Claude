"""Version C, "Last-minute gift": Friends & Family (25% off* select hair care, ends Sunday Dec 20, 2026) as gift tags,
interleaved with Fola's work tagged with the holiday moments you'd book her for. Gift tags = retail for them; occasion tags =
Fola's work for you (the 25% is never tied to her services). Real Chatters footage: Fola's IG clips/photos (hair from behind,
burned text/icons cropped), Fola's approved portrait, Chatters' F&F flyer, official ad stills. Stock (authentic, free, no faces):
gift bow (Adobe 549330107), decorated tree bokeh (Adobe 851694771). Cuts on the Jingle Bells half-note pulse (92 BPM).
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
CV = os.path.normpath(f"{D}/../..")
SALE = f"{CV}/asma_flash_sale/src"
FOLA = f"{CV}/stylist_highlight/fola/src"
RAW = os.environ.get("STOCK_DIR", "/tmp/claude-0/s/092276988535/scratchpad/fola_C/raw")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
GRADE = "eq=contrast=1.05:saturation=1.03:gamma=1.01"
# video sources: file, crop filter (removes burned text / IG icons / handles; 9:16)
VIDS = {
    "bow": (f"{RAW}/AdobeStock_549330107.mov", "crop=1216:2160:1150:0,"),
    "tree": (f"{RAW}/AdobeStock_851694771.mov", ""),
    "waves": (f"{FOLA}/fola_ig_waves.mp4", "crop=547:973:43:128,"),   # x .06-.82, y .10-.86
    "cut": (f"{FOLA}/fola_ig_short_cut.mp4", "crop=506:900:107:0,"),  # back view, clean window 0.6-4.6
}
# (beat_start, beat_end, source, t0)
SEG = [
    (0, 4, "bow", 9.5),       # hook: hands finish a gift bow
    (4, 6, "ad", 5.2),        # gift tag: Redken, 25% badge
    (6, 8, "waves", 1.0),     # Fola: soft dimensional waves
    (8, 10, "ad", 6.3),       # gift tag
    (10, 12, "cut", 1.0),     # Fola: silver pixie, back
    (12, 14, "ad", 7.4),      # gift tag
    (14, 16, "c4_after", 0),  # Fola: boho braids
    (16, 19, "portrait", 0),  # Fola herself: "Book Fola"
    (19, 21, "c1_after", 0),
    (21, 23, "c3_after", 0),
    (23, 26, "tree", 9.0),    # "Keep the look"
    (26, 30, "flyer", 0),     # Chatters' own F&F flyer
    (30, 38, "waves", 2.6),   # CTA lands on the C resolution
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


def sans(w):
    return lambda s: ht.sans(s, w)


def title(line, sub=None, sub_script=True, y=.20, size=116):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .05)), 140)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        f = ht.fit(sub, ht.script, 88, int(W * .84)) if sub_script else ht.fit(sub, sans("SemiBold"), 46, int(W * .84))
        txt(img, y + (.063 if sub_script else .052), sub, f)
    return img


def tag(s, small=None, y=.74):
    """Gift tag: small sans 'TO' line over a script name, low in frame (ad badge sits top-left)."""
    img = ht.canvas()
    scrim(img, H * (y - .08), H * (y + .06), 170)
    if small:
        txt(img, y - .045, small, ht.sans(40, "SemiBold"))
    txt(img, y + .005, s, ht.fit(s, ht.script, 116, int(W * .84)))
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .40, H * .96, 150)
    rows = [("Last day: Sunday", .47, ht.fit("Last day: Sunday", ht.serif, 112, int(W * .84))),
            ("Friends & Family: 25% off* select hair care, in store & online", .52,
             ht.fit("Friends & Family: 25% off* select hair care, in store & online", sans("SemiBold"), 42, int(W * .84))),
            ("and book Fola for holiday hair", .575, ht.fit("and book Fola for holiday hair", ht.script, 86, int(W * .8))),
            ("Book Fola  ·  chatters.ca  ·  306-931-3010", .633,
             ht.fit("Book Fola  ·  chatters.ca  ·  306-931-3010", sans("Bold"), 48, int(W * .84))),
            ("Lawson Heights Mall, Saskatoon", .67, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.32)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .718) - lg.height // 2))
    txt(img, .765, "*Exclusions apply. Select brands, see chatters.ca.", ht.sans(30, "SemiBold"))
    return img


# (start, end, overlay, fade-in?)
O = [(0.0, 4 * B - .05, title("Last-minute gift?", "Sunday is the last day", y=.22), False),
     (4 * B + .08, 6 * B - .05, tag("the host", "TO"), True),
     (6 * B + .08, 8 * B - .05, tag("holiday-photo hair", "AND FOR YOU"), True),
     (8 * B + .08, 10 * B - .05, tag("your bestie", "TO"), True),
     (10 * B + .08, 12 * B - .05, tag("family-dinner hair", "FOR YOU"), True),
     (12 * B + .08, 14 * B - .05, tag("your Secret Santa", "TO"), True),
     (14 * B + .08, 16 * B - .05, tag("New Year's Eve hair", "FOR YOU"), True),
     (16 * B + .1, 19 * B - .05, title("Book Fola", "for your holiday hair", y=.68), True),
     (19 * B + .1, 23 * B - .05, title("Hair by Fola", "Senior Stylist, Chatters Lawson Heights", sub_script=False, y=.66), True),
     (23 * B + .1, 26 * B - .05, title("Keep the look", "25% off* select hair care to take home", sub_script=False), True),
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
    path = f"{SALE}/flyer_friends_family.jpg" if name == "flyer" else f"{FOLA}/{name}.jpg"
    im = Image.open(path).convert("RGB")
    w, h = im.size
    cw = min(w, round(h * 9 / 16))
    x0 = min(w - cw, round(w * .275)) if name == "flyer" else (w - cw) // 2  # flyer: keep the whole jumbo-bottles badge
    if name == "portrait":
        x0 = round(w * .20)  # Fola sits left of centre
    im = im.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(2, 40, 2)) if w < 1000 or name == "portrait" else im


def ad_still(t0):
    """Clean static frame of the ad's product card: crop x 52-404, y 32-656 (no FB icons, no banner), 9:16 upscale."""
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", f"{SALE}/chatters_ff_ad_screenrec.mov", "-frames:v", "1",
                        "-vf", "crop=352:624:52:32", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (352, 624), b).resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(2, 60, 2))


def frames(src, t0, n):
    if src not in VIDS:
        f = ad_still(t0) if src == "ad" else photo(src)
        for _ in range(n):
            yield f
        return
    inp, vf = VIDS[src]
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


out = f"{D}/CHATTERS_fola_ff_C_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .012 if src == "flyer" else (.03 if src in VIDS or src == "ad" else .035)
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
print(f"fola_ff_C: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
