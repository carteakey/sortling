#!/usr/bin/env python3
"""The battle close-up's head: sortling's angry face with the eyes repainted red (the outline kept, a white glint added).
usage: redeyes.py [<sortling>/assets/faces/head-angry.png] [media/head-awake.png]"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "assets", "faces", "head-angry.png")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "media", "head-awake.png")
im = np.asarray(Image.open(src).convert("RGBA")).copy()
r, g, b, a = (im[..., i].astype(int) for i in range(4))
dark = (a > 0) & (r < 70) & (g < 60) & (b < 70)
lab, n = ndimage.label(dark)
eyes = []
for i in range(1, n + 1):          # the two eyes: 500-800 px blobs in the face, side by side (measured: x 101-129 and 179-206, y 171-209)
    yy, xx = np.nonzero(lab == i)
    if 450 < len(yy) < 900 and 150 < yy.mean() < 230: eyes.append(lab == i)
assert len(eyes) == 2, f"found {len(eyes)} eyes"
for m in eyes:
    inner = ndimage.binary_erosion(m, iterations=2); core = ndimage.binary_erosion(m, iterations=6)
    im[inner] = (232, 32, 42, 255); im[core] = (255, 92, 70, 255)
    yy, xx = np.nonzero(inner); gy, gx = yy.min() + 6, int(np.median(xx[yy < yy.min() + 10]))
    im[gy:gy + 5, gx - 2:gx + 3] = (255, 250, 240, 255)
Image.fromarray(im).save(out); print("wrote", out)
