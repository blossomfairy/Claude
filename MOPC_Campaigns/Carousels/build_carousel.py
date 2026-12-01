"""MOPC 4:5 carousels (1080x1350), house style: full-bleed photo, purple gradient pills, green CTA pill.
Usage: python3 build_carousel.py STOCK_DIR OUT_DIR --font Onest.ttf --logo logo.png [--faces MODELS_DIR]
"""
import argparse, os, sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
NAVY, GREEN, WHITE, BG = (40, 64, 120), (0x99, 0xC1, 0x5C), (255, 255, 255), (0xF0, 0xF1, 0xF4)
GRAD_A, GRAD_B = (0x4B, 0x1F, 0x6C), (0x79, 0x4E, 0x9E)

# slide: (adobe_id, crop_x_centre 0-1, crop_y_centre 0-1, zoom, [(text, size, y_centre)])
CAROUSELS = {
    "satellite_checklist": [
        ("130651905", 0.50, 0.5, 1.0, [("Before you buy\na satellite dish,", 64, 300), ("check these 4 things.", 64, 470)]),
        ("199383224", 0.62, 0.5, 1.0, [("1. Is fibre on your road?", 56, 260), ("Check your address\nat mopcnetwork.ca", 48, 400)]),
        ("411418590", 0.50, 0.5, 1.0, [("2. No fibre yet?", 56, 250), ("FirstHome Wireless reaches\nhomes beyond fibre.", 48, 390)]),
        ("299937294", 0.62, 0.5, 1.0, [("3. TV and home phone too.", 52, 1010, 650)]),
        ("417197129", 0.36, 0.5, 1.0, [("4. A local team.", 56, 930, 340), ("Call 1-833-727-2256", 48, 1045, 360)]),
        ("CTA", 0, 0, 0, "Built by us. For us."),
    ],
    "wireless_beyond_fibre": [
        ("302469070", 0.50, 0.30, 1.0, [("Fibre not at your\nroad yet?", 68, 330)]),
        ("423216285", 0.50, 0.45, 1.0, [("FirstHome Wireless,", 56, 230), ("from our community-owned\ntowers.", 48, 360)]),
        ("688460737", 0.42, 0.5, 1.0, [("No data caps.", 56, 175)]),
        ("1891731394", 0.50, 0.40, 1.0, [("TV and home phone\nadd-ons too.", 52, 250, 420)]),
        ("CTA", 0, 0, 0, "FirstHome Wireless\nYou connect with your loved ones."),
    ],
}

NO_PEOPLE = {"130651905", "199383224", "411418590", "302469070", "423216285"}  # landscapes: Haar hits are false positives


def font(path, size):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    return f


def pill(img, text, fpath, size, yc, xc=W / 2):
    f = font(fpath, size)
    lines = text.split("\n")
    lh = int(size * 1.25)
    tw = max(f.getlength(l) for l in lines)
    pw, ph = int(tw + size * 1.3), lh * len(lines) + int(size * 0.75)
    x0, y0 = int(xc - pw / 2), int(yc - ph / 2)
    grad = Image.new("RGBA", (pw, ph))
    gd = ImageDraw.Draw(grad)
    for x in range(pw):
        t = x / max(pw - 1, 1)
        gd.line([(x, 0), (x, ph)], fill=tuple(int(GRAD_A[k] + (GRAD_B[k] - GRAD_A[k]) * t) for k in range(3)) + (240,))
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=int(size * 0.6), fill=255)
    img.paste(grad, (x0, y0), mask)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        d.text((xc - f.getlength(l) / 2, y0 + size * 0.36 + i * lh), l, font=f, fill=WHITE)
    return (x0, y0, x0 + pw, y0 + ph)


def crop(path, cx, cy, zoom):
    im = Image.open(path).convert("RGB")
    s = max(W / im.width, H / im.height) * zoom
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(int(cx * im.width - W / 2), 0), im.width - W)
    y = min(max(int(cy * im.height - H / 2), 0), im.height - H)
    return im.crop((x, y, x + W, y + H))


def cta(fpath, logo, tag):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    lg = Image.open(logo).convert("RGBA")
    lw = 600
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    y = 250
    img.paste(lg, ((W - lw) // 2, y), lg)
    f1, f2, f3 = font(fpath, 58), font(fpath, 62), font(fpath, 46)
    y += lg.height + 80
    for k, t in enumerate(tag.split("\n")):
        ft = f1 if k == 0 else f3
        d.text((W / 2 - ft.getlength(t) / 2, y), t, font=ft, fill=NAVY)
        y += 80
    y += 60
    t = "Check your address"
    pw, ph = int(f2.getlength(t) + 110), 126
    d.rounded_rectangle([(W - pw) / 2, y, (W + pw) / 2, y + ph], radius=63, fill=GREEN)
    d.text((W / 2 - f2.getlength(t) / 2, y + 28), t, font=f2, fill=WHITE)
    y += ph + 70
    for t in ["mopcnetwork.ca", "1-833-727-2256"]:
        d.text((W / 2 - f3.getlength(t) / 2, y), t, font=f3, fill=NAVY)
        y += 70
    return img


def faces(img, mdir):
    import cv2, numpy as np
    g = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    out = []
    for m in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml"):
        c = cv2.CascadeClassifier(os.path.join(mdir, m))
        for (x, y, w, h) in c.detectMultiScale(g, 1.1, 6, minSize=(70, 70)):
            out.append((x - w * 0.3, y - h * 0.5, x + w * 1.3, y + h * 1.4))  # hair + chin margin
    return out


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stock"); ap.add_argument("out")
    ap.add_argument("--font", required=True); ap.add_argument("--logo", required=True)
    ap.add_argument("--faces", help="dir with Haar cascades; fails the build if a pill covers a face")
    a = ap.parse_args()
    bad = 0
    for name, slides in CAROUSELS.items():
        od = os.path.join(a.out, name)
        os.makedirs(od, exist_ok=True)
        for i, (aid, cx, cy, z, caps) in enumerate(slides, 1):
            if aid == "CTA":
                img = cta(a.font, a.logo, caps)
            else:
                img = crop(os.path.join(a.stock, aid + ".jpg"), cx, cy, z)
                fb = faces(img, a.faces) if a.faces and aid not in NO_PEOPLE else []
                rgba = img.convert("RGBA")
                for c in caps:
                    t, sz, y = c[:3]
                    box = pill(rgba, t, a.font, sz, y, c[3] if len(c) > 3 else W / 2)
                    for f in fb:
                        if overlap(box, f):
                            bad += 1
                            print(f"FACE OVERLAP {name} slide {i} '{t[:20]}' pill {box} face {tuple(int(v) for v in f)}")
                    if box[1] < H * 0.08 or box[3] > H * 0.86 or box[0] < W * 0.08:
                        print(f"SAFE-ZONE WARN {name} slide {i} '{t[:20]}' {box}")
                img = rgba.convert("RGB")
                if a.faces:
                    print(name, i, aid, "faces:", [tuple(int(v) for v in f) for f in fb])
            img.save(os.path.join(od, f"{i:02d}.jpg"), quality=95, subsampling=0)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
