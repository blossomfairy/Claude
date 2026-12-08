"""Lorne 40 years — festive options (user: 'they don't look celebrating'). Flat paper confetti / bunting in the
Chatters palette (aqua A9DBDB, teal 00838D) + warm party colours, real photo, house fonts. No glow/gold/blur.
D confetti on cream · E bunting garland · F aqua party."""
import math, os, random, sys
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
A_ = os.path.expanduser("~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style")
sys.path.insert(0, A_ + "/scripts")
import house_titles as ht
P = Image.open(f"{D}/portrait.jpg").convert("RGB")
LB = Image.open(A_ + "/assets/logo_black.png").convert("RGBA")
W, H = 1080, 1350
CREAM, INK, BROWN, AQUA, TEAL = (240, 235, 226), (40, 34, 24), (73, 56, 54), (169, 219, 219), (0, 131, 141)
PARTY = [TEAL, AQUA, (240, 120, 140), (250, 196, 70), (255, 255, 255), (120, 90, 200)]

def fit(img, w, h):
    s = max(w / img.width, h / img.height)
    r = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    x = (r.width - w) // 2
    return r.crop((x, 0, x + w, h))

def confetti(img, n, seed, box=None, avoid=None):
    rnd = random.Random(seed)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for _ in range(n):
        x, y = rnd.randint(0, W), rnd.randint(0, H)
        if avoid and avoid[0] < x < avoid[2] and avoid[1] < y < avoid[3]:
            continue
        c = rnd.choice(PARTY)
        p = Image.new("RGBA", (60, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
        k = rnd.random()
        if k < .55:
            w_, h_ = rnd.randint(10, 18), rnd.randint(24, 38); d.rectangle((30 - w_ // 2, 30 - h_ // 2, 30 + w_ // 2, 30 + h_ // 2), fill=c + (255,))
        elif k < .85:
            r = rnd.randint(6, 11); d.ellipse((30 - r, 30 - r, 30 + r, 30 + r), fill=c + (255,))
        else:
            d.arc((14, 14, 46, 46), rnd.randint(0, 90), rnd.randint(180, 300), fill=c + (255,), width=6)
        p = p.rotate(rnd.uniform(0, 360), resample=Image.BICUBIC)
        lay.alpha_composite(p, (x - 30, y - 30))
    img.alpha_composite(lay)

def logo(w):
    return LB.resize((w, int(w * LB.height / LB.width)), Image.LANCZOS)

def prnt(w, h, cap=None):
    pr = Image.new("RGBA", (w + 36, h + (96 if cap else 36)), (255, 255, 255, 255))
    pr.paste(fit(P, w, h), (18, 18))
    if cap:
        ImageDraw.Draw(pr).text(((w + 36) // 2, h + 78), cap, font=ht.script(58), fill=BROWN + (255,), anchor="ms")
    return pr

# D: confetti on cream
img = Image.new("RGBA", (W, H), CREAM + (255,))
confetti(img, 160, 4, avoid=(150, 60, 930, 330))
d = ImageDraw.Draw(img)
d.text((W // 2, 150), "Cheers to", font=ht.script(110), fill=BROWN, anchor="ms")
d.text((W // 2, 290), "40 years!", font=ht.serif(170), fill=INK, anchor="ms")
pr = prnt(560, 650, "Lorne").rotate(-2.5, resample=Image.BICUBIC, expand=True)
img.alpha_composite(pr, ((W - pr.width) // 2, 345))
d.text((W // 2, 1210), "40 years behind the chair  ·  Elite Stylist", font=ht.sans(34, "SemiBold"), fill=INK, anchor="ms")
lg = logo(250); img.alpha_composite(lg, (W // 2 - 125, 1250))
img.convert("RGB").save(f"{D}/options/LORNE_40_D_confetti.jpg", quality=95)

# E: bunting garland
img = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(img)
for row, (y0, sag, off) in enumerate([(40, 70, 0), (10, 90, 45)]):
    pts = [(x, y0 + sag * math.sin(math.pi * x / W)) for x in range(-20, W + 40, 2)]
    d.line(pts, fill=(120, 110, 100), width=3)
    for i, x in enumerate(range(-30 + off, W + 30, 90)):
        y = y0 + sag * math.sin(math.pi * max(0, min(W, x)) / W)
        c = PARTY[(i + row * 2) % len(PARTY)]
        d.polygon([(x, y), (x + 70, y + 4), (x + 35, y + 85)], fill=c)
d.text((W // 2, 300), "Happy 40th", font=ht.serif(150), fill=INK, anchor="ms")
d.text((W // 2, 385), "hair-styling anniversary", font=ht.script(84), fill=BROWN, anchor="ms")
img.alpha_composite(prnt(600, 620), ((W - 636) // 2, 430))
d.text((W // 2, 1150), "Congratulations, Lorne!", font=ht.serif(66), fill=INK, anchor="ms")
lg = logo(250); img.alpha_composite(lg, (W // 2 - 125, 1220))
img.convert("RGB").save(f"{D}/options/LORNE_40_E_bunting.jpg", quality=95)

# F: aqua party
img = Image.new("RGBA", (W, H), AQUA + (255,))
confetti(img, 130, 9, avoid=(100, 40, 980, 300))
d = ImageDraw.Draw(img)
d.text((W // 2, 250), "40", font=ht.serif(300), fill=(255, 255, 255), anchor="ms")
d.text((W // 2, 330), "years behind the chair", font=ht.sans(50, "Bold"), fill=INK, anchor="ms")
pr = prnt(520, 600).rotate(2, resample=Image.BICUBIC, expand=True)
img.alpha_composite(pr, ((W - pr.width) // 2, 370))
d.text((W // 2, 1110), "Happy anniversary, Lorne!", font=ht.script(96), fill=INK, anchor="ms")
lg = logo(250); img.alpha_composite(lg, (W // 2 - 125, 1220))
img.convert("RGB").save(f"{D}/options/LORNE_40_F_aqua_party.jpg", quality=95)
print("ok")
