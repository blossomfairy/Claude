"""Plate: the real Chatters Lawson Heights "happy" wall above a grey station counter with the black cabinet front.
Wall lettering = real words cut from our own footage/photos (lorne_perm_trend, asma_before_after), re-laid at the real
wall's sparse spacing and lens-blurred (disc bokeh, no gaussian double-edges) — reuses olaplex_jumbo_post/build_post.py.
Counter/cabinet = the grey laminate + black drawers seen in gabby_colour_cut_style/src/p1.jpg. Cool white, never beige.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, f"{os.path.dirname(D)}/olaplex_jumbo_post")
from build_post import lens_blur, wall  # noqa: E402

S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
W, H = 1080, 1920
BACK, FRONT = 1180, 1400  # counter back edge (meets wall) / lit front edge


def plate():
    wl = wall(W, BACK + 40, seed=21)
    yy = np.arange(wl.shape[0], dtype=np.float32)
    wl *= (1 - .10 * np.clip((yy - (BACK - 70)) / 110, 0, 1))[:, None, None]  # contact shade above counter
    wl = lens_blur(wl, 6)
    sc = np.zeros((H, W, 3), np.float32)
    sc[:BACK + 40] = wl
    rng = np.random.default_rng(7)
    ct = FRONT - BACK
    t = np.linspace(0, 1, ct)[:, None, None]
    top = np.array([176, 177, 180], np.float32) * (1 - t) + np.array([156, 157, 160], np.float32) * t
    mirror = ndimage.gaussian_filter(wl[BACK - ct:BACK][::-1], (6, 6, 0))  # soft glow of the wall in the laminate
    top = top * np.ones((1, W, 1))
    top = top * (1 - .3 * (1 - t) ** 2) + mirror * .3 * (1 - t) ** 2
    top = top * np.linspace(1.03, .95, W)[None, :, None]
    top += ndimage.gaussian_filter(rng.normal(0, 5, (ct, W)), .7)[..., None]
    top += ndimage.gaussian_filter(rng.normal(0, 30, (ct, W)), (3, 40))[..., None] * .5
    top *= (1 - .18 * np.exp(-np.arange(ct) / 10))[:, None, None]
    sc[BACK:FRONT] = top
    sc[FRONT:FRONT + 5] = np.array([208, 209, 211])
    sc[FRONT + 5:FRONT + 9] = np.array([120, 120, 122])
    fh = H - FRONT - 9
    cab = np.array([26, 26, 28], np.float32) + 14 * np.exp(-np.linspace(0, 4, fh))[:, None, None]
    sc[FRONT + 9:] = cab * np.ones((1, W, 1)) * np.linspace(1.08, .9, W)[None, :, None]
    gy = 1700  # drawer gap
    sc[gy:gy + 3] = np.array([8, 8, 9])
    sc[gy + 3:gy + 5] = np.array([58, 58, 60])
    return Image.fromarray(np.clip(sc, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    plate().save(f"{S}/steals_plate.png")
    print("plate ok", BACK, FRONT)
