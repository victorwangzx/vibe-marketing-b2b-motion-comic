"""Continuous, seam-safe tiny 2D motion for a bounded character region.

Unlike PIL MESH quadrilaterals, every output pixel samples one smooth inverse
map. Boundary displacement is exactly zero, avoiding tile seams/checkerboards.
This is for micro-motion only, not for articulating separate fingers/limbs.
"""

import numpy as np
from PIL import Image


def warp(image: Image.Image, box, dx: float, dy: float) -> Image.Image:
    if abs(dx) + abs(dy) < 1e-4:
        return image
    x0, y0, x1, y1 = map(int, box)
    if not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height):
        raise ValueError("warp box must be inside image")
    original_mode = image.mode
    array = np.asarray(image.convert("RGBA"), dtype=np.float32)
    source = array[y0:y1, x0:x1]
    height, width = source.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width]
    ux = np.abs((xx - (width - 1) / 2) / ((width - 1) / 2))
    uy = np.abs((yy - (height - 1) / 2) / ((height - 1) / 2))
    weight = np.maximum(0, 1 - ux * ux) ** 2 * np.maximum(0, 1 - uy * uy) ** 2
    sx = np.clip(xx - dx * weight, 0, width - 1)
    sy = np.clip(yy - dy * weight, 0, height - 1)
    xa, ya = np.floor(sx).astype(int), np.floor(sy).astype(int)
    xb, yb = np.minimum(xa + 1, width - 1), np.minimum(ya + 1, height - 1)
    wx, wy = (sx - xa)[..., None], (sy - ya)[..., None]
    top = source[ya, xa] * (1 - wx) + source[ya, xb] * wx
    bottom = source[yb, xa] * (1 - wx) + source[yb, xb] * wx
    warped = top * (1 - wy) + bottom * wy
    array[y0:y1, x0:x1] = warped
    return Image.fromarray(np.uint8(np.clip(array, 0, 255)), "RGBA").convert(original_mode)
