"""Last-stop holiday shopping reel (2026-12-13): "Last stop on your list? Make it Chatters."
All footage = Adobe Stock *free* videos, licensed 2026-12-13, isGenTech=false (real camera footage, no AI).
Stock people are models: never captioned as our clients/stylists. Natural look: full-bleed crops, straight cuts on the
92 BPM pulse, one slow push per shot, house serif/script type, no pills/boxes/flashes.
Raw 4K files live outside the repo (scratchpad/xmas/raw); see PROVENANCE.json for IDs."""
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
    (0, 4, "308853494", 1.0, .40),     # shopper with bags + phone, snowmen display
    (4, 7, "399372360", 2.5, .52),     # family on the mall escalator with gifts
    (7, 10, "495136830", 9.5, .31),    # walking out of a store with bags
    (10, 13, "549330107", 5.5, .42),   # tying the gift bow
    (13, 17, "1645079552", 2.0, None),  # salon floor, wide
    (17, 20, "756000172", 1.5, None),   # blow-dry, round brush
    (20, 23, "707204899", 0.5, None),   # blow-dry, back view
    (23, 26, "367512148", 4.0, .50),    # the hair moment
    (26, 30, "367512148", 7.2, .50),
    (30, 37.6, "1645079552", 14.0, None),  # CTA over the salon
]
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
     (13 * B + .1, 17 * B - .05, title("Make it Chatters.", "inside Lawson Heights Mall")),
     (23 * B + .15, 30 * B - .05, title("Holiday hair, done.")),
     (CTA_AT + .25, TOTAL + 1, cta())]


def frames(sid, t0, n, cx):
    src = f"{RAW}/AS_{sid}.mov"
    if cx is None:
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
