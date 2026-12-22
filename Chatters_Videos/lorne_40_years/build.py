"""Lorne 40-years-in-hair celebration post (2026-12-08). '40 years' comes from the user (not on chatters.ca);
title 'Elite Stylist' from the booking roster. Feed 1080x1350 + story 1080x1920, house type, white logo."""
import os, sys
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/scripts"))
import house_titles as ht
P = Image.open(f"{D}/portrait.jpg").convert("RGB")
LOGO = Image.open(os.path.expanduser("~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style/assets/logo_white.png")).convert("RGBA")
GOLD = (222, 190, 120)

def shadow(img, xy, s, f, fill, a=200):
    t = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(t).text((xy[0], xy[1] + 4), s, font=f, fill=(0, 0, 0, a), anchor="ms")
    img.alpha_composite(t.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill + (255,), anchor="ms")

def make(W, H, photo_w, top, y0):
    bg = ImageEnhance.Brightness(P.resize((W, int(W * P.height / P.width)), Image.LANCZOS)
                                 .crop((0, 0, W, H) if W * P.height / P.width >= H else None)
                                 if False else P.resize((W, H), Image.LANCZOS)).enhance(0.35)
    bg = bg.filter(ImageFilter.GaussianBlur(30)).convert("RGBA")
    ph = P.resize((photo_w, int(photo_w * P.height / P.width)), Image.LANCZOS)
    x = (W - photo_w) // 2
    d = ImageDraw.Draw(bg)
    d.rectangle((x - 6, top - 6, x + photo_w + 5, top + ph.height + 5), fill=GOLD)
    bg.paste(ph, (x, top))
    y = top + ph.height + y0
    shadow(bg, (W // 2, y), "Happy", ht.script(120), (255, 255, 255))
    shadow(bg, (W // 2, y + 150), "40 Years", ht.serif(150), GOLD)
    shadow(bg, (W // 2, y + 225), "BEHIND THE CHAIR", ht.sans(44, "Bold"), (255, 255, 255))
    shadow(bg, (W // 2, y + 320), "Congratulations, Lorne!", ht.serif(72), (255, 255, 255))
    shadow(bg, (W // 2, y + 380), "Elite Stylist  ·  Chatters Lawson Heights", ht.sans(36, "Bold"), (255, 255, 255))
    lg = LOGO.resize((int(W * .34), int(W * .34 * LOGO.height / LOGO.width)), Image.LANCZOS)
    bg.alpha_composite(lg, ((W - lg.width) // 2, H - lg.height - int(H * .035)))
    return bg.convert("RGB")

make(1080, 1350, 440, 50, 125).save(f"{D}/LORNE_40_years_feed_1080x1350.jpg", quality=95)
make(1080, 1920, 660, 190, 150).save(f"{D}/LORNE_40_years_story_1080x1920.jpg", quality=95)
print("ok")
