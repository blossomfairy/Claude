"""Soft-focus plate of the real Chatters Lawson Heights "happy" wall (cool white wall, black hand-lettered "happy").
Uses the word sprites + real-wall spacing from ../olaplex_jumbo_post/build_post.py (cut from the Lorne upload
and asma after1.jpg), then a round lens blur like a phone portrait shot.
"""
import os
import sys

import numpy as np
from PIL import Image

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, f"{D}/../olaplex_jumbo_post")
from build_post import lens_blur, wall  # noqa: E402

S = "/tmp/claude-0/s/092276988535/scratchpad/sales"
img = lens_blur(wall(1080, 1920, seed=7, word_w=210, pitch=(450, 240)), 7)
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(f"{S}/plate_blur.png")
print("plate ok")
