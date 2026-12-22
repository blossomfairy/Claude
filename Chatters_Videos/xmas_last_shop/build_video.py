"""Last-stop holiday shopping reel (2026-12-13): "Last stop on your list? Make it Chatters."
All footage = Adobe Stock *free* videos, licensed 2026-12-13, isGenTech=false (real camera footage, no AI).
Stock people are models: never captioned as our clients/stylists. Natural look: full-bleed crops, straight cuts on the
92 BPM pulse, one slow push per shot, house serif/script type, no pills/boxes/flashes.
Shots 4-9 + CTA = REAL Chatters Lawson Heights footage (hiring reel, Afia, Marina, Asma, Rose reels); stock only for the mall-shopping intro. Shot 10 = chatters.ca/flyer "Wrapped in Beauty" panel. No flash sale (user). Raw 4K files live outside the repo (scratchpad/xmas/raw); see PROVENANCE.json for IDs."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("RAW", "/tmp/claude-0/-home-user-Claude/331784e4-00c9-5709-96bf-2bb24b1e2d84/scratchpad/xmas/raw")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92  # one beat
GRADE = "eq=contrast=1.06:saturation=1.05:gamma=1.02,colorbalance=rs=0.02:bs=-0.02"
# (beat_start, beat_end, stock id, src t0, crop centre x as fraction (None = already vertical))
SEG = [
    (0, 4, "308853494", 1.0, .40),     # stock: shopper with bags + phone, snowmen display
    (4, 7, "399372360", 2.5, .52),     # stock: family on the mall escalator with gifts
    (7, 9, "549330107", 5.5, .42),     # stock: tying the gift bow
    (9, 11, "lawson3", 6.45, (0, .34, .66, 1.0)),    # REAL Lawson Heights styling station (hiring reel; mirror offer sign cropped out)
    (11, 13, "lawson3", 13.55, (.35, .33, 1.0, .98)),  # REAL empty chair waiting (handle watermark left of crop)
    (13, 15, "lawson", 3.65, (0, .35, .65, 1.0)),    # REAL Afia's rinse at the bowl (hands + curls)
    (15, 17, "lawson3", 4.1, (.1, .3, .8, 1.0)),     # REAL red-hair blow-dry, back view (captions above crop)
    (17, 20, "lawson2", 15.3, (.35, 0, 1.0, .65)),   # REAL Marina, curl-by-curl cut, mall retail wall behind (face left of crop)
    (20, 22, "asma", 15.0, None),      # REAL Asma's finished curls, Lawson Heights stations behind (no faces 15-17 s)
    (22, 26, "rose", 0.3, None),       # REAL Rose's layered cut (4K)
    (26, 30, "flyer", 0, None),        # chatters.ca/flyer "Wrapped in Beauty" gift panel (user screenshot 2026-12-13)
    (30, 37.6, "asma", 20.0, None),    # CTA over the real salon floor (stations + bowls, no faces 20-25 s)
]
V = os.path.dirname(D)  # real Chatters Lawson Heights footage already in the repo
REAL = {"asma": f"{V}/asma_xmas_before_after/src/after_video.mp4", "rose": f"{V}/rose_layers_trend/src/after_video.mov",
        "lawson": f"{D}/src/afia_wash_blowout_ig.mp4", "lawson2": f"{D}/src/marina_curls_ig.mp4",
        "lawson3": f"{D}/src/hiring_ig.mp4"}
CTA_AT, TOTAL = 30 * B, 37.6 * B


def fade(t, a, b, f=0.25):
    if t < a or t > b:
        return 0.0
    return max(0.0, min(1.0, (t - a) / f, (b - t) / f))


def over(fr, ov, a):
    if a <= 0:
        return
    if a < 1:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(ov)


def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def title(line, script=None, y=.20):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if script else .04)), 95)
    ht.shadow_text(img, (W // 2, int(H * y)), line, ht.fit(line, ht.serif, 104, int(W * .86)), ht.TITLE_WHITE, blur=8, alpha=200)
    if script:
        ht.shadow_text(img, (W // 2, int(H * y) + 120), script, ht.script(92), ht.TITLE_WHITE, blur=7, alpha=200)
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .58, H * .93, 130)
    for txt, y, f in [("Book your holiday hair", .665, ht.fit("Book your holiday hair", ht.serif, 92, int(W * .84))),
                      ("chatters.ca  ·  306-931-3010", .72, ht.sans(48, "Bold")),
                      ("Hair care gifts in store, too", .758, ht.sans(42, "SemiBold")),
                      ("Lawson Heights Mall, Saskatoon", .792, ht.sans(40, "SemiBold"))]:
        ht.shadow_text(img, (W // 2, int(H * y)), txt, f, ht.TITLE_WHITE, blur=8, alpha=200)
    lg = ht.logo("white", 0.38)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .865) - lg.height // 2))
    return img


O = [(0.15, 4 * B - .05, title("Last stop on your list?")),
     (9 * B + .1, 13 * B - .05, title("Make it Chatters.", "inside Lawson Heights Mall")),
     (22 * B + .15, 26 * B - .05, title("Holiday hair, done.")),
     (CTA_AT + .25, TOTAL + 1, cta())]


def flyer_frame():
    """Chatters' own flyer panel extended to 9:16 with its own (red) edge colours."""
    im = Image.open(f"{D}/src_flyer_WrappedInBeauty.jpg").convert("RGB")
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    top = im.crop((0, 0, W, 4)).resize((1, 1), Image.BOX).getpixel((0, 0))
    bot = im.crop((0, im.height - 4, W, im.height)).resize((1, 1), Image.BOX).getpixel((0, 0))
    bg = Image.new("RGB", (W, H))
    y0 = (H - im.height) // 2 - 60
    for y in range(H):
        k = min(1, max(0, (y - y0) / im.height))
        bg.paste(tuple(int(top[c] + (bot[c] - top[c]) * k) for c in range(3)), (0, y, W, y + 1))
    m = Image.new("L", im.size, 255)
    d = ImageDraw.Draw(m)
    for i in range(40):
        a = int(255 * i / 40)
        d.line((0, i, W, i), fill=a)
        d.line((0, im.height - 1 - i, W, im.height - 1 - i), fill=a)
    bg.paste(im, (0, y0), m)
    return bg


def frames(sid, t0, n, cx):
    if sid == "flyer":
        f = flyer_frame()
        for _ in range(n):
            yield f
        return
    src = REAL.get(sid, f"{RAW}/AS_{sid}.mov")
    if isinstance(cx, tuple):  # (x0, y0, x1, y1) fractions of a 720x1280 source
        x0, y0, x1, y1 = cx
        vf = f"crop=iw*{x1 - x0}:ih*{y1 - y0}:iw*{x0}:ih*{y0},scale={W}:{H}:flags=lanczos"
    elif cx is None:
        vf = f"scale={W}:{H}"
    else:
        vf = f"crop=ih*9/16:ih:(iw*{cx})-(ih*9/16)/2:0,scale={W}:{H}:flags=lanczos"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", src, "-frames:v", str(n),
                          "-vf", f"fps={FPS},{vf},{GRADE}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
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


out = f"{D}/CHATTERS_xmas_last_stop_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, sid, t0, cx in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    for i, img in enumerate(frames(sid, t0, f1 - f0, cx)):
        p = i / max(1, f1 - f0 - 1)
        fr = push(img, 1.0 + 0.022 * p * p * (3 - 2 * p)).convert("RGBA")
        tt = (f0 + i) / FPS
        for oa, ob, im in O:
            over(fr, im, fade(tt, oa, ob, .3))
        ff.stdin.write(fr.convert("RGB").tobytes())
        total += 1
ff.stdin.close()
ff.wait()
print(f"xmas_last_stop: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
