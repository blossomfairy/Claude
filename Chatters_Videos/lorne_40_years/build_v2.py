"""Lorne 40 years v2 (user: 'different template, less AI look'): the approved Gabby-intro template —
warm cream wall, brown script + dark serif, small sans line, black Chatters logo, the real photo bleeding to the
bottom edge. No frame, no blur, no gold, no glow."""
import os, sys
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
A = os.path.expanduser("~/.claude/skills/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/chatters-house-style")
sys.path.insert(0, A + "/scripts")
import house_titles as ht
CREAM, INK, BROWN, GREY = (236, 230, 220), (54, 45, 28), (73, 56, 54), (90, 84, 76)
P = Image.open(f"{D}/portrait.jpg").convert("RGB")
LOGO = Image.open(A + "/assets/logo_black.png").convert("RGBA")

def make(W, H, text_h):
    img = Image.new("RGB", (W, H), CREAM)
    ph_h = H - text_h
    s = W / P.width
    ph = P.resize((W, int(P.height * s)), Image.LANCZOS)
    if ph.height < ph_h:
        ph = P.resize((int(P.width * ph_h / P.height), ph_h), Image.LANCZOS)
    x0 = (ph.width - W) // 2
    img.paste(ph.crop((x0, 0, x0 + W, ph_h)), (0, text_h))
    d = ImageDraw.Draw(img)
    c = W // 2
    d.text((c, int(text_h * .22)), "Celebrating", font=ht.script(118), fill=BROWN, anchor="ms")
    d.text((c, int(text_h * .50)), "40 Years", font=ht.serif(170), fill=INK, anchor="ms")
    d.text((c, int(text_h * .62)), "behind the chair with Lorne", font=ht.sans(44, "SemiBold"), fill=INK, anchor="ms")
    lg = LOGO.resize((int(W * .30), int(W * .30 * LOGO.height / LOGO.width)), Image.LANCZOS)
    img.paste(lg, (c - lg.width // 2, int(text_h * .74)), lg)
    return img

make(1080, 1350, 560).save(f"{D}/LORNE_40_years_feed_1080x1350.jpg", quality=95)
make(1080, 1920, 700).save(f"{D}/LORNE_40_years_story_1080x1920.jpg", quality=95)
print("ok")
