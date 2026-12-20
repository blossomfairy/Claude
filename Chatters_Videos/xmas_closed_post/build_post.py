"""Merry Christmas / closed Dec 25 post: feed 1080x1350 + story 1080x1920. Background: Adobe Stock 303728641
(free, isGenTech=false; red bauble on snowy spruce, no people). House serif + script with feathered scrim, house logo."""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("STOCK_DIR", "/tmp/claude-0/s/092276988535/scratchpad/xmas_closed/raw")
sys.path.insert(0, os.path.expanduser(
    "~/.claude/plugins/synced/aaa4054b-393e-49a4-a4aa-cf26603f340c_09a11075-96da-4ac6-a038-39dc0a7b9638/"
    "chatters-house-style/skills/chatters-house-style/scripts"))
import house_titles as ht  # noqa: E402

SRC = Image.open(f"{RAW}/AdobeStock_303728641.jpg").convert("RGB")


def scrim(img, y0, y1, a):
    W, H = img.size
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * .0, y0, W * 1.0, y1), fill=a)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(sh)


def txt(img, y, s, f):
    ht.shadow_text(img, (img.width // 2, int(img.height * y)), s, f, ht.TITLE_WHITE, blur=8, alpha=200)


def build(W, H, name, ty, by):
    sw, sh = SRC.size
    cw = round(sh * W / H)
    x0 = min(sw - cw, max(0, round(sw * .47 - cw / 2)))  # bauble centred
    img = SRC.crop((x0, 0, x0 + cw, sh)).resize((W, H), Image.LANCZOS).convert("RGBA")
    scrim(img, H * (ty - .09), H * (ty + .10), 150)
    txt(img, ty, "Merry Christmas", ht.fit("Merry Christmas", ht.serif, 128, int(W * .86)))
    txt(img, ty + .062 * 1920 / H * .75, "from all of us at Chatters Lawson Heights",
        ht.fit("from all of us at Chatters Lawson Heights", ht.script, 76, int(W * .86)))
    scrim(img, H * (by - .08), H * (by + .17), 165)
    txt(img, by, "We're closed Friday, December 25", ht.fit("We're closed Friday, December 25", ht.sans, 50, int(W * .84)))
    k = 1920 / H * .8
    txt(img, by + .040 * k, "Open Saturday, December 26 · 10 am – 6 pm",
        ht.fit("Open Saturday, December 26 · 10 am – 6 pm", lambda z: ht.sans(z, "SemiBold"), 42, int(W * .84)))
    txt(img, by + .075 * k, "Lawson Heights Mall, Saskatoon", ht.sans(34, "SemiBold"))
    lg = ht.logo("white", 0.30)
    img.alpha_composite(lg, ((W - lg.width) // 2, int(H * (by + .125 * k)) - lg.height // 2))
    img.convert("RGB").save(f"{D}/{name}", quality=94)


build(1080, 1350, "CHATTERS_merry_christmas_closed_feed.jpg", .17, .74)
build(1080, 1920, "CHATTERS_merry_christmas_closed_story.jpg", .22, .70)
print("ok")
