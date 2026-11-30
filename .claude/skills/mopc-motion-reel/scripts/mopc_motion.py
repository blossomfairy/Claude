"""Footage-free kinetic-type reel for MOPC Network from one JSON spec (see ../SKILL.md).

  python3 mopc_motion.py spec.json [--out DIR] [--formats 9x16,16x9,1x1] [--logo PATH] [--font PATH]

Writes <out>/<output>_<fmt>.mp4 (H.264 yuv420p, AAC, 30 fps) + <output>_<fmt>_sheet.png per format.
Scene hold = max(min_hold, last item "at" + 0.45 + words * sec_per_word); items with "fine": true
are not counted. Item kinds: pop (scale-in headline), rise (slide-up line), pill (slide-in label).
Positions: "y" = 0..1 inside the format's safe band (9:16 = 250 px top / 400 px bottom).
Colours: navy #284078, green #99C15C (CTA only), purple #794E9E, white, light #F0F1F4.
Audio: spec "music" (path, looped + faded) | "pad": true (synth placeholder, NOT brand music) | silent.
"""
import argparse
import functools
import glob
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

COL = {"navy": (0x28, 0x40, 0x78), "green": (0x99, 0xC1, 0x5C), "purple": (0x79, 0x4E, 0x9E),
       "white": (255, 255, 255), "light": (0xF0, 0xF1, 0xF4)}
# (W, H, safe_top, safe_bottom). 9:16 margins = reel-production-spec; 16:9 / 1:1 margins are our
# own conservative choice (no MOPC source), documented in SKILL.md.
FMT = {"9x16": (1080, 1920, 250, 400), "16x9": (1920, 1080, 90, 120), "1x1": (1080, 1080, 90, 140)}
FPS = 30
END_HOLD = 3.0  # spec 2-4 s; Sep28-style card


def find_font(explicit=None):
    """Onest Bold if present, else Montserrat Bold (2024 brand guide body font), else DejaVu Sans Bold."""
    if explicit:
        return explicit, None
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        fc = subprocess.run(["fc-list", ":family=Onest:style=Bold", "file"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        fc = ""
    cands = [ln.split(":")[0] for ln in fc.splitlines() if ln.strip()]
    for pat in (f"{here}/../assets/fonts/Onest-Bold.ttf", "~/video-editor/assets/fonts/Onest*Bold*.ttf",
                "~/.fonts/Onest*Bold*.ttf", "~/.local/share/fonts/Onest*Bold*.ttf"):
        cands += glob.glob(os.path.expanduser(pat))
    if cands:
        return cands[0], None
    mont = glob.glob(os.path.expanduser("~/.claude/skills/**/Montserrat-wght.ttf"), recursive=True)
    if mont:
        return mont[0], "Bold"
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None


def find_logo(explicit=None):
    if explicit:
        return explicit
    hits = glob.glob(os.path.expanduser("~/.claude/skills/**/mopc_logo_keyed_from_sep28.png"), recursive=True)
    return hits[0] if hits else None


class Type:
    def __init__(self, path, var):
        self.path, self.var = path, var

    @functools.lru_cache(maxsize=None)
    def font(self, size):
        f = ImageFont.truetype(self.path, size)
        if self.var:
            f.set_variation_by_name(self.var)
        return f

    def fit(self, text, size, max_w):
        while size > 24 and self.font(size).getlength(text) > max_w:
            size -= 2
        return self.font(size)

    @functools.lru_cache(maxsize=None)
    def layer(self, text, size, max_w, fg, pill_bg=None):
        f = self.fit(text, size, max_w)
        l, t, r, b = f.getbbox(text)
        px, py = (56, 26) if pill_bg else (8, 8)  # pill padding mirrors the caption pill (+56 / +26)
        im = Image.new("RGBA", (r - l + 2 * px, b - t + 2 * py), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if pill_bg:
            d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=im.height // 2, fill=pill_bg + (255,))
        d.text((px - l, py - t), text, font=f, fill=fg + (255,))
        return im


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_back(p, s=1.6):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


def seg(t, a, d):
    return min(1.0, max(0.0, (t - a) / d))


def paste(img, layer, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0:
        return
    if abs(scale - 1) > 1e-3:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BICUBIC)
    if alpha < 1:
        layer = layer.copy()
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def words(sc):
    return sum(len(it.get("text", "").split()) for it in sc["items"] if not it.get("fine"))


def timeline(sp):
    spw, mn, t, out = sp.get("sec_per_word", 0.5), sp.get("min_hold", 2.0), 0.0, []
    for sc in sp["scenes"]:
        entry = max((it.get("at", 0) for it in sc["items"]), default=0) + 0.45
        d = sc.get("hold") or round(max(mn, entry + words(sc) * spw), 2)
        out.append((t, t + d))
        t += d
    out.append((t, t + sp.get("end_hold", END_HOLD)))  # end card
    return out


def make_frame(sp, fmt, T, logo, tl):
    W, H, top, bot = FMT[fmt]
    band = H - top - bot
    col_w = int(min(W, 1080) * 0.84)  # text column; ~900 px on 9:16
    k_scale = 0.8 if fmt != "9x16" else 1.0
    end = sp.get("end_card", {})
    bgs = {}

    def bg(name):
        if name not in bgs:
            bgs[name] = Image.new("RGBA", (W, H), COL[name] + (255,))
        return bgs[name]

    def frame(t):
        k = max(j for j, (a, _) in enumerate(tl) if t >= a - 1e-9)
        lt = t - tl[k][0]
        if k == len(sp["scenes"]):  # end card: light bg, colour logo, green CTA pill, white text
            img = bg("light").copy()
            cy = top + band * 0.42
            if logo is not None:
                lw = int(min(W, H) * 0.55)
                lg = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
                paste(img, lg, W / 2, cy, alpha=seg(lt, 0, 0.3))
            else:
                paste(img, T.layer("MOPC Network", int(96 * k_scale), col_w, COL["navy"]), W / 2, cy, seg(lt, 0, 0.3))
            p = seg(lt, 0.25, 0.45)
            pill = T.layer(end.get("cta", "Check your address."), int(52 * k_scale), col_w, COL["white"], COL["green"])
            paste(img, pill, W / 2, cy + min(W, H) * 0.25, alpha=min(1, p * 2), scale=0.6 + 0.4 * ease_back(p) if p else 0.6)
            if end.get("sub"):
                paste(img, T.layer(end["sub"], int(40 * k_scale), col_w, COL["navy"]), W / 2,
                      cy + min(W, H) * 0.37, alpha=seg(lt, 0.5, 0.4))
            return img
        sc = sp["scenes"][k]
        img = bg(sc.get("bg", "navy")).copy()
        for it in sc["items"]:
            at, y = it.get("at", 0.0), top + band * it["y"]
            fg = COL[it.get("color", "white")]
            size = int(it.get("size", 64) * k_scale)
            if it["kind"] == "pop":
                p = seg(lt, at, 0.45)
                if p:
                    paste(img, T.layer(it["text"], size, col_w, fg), W / 2, y, min(1, p * 2.5), 0.6 + 0.4 * ease_back(p))
            elif it["kind"] == "rise":
                p = seg(lt, at, 0.4)
                paste(img, T.layer(it["text"], size, col_w, fg), W / 2, y + 60 * (1 - ease_out(p)), p)
            elif it["kind"] == "pill":
                p = seg(lt, at, 0.35)
                lay = T.layer(it["text"], size, col_w - 112, COL[it.get("fg", "white")], COL[it.get("pill", "purple")])
                paste(img, lay, W / 2 - (W * 0.7) * (1 - ease_out(p)), y, min(1, p * 2))
        return img

    return frame


def audio_args(sp, dur, spec_dir):
    if sp.get("music"):
        m = os.path.join(spec_dir, sp["music"])
        return ["-stream_loop", "-1", "-i", m], f"[1:a]atrim=0:{dur},afade=t=in:d=0.5,afade=t=out:st={dur - 1.2}:d=1.0"
    if sp.get("pad"):  # soft major-7 chord pad with slow swell; placeholder so loudness can be gated
        f = "+".join(f"sin(2*PI*{hz}*t)" for hz in (130.81, 164.81, 196.0, 246.94))
        src = f"aevalsrc='0.12*({f})*(0.75+0.25*sin(2*PI*0.2*t))|0.12*({f})*(0.75+0.25*sin(2*PI*0.2*t+1))':s=48000:d={dur}"
        return ["-f", "lavfi", "-i", src], f"[1:a]lowpass=f=1800,afade=t=in:d=0.8,afade=t=out:st={dur - 1.2}:d=1.0"
    return ["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={dur}"], "[1:a]anull"


def loudnorm_pass(src, af):
    """First loudnorm pass -> measured values for a linear second pass (target -15 LUFS / -1.5 dBTP)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + src + ["-filter_complex", af.replace("[1:a]", "[0:a]")
                       + ",loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    j = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    return (f"loudnorm=I=-15:TP=-1.5:LRA=11:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
            f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}")


def render(sp, fmt, T, logo, out_dir, spec_dir):
    W, H, _, _ = FMT[fmt]
    tl = timeline(sp)
    dur = tl[-1][1]
    frame = make_frame(sp, fmt, T, logo, tl)
    out = os.path.join(out_dir, f"{sp['output']}_{fmt}.mp4")
    src, af = audio_args(sp, dur, spec_dir)
    if sp.get("music") or sp.get("pad"):
        af += "," + loudnorm_pass(src, af) + ",alimiter=limit=0.84:level=false"  # level=false keeps the TP ceiling
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-"] + src + ["-filter_complex", af + "[a]", "-map", "0:v", "-map", "[a]", "-c:v", "libx264",
                               "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                               "-ar", "48000", "-t", f"{dur:.3f}", "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(round(dur * FPS)):
        ff.stdin.write(frame(i / FPS).convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit(f"ffmpeg failed for {fmt}")
    shots = [frame(b - 0.05).convert("RGB") for _, b in tl]
    tw = 360 if W < H else 480
    th = int(H * tw / W)
    sheet = Image.new("RGB", (tw * len(shots), th), "white")
    for i, s in enumerate(shots):
        sheet.paste(s.resize((tw, th)), (i * tw, 0))
    sheet.save(out.replace(".mp4", "_sheet.png"))
    return out, dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out", help="output dir (default: spec out_dir, else ./out). Keep renders out of the repo.")
    ap.add_argument("--formats", help="comma list of 9x16,16x9,1x1 (default: spec formats or 9x16)")
    ap.add_argument("--logo", help="logo PNG with alpha (default: mopc_logo_keyed_from_sep28.png if found)")
    ap.add_argument("--font", help="TTF path (default: Onest Bold > Montserrat Bold > DejaVu Sans Bold)")
    a = ap.parse_args()
    sp = json.load(open(a.spec))
    spec_dir = os.path.dirname(os.path.abspath(a.spec))
    out_dir = a.out or sp.get("out_dir", "out")
    os.makedirs(out_dir, exist_ok=True)
    fp, var = find_font(a.font or sp.get("font"))
    lp = find_logo(a.logo or sp.get("logo"))
    print(f"font: {fp}{' (' + var + ')' if var else ''}" + ("" if "Onest" in fp else "  [FALLBACK: Onest Bold not found]"))
    print(f"logo: {lp or 'none -> text wordmark'}")
    logo = Image.open(lp).convert("RGBA") if lp else None
    T = Type(fp, var)
    tl = timeline(sp)
    for (s, e), sc in zip(tl, sp["scenes"] + [{"items": [{"text": "END CARD"}]}]):
        print(f"{s:6.2f}-{e:6.2f}  {words(sc):2d} words  " + " | ".join(it.get("text", "") for it in sc["items"]))
    for fmt in (a.formats or ",".join(sp.get("formats", ["9x16"]))).split(","):
        out, dur = render(sp, fmt.strip(), T, logo, out_dir, spec_dir)
        print(f"{fmt}: {out}  {dur:.2f}s")


if __name__ == "__main__":
    main()
