"""Lorne 40 years — 3 more feed options (1080x1350), all plain, no frames/glow/gold:
A 'band': full-bleed photo + solid black band with white type (like Chatters' end card)
B 'print': a white-bordered photo print, slightly tilted, on the cream wall, with a script note
C 'split': studio-grey left column with stacked type, photo on the right half"""
import os, sys
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
A_ = os.path.expanduser("~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style")
sys.path.insert(0, A_ + "/scripts")
import house_titles as ht
P = Image.open(f"{D}/portrait.jpg").convert("RGB")
LB = Image.open(A_ + "/assets/logo_black.png").convert("RGBA")
LW = Image.open(A_ + "/assets/logo_white.png").convert("RGBA")
W, H = 1080, 1350
CREAM, INK, BROWN, GREY = (236, 230, 220), (54, 45, 28), (73, 56, 54), (212, 219, 215)

def fit(img, w, h):
    s = max(w / img.width, h / img.height)
    r = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    x = (r.width - w) // 2
    return r.crop((x, 0, x + w, h))

def logo(src, w):
    return src.resize((w, int(w * src.height / src.width)), Image.LANCZOS)

# A band
img = Image.new("RGB", (W, H), (0, 0, 0)); img.paste(fit(P, W, 960), (0, 0)); d = ImageDraw.Draw(img)
d.text((W // 2, 1060), "40 years behind the chair", font=ht.serif(78), fill=(255, 255, 255), anchor="ms")
d.text((W // 2, 1135), "Congratulations, Lorne", font=ht.script(84), fill=(255, 255, 255), anchor="ms")
lg = logo(LW, 300); img.paste(lg, (W // 2 - 150, 1200), lg)
img.save(f"{D}/options/LORNE_40_A_band.jpg", quality=95)

# B print
img = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(img)
d.text((W // 2, 170), "40 years", font=ht.serif(150), fill=INK, anchor="ms")
d.text((W // 2, 250), "behind the chair", font=ht.sans(46, "SemiBold"), fill=INK, anchor="ms")
ph = fit(P, 620, 720); pr = Image.new("RGB", (660, 840), (255, 255, 255)); pr.paste(ph, (20, 20))
ImageDraw.Draw(pr).text((330, 805), "Lorne", font=ht.script(64), fill=BROWN, anchor="ms")
sh = Image.new("RGBA", (680, 860), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((10, 10, 670, 850), fill=(0, 0, 0, 45))
pr = pr.convert("RGBA"); sh.alpha_composite(pr, (0, 0)); sh = sh.rotate(-3, resample=Image.BICUBIC, expand=True)
img.paste(sh, ((W - sh.width) // 2, 300), sh)
lg = logo(LB, 260); img.paste(lg, (W // 2 - 130, H - 120), lg)
img.save(f"{D}/options/LORNE_40_B_print.jpg", quality=95)

# C split
img = Image.new("RGB", (W, H), GREY); img.paste(fit(P, 560, H), (520, 0)); d = ImageDraw.Draw(img)
x = 60
d.text((x, 330), "40", font=ht.serif(260), fill=INK, anchor="ls")
d.text((x, 420), "years", font=ht.serif(96), fill=INK, anchor="ls")
d.text((x, 480), "behind the chair", font=ht.sans(40, "SemiBold"), fill=INK, anchor="ls")
d.text((x, 640), "Congratulations,", font=ht.script(70), fill=BROWN, anchor="ls")
d.text((x, 720), "Lorne", font=ht.serif(88), fill=INK, anchor="ls")
d.text((x, 775), "Elite Stylist", font=ht.sans(34, "SemiBold"), fill=INK, anchor="ls")
lg = logo(LB, 300); img.paste(lg, (x, H - 140), lg)
img.save(f"{D}/options/LORNE_40_C_split.jpg", quality=95)
print("ok")
