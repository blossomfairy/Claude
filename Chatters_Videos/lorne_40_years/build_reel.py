"""Lorne 40 years party reel (user picked 'Party reel', 2026-12-08). 18 s, 1080x1920, 30 fps.
Confetti bursts (physics), 1->40 count-up, montage of Lorne's real work ('40 years of curls, cuts & perms'),
portrait + 'Congratulations, Lorne!', end card. Flat paper confetti in Chatters aqua/teal + party colours."""
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw

D = os.path.dirname(os.path.abspath(__file__))
V = os.path.dirname(D)
A_ = os.path.expanduser("~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style")
sys.path.insert(0, A_ + "/scripts")
import house_titles as ht  # noqa: E402

W, H, FPS, TOTAL = 1080, 1920, 30, 18.0
AQUA, TEAL, INK, CREAM = (169, 219, 219), (0, 131, 141), (40, 34, 24), (240, 235, 226)
PARTY = [TEAL, (255, 255, 255), (240, 110, 140), (250, 196, 70), (120, 90, 200), (60, 180, 120)]
L1, L2 = f"{V}/stylist_highlight/lorne/src", f"{V}/lorne_perm_trend/src"
WORK = [f"{L2}/after1.jpg", f"{L1}/after5.jpg", f"{L1}/c2_after.jpg", f"{L2}/wrap1.jpg", f"{L1}/c3_after.jpg",
        f"{L1}/after1.jpg", f"{L1}/c4_after2.jpg", f"{L2}/after3.jpg"]
WORK = [Image.open(p).convert("RGB") for p in WORK]
PORT = Image.open(f"{D}/portrait.jpg").convert("RGB")
LOGO = Image.open(A_ + "/assets/logo_white.png").convert("RGBA")


def fit(img, w, h, z=1.0):
    s = max(w / img.width, h / img.height) * z
    r = img.resize((int(img.width * s) + 2, int(img.height * s) + 2), Image.LANCZOS)
    x, y = (r.width - w) // 2, int((r.height - h) * 0.4)
    return r.crop((x, y, x + w, y + h))


# confetti sprites + particles
rnd = random.Random(40)
SPR = []
for k in range(36):
    p = Image.new("RGBA", (50, 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    c = PARTY[k % len(PARTY)] + (255,)
    if k % 3 == 0:
        d.ellipse((17, 17, 33, 33), fill=c)
    else:
        d.rectangle((19, 10, 31, 40), fill=c)
    SPR.append(p)


def burst(t0, n, seed):
    r = random.Random(seed)
    out = []
    for i in range(n):
        left = i % 2 == 0
        x0 = -20 if left else W + 20
        ang = math.radians(r.uniform(55, 80))
        v = r.uniform(3200, 4400)
        out.append(dict(t0=t0 + r.uniform(0, .08), x0=x0, y0=H * .95, vx=(1 if left else -1) * v * math.cos(ang),
                        vy=-v * math.sin(ang), s=r.randrange(len(SPR)), rot=r.uniform(0, 360), spin=r.uniform(-500, 500),
                        fl=r.uniform(2, 5), ph=r.uniform(0, 6)))
    return out


def rain(t0, t1, n, seed):
    r = random.Random(seed)
    return [dict(t0=r.uniform(t0, t1), x0=r.uniform(0, W), y0=-40, vx=0, vy=r.uniform(150, 260), s=r.randrange(len(SPR)),
                 rot=r.uniform(0, 360), spin=r.uniform(-300, 300), fl=r.uniform(2, 4), ph=r.uniform(0, 6), rain=True)
            for _ in range(n)]


PARTS = burst(0.05, 260, 1) + burst(11.5, 220, 2) + rain(0.8, 17.5, 220, 3)


def draw_confetti(fr, t):
    for p in PARTS:
        dt = t - p["t0"]
        if dt < 0:
            continue
        if p.get("rain"):
            x = p["x0"] + 40 * math.sin(p["fl"] * dt + p["ph"])
            y = p["y0"] + p["vy"] * dt
        else:  # drag + gravity, then flutter
            k = 1.5
            x = p["x0"] + p["vx"] / k * (1 - math.exp(-k * dt)) + 30 * math.sin(p["fl"] * dt + p["ph"])
            g = 900
            y = p["y0"] + g / k * dt + (p["vy"] - g / k) / k * (1 - math.exp(-k * dt))
        if y > H + 60 or x < -60 or x > W + 60:
            continue
        sp = SPR[p["s"]].rotate(p["rot"] + p["spin"] * dt, resample=Image.BICUBIC)
        sq = abs(math.cos(p["fl"] * 1.7 * dt + p["ph"]))  # paper flip
        sp = sp.resize((50, max(4, int(50 * sq))))
        fr.alpha_composite(sp, (int(x) - 25, int(y) - sp.height // 2))


def shadow(img, xy, s, f, fill=(255, 255, 255), a=170, anchor="ms"):
    ht.shadow_text(img, xy, s, f, fill, anchor=anchor, blur=7, alpha=a)


def scale_in(t, a, dur=.35):
    p = min(1, max(0, (t - a) / dur))
    return 1 + 0.25 * math.sin(p * math.pi) * (1 - p) if p < 1 else 1.0, p


def print_card(w, h, img, z):
    pr = Image.new("RGBA", (w + 30, h + 30), (255, 255, 255, 255))
    pr.paste(fit(img, w, h, z), (15, 15))
    return pr


out = f"{D}/CHATTERS_LORNE_40_years_reel_SILENT.mp4"
ff = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", "-an", out],
    stdin=subprocess.PIPE)
big = ht.serif(560)
for n in range(int(TOTAL * FPS)):
    t = n / FPS
    if t < 4.0:  # count-up + portrait reveal on aqua
        fr = Image.new("RGBA", (W, H), AQUA + (255,))
        num = min(40, max(1, int(1 + 39 * min(1, t / 1.6) ** 0.6)))
        sc = 1.0 + (0.18 * math.exp(-(t - 1.6) * 6) if t >= 1.6 else 0)
        f = ht.serif(int(560 * sc))
        shadow(fr, (W // 2, int(H * .40)), str(num), f, a=90)
        shadow(fr, (W // 2, int(H * .48)), "YEARS BEHIND THE CHAIR", ht.sans(58, "Bold"), INK + (), a=0)
        if t > 1.9:
            p = min(1, (t - 1.9) / .5)
            e = 1 - (1 - p) ** 3
            pr = print_card(430, 500, PORT, 1.0).rotate(-3, resample=Image.BICUBIC, expand=True)
            fr.alpha_composite(pr, ((W - pr.width) // 2, int(H * .52 + (1 - e) * 700)))
        if t > 2.6:
            shadow(fr, (W // 2, int(H * .88)), "Happy anniversary, Lorne!", ht.script(104), INK, a=0)
    elif t < 11.5:  # work montage, ~0.94 s each
        i = min(len(WORK) - 1, int((t - 4.0) / (7.5 / len(WORK))))
        p = ((t - 4.0) % (7.5 / len(WORK))) / (7.5 / len(WORK))
        fr = fit(WORK[i], W, H, 1.0 + 0.04 * p).convert("RGBA")
        bar = Image.new("RGBA", (W, 300), (0, 0, 0, 0))
        ImageDraw.Draw(bar).rectangle((0, 0, W, 300), fill=(0, 0, 0, 110))
        fr.alpha_composite(bar, (0, 0))
        shadow(fr, (W // 2, 140), "40 years of", ht.script(96))
        shadow(fr, (W // 2, 240), "CURLS, CUTS & PERMS", ht.sans(66, "Bold"))
    elif t < 15.0:  # portrait + congrats, second burst
        fr = Image.new("RGBA", (W, H), TEAL + (255,))
        pr = print_card(640, 760, PORT, 1.0 + 0.03 * (t - 11.5) / 3.5).rotate(2, resample=Image.BICUBIC, expand=True)
        fr.alpha_composite(pr, ((W - pr.width) // 2, 330))
        shadow(fr, (W // 2, 230), "Congratulations,", ht.script(110))
        shadow(fr, (W // 2, 1300), "Lorne!", ht.serif(170))
        shadow(fr, (W // 2, 1400), "ELITE STYLIST  ·  40 YEARS BEHIND THE CHAIR", ht.sans(40, "Bold"))
    else:  # end card
        fr = Image.new("RGBA", (W, H), INK + (255,))
        shadow(fr, (W // 2, int(H * .40)), "Cheers to 40 years!", ht.serif(110))
        shadow(fr, (W // 2, int(H * .47)), "Leave Lorne a congrats below", ht.sans(50, "Bold"))
        lg = LOGO.resize((560, int(560 * LOGO.height / LOGO.width)), Image.LANCZOS)
        fr.alpha_composite(lg, ((W - lg.width) // 2, int(H * .56)))
        shadow(fr, (W // 2, int(H * .70)), "Chatters Lawson Heights", ht.sans(44, "Bold"))
    draw_confetti(fr, t)
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close()
ff.wait()
print("reel", TOTAL)
