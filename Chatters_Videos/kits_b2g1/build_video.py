"""Holiday kits "Buy 2, get 1 free" reel (offer per the salon, 2026-12-20; not published on chatters.ca, so fine print
is "*Ask in salon for details." with no invented dates/terms). Rhythm: gift 1 -> gift 2 -> "one free*", three times.
Product packshots: chatters.ca "Holiday Kits on Sale" listings (kept out of the public repo, PACKS dir). Stock: authentic, free,
isGenTech=false, no faces, never used in earlier Chatters reels. Jingle Bells celesta, CTA on beat 30.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
S = "/tmp/claude-0/s/092276988535/scratchpad/kits"
RAW = os.environ.get("STOCK_DIR", f"{S}/raw")
PACKS = os.environ.get("PACKS_DIR", f"{S}/packs")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

W, H, FPS = 1080, 1920, 30
B = 60 / 92
INK = (34, 30, 28)
GRADE = "eq=contrast=1.04:saturation=1.02:gamma=1.01"
VIDS = {
    "stack": (f"{RAW}/AdobeStock_239499391.mov", "crop=608:1080:656:0,"),   # gold/silver boxes filling a table, top-down
    "bow": (f"{RAW}/AdobeStock_309063120.mov", "crop=608:1080:780:0,"),     # white satin bow, slow slide
    "sack": (f"{RAW}/AdobeStock_545822379.mov", "crop=608:1080:720:0,"),    # sack of presents, string lights
    "table": (f"{RAW}/AdobeStock_464285153.mov", "crop=608:1080:180:0,"),   # presents on a table, tree bokeh
}
SEG = [  # (beat_start, beat_end, source, t0)
    (0, 4, "stack", 4.6),
    (4, 6, "pack1", 0), (6, 8, "pack2", 0), (8, 11, "pack3", 0),
    (11, 13, "bow", 3.4),
    (13, 15, "pack4", 0), (15, 17, "pack5", 0), (17, 20, "pack6", 0),
    (20, 22, "sack", 3.5),
    (22, 24, "pack7", 0), (24, 26, "pack8", 0), (26, 30, "pack9", 0),
    (30, 38, "table", 6.0),
]
CTA_AT, TOTAL = 30 * B, 38 * B


def scrim(img, y0, y1, a=110):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .02, y0, W * .98, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f, ink=False):
    if ink:
        ht.shadow_text(img, (W // 2, int(H * y)), s, f, INK, blur=4, alpha=0)
    else:
        ht.shadow_text(img, (W // 2, int(H * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def title(line, sub=None, y=.20, size=116):
    img = ht.canvas()
    scrim(img, H * (y - .07), H * (y + (.09 if sub else .05)), 140)
    txt(img, y, line, ht.fit(line, ht.serif, size, int(W * .86)))
    if sub:
        txt(img, y + .063, sub, ht.fit(sub, ht.script, 88, int(W * .84)))
    return img


def count(word, sub):
    """Dark serif count under the packshot (white card): 'One' / 'Two' / 'One free*'."""
    img = ht.canvas()
    txt(img, .80, word, ht.fit(word, ht.serif, 150, int(W * .84)), ink=True)
    txt(img, .855, sub, ht.fit(sub, ht.script, 84, int(W * .8)), ink=True)
    return img


def cta():
    img = ht.canvas()
    scrim(img, H * .40, H * .82, 160)
    rows = [("Buy 2, get 1 free*", .48, ht.fit("Buy 2, get 1 free*", ht.serif, 120, int(W * .86))),
            ("on holiday kits", .535, ht.fit("on holiday kits", ht.script, 92, int(W * .8))),
            ("Chatters Lawson Heights  ·  306-931-3010", .605,
             ht.fit("Chatters Lawson Heights  ·  306-931-3010", ht.sans, 46, int(W * .84))),
            ("Lawson Heights Mall, Saskatoon", .642, ht.sans(40, "SemiBold"))]
    for s, y, f in rows:
        txt(img, y, s, f)
    lg = ht.logo("white", 0.32)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * .70) - lg.height // 2))
    txt(img, .75, "*Ask in salon for details.", ht.sans(32, "SemiBold"))
    return img


SUBS = {1: ("One", "for your bestie"), 2: ("Two", "for your roommate"), 3: ("One free*", "for you"),
        4: ("One", "for the host"), 5: ("Two", "for your co-worker"), 6: ("One free*", "for you"),
        7: ("One", "for the curl lover"), 8: ("Two", "for your sibling"), 9: ("One free*", "for you")}
O = [(0.0, 4 * B - .05, title("Buy 2, get 1 free*", "holiday hair kits", y=.22), False)]
for a, b, src, _ in SEG:
    if src.startswith("pack"):
        n = int(src[4:])
        O.append((a * B + .06, b * B - .05, count(*SUBS[n]), True))
O += [(11 * B + .1, 13 * B - .05, title("Their routine, wrapped", y=.22), True),
      (20 * B + .1, 22 * B - .05, title("One more for you", y=.22), True),
      (CTA_AT + .2, TOTAL + 1, cta(), True)]


def alpha(t, a, b, fin, f=.2):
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


def pack(name):
    """Official packshot on its own white, centred a little high; white card."""
    im = Image.open(f"{PACKS}/{name}.jpg").convert("RGB")
    im.thumbnail((1010, 1100), Image.LANCZOS)
    card = Image.new("RGB", (W, H), (255, 255, 255))
    card.paste(im, ((W - im.width) // 2, int(H * .42) - im.height // 2))
    return card


def frames(src, t0, n):
    if src not in VIDS:
        f = pack(src)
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


out = f"{D}/CHATTERS_kits_b2g1_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
total = 0
for a, b, src, t0 in SEG:
    f0, f1 = round(a * B * FPS), round(b * B * FPS)
    zmax = .03 if src in VIDS else .025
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
print(f"kits_b2g1: {len(SEG)} shots, {total / FPS:.2f}s, CTA at {CTA_AT:.2f}s")
