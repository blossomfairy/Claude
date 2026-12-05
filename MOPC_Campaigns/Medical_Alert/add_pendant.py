#!/usr/bin/env python3
"""Composite the TELUS Medical Alert pendant, worn on a lanyard around the neck, onto a stock clip.

Usage: python3 add_pendant.py SRC.mov T0 DUR OUT.mov --pendant pendant.png --cx X --top Y --w W \
           --neck X1,Y1,X2,Y2 [--soft SIGMA] [--test frame.png]
Coordinates are in the 1080x1920 frame (after scale-to-fill + centre crop, as build_ma_reel.py does).
The pendant/lanyard layer follows the chest with Lucas-Kanade optical flow, so it moves with the wearer.
"""
import argparse, subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, SS = 1080, 1920, 30, 3
CORD = (34, 38, 62, 255)


def layer(pendant, cx, top, w, neck):
    """RGBA full-frame layer: two lanyard cords from the neck to the connector, the pendant and a soft contact shadow."""
    p = Image.open(pendant).convert("RGBA")
    h = round(p.height * w / p.width)
    p = p.resize((w, h), Image.LANCZOS)
    big = Image.new("RGBA", (W * SS, H * SS))
    d = ImageDraw.Draw(big)
    tx, ty = cx * SS, (top + 0.04 * h) * SS
    cw = max(5, round(w * 0.065)) * SS
    for (nx, ny), side in ((neck[:2], -1), (neck[2:], 1)):
        nx, ny = nx * SS, ny * SS
        ex = tx + side * w * 0.05 * SS
        mx, my = (nx + ex) / 2 + side * w * 0.12 * SS, (ny + ty) / 2  # slight outward sag
        pts = [((1 - t) ** 2 * nx + 2 * (1 - t) * t * mx + t * t * ex,
                (1 - t) ** 2 * ny + 2 * (1 - t) * t * my + t * t * ty) for t in np.linspace(0, 1, 60)]
        d.line(pts, fill=CORD, width=cw, joint="curve")
    big = big.resize((W, H), Image.LANCZOS)
    shadow = Image.new("RGBA", (W, H))
    sm = Image.new("L", (W, H))
    sm.paste(p.getchannel("A"), (cx - w // 2 + 3, top + 6))
    shadow.putalpha(sm.point(lambda v: int(v * 0.35)).filter(ImageFilter.GaussianBlur(6)))
    out = Image.alpha_composite(shadow, big)
    out.alpha_composite(p, (cx - w // 2, top))
    return np.array(out).astype(np.float32), (cx - w, neck[1] - 40, cx + w, top + h + 40)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("t0", type=float); ap.add_argument("dur", type=float); ap.add_argument("out")
    ap.add_argument("--pendant", required=True)
    ap.add_argument("--cx", type=int, required=True); ap.add_argument("--top", type=int, required=True)
    ap.add_argument("--w", type=int, required=True)
    ap.add_argument("--neck", required=True, help="X1,Y1,X2,Y2 where the cord leaves the neck")
    ap.add_argument("--soft", type=float, default=0, help="Gaussian sigma to match a soft-focus plane")
    ap.add_argument("--test", help="write only the first frame, composited, to this PNG")
    a = ap.parse_args()
    neck = [int(v) for v in a.neck.split(",")]
    lay, roi = layer(a.pendant, a.cx, a.top, a.w, neck)
    if a.soft:
        pre = lay[..., :3] * lay[..., 3:] / 255.0  # blur premultiplied so edges stay clean
        pre, al = cv2.GaussianBlur(pre, (0, 0), a.soft), cv2.GaussianBlur(lay[..., 3], (0, 0), a.soft)[..., None]
        lay = np.concatenate([pre / np.maximum(al / 255.0, 1e-3), al], axis=2)
    rgb, alpha = lay[..., :3][..., ::-1].copy(), lay[..., 3:] / 255.0  # to BGR

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(a.t0), "-t", str(a.dur), "-i", a.src, "-vf",
                            f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = None if a.test else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", a.out],
        stdin=subprocess.PIPE)
    p0 = prev = None
    off = np.zeros(2)
    n = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        if p0 is None:
            m = np.zeros_like(g)
            x0, y0, x1, y1 = roi
            m[max(y0, 0):y1, max(x0, 0):x1] = 255
            p0 = cv2.goodFeaturesToTrack(g, 200, 0.01, 8, mask=m)
            pts = p0.copy()
        else:
            pts, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None, winSize=(31, 31), maxLevel=3)
            ok = st.ravel() == 1
            if ok.sum() >= 8:
                off = 0.6 * off + 0.4 * np.median((pts - p0)[ok].reshape(-1, 2), axis=0)
        prev = g
        M = np.float32([[1, 0, off[0]], [0, 1, off[1]]])
        c = cv2.warpAffine(rgb, M, (W, H))
        al = cv2.warpAffine(alpha, M, (W, H))[..., None]
        out = (f * (1 - al) + c * al).clip(0, 255).astype(np.uint8)
        if a.test:
            cv2.imwrite(a.test, out)
            dec.kill()
            return
        enc.stdin.write(out.tobytes())
        n += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    print(a.out, n, "frames, final offset", off.round(1))


if __name__ == "__main__":
    main()
