#!/usr/bin/env python3
# coding: utf-8
"""Select mouth and eye regions from one face's own skin color.

The skin sample is the reference. Lips are the connected region that is redder
than that skin, including the darker corners attached to it. Each eye is a
region darker than that skin, with skin immediately above and below, so an
eyebrow or a hair edge is not collected. The polygon follows that color
boundary. It is not a bounding rectangle and not a star drawn around a center.
After the color region is found, it is expanded by a few pixels so the original
stroke sits inside the selection, and only that outer rim is feathered. The
interior stays one flat skin color.

Coordinates are native pixels of the unchanged image, origin at the top-left.
Eyes are ordered image-left then image-right. Which eye is the character's
own left or right is decided by looking at that picture, not by this file.

Requires the existing Pillow and numpy. Does not edit the image or any
facial library.

CLI:
  python select_mouth_eyes.py --image shot.png --skin 260,390 --output selection.json
  python select_mouth_eyes.py --image shot.png --skin 260,390 --face 180,280,540,640 --output selection.json
  python select_mouth_eyes.py --self-test
"""
from pathlib import Path
import argparse, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# How far a pixel may sit from the sampled skin and still count as skin.
SKIN_LUM = 28
SKIN_RG = 14
# Lips rise above the skin's red-minus-green by at least this much.
LIP_RG = 11
# An eye opening is at least this much darker than the skin.
EYE_DROP = 100


def _split(image):
    im = np.asarray(image.convert("RGB"))
    rg = im[:, :, 0].astype(np.int16) - im[:, :, 1].astype(np.int16)
    lum = im.astype(np.int16).mean(axis=2)
    return im, rg, lum


def _skin_reference(im, point):
    h, w = im.shape[:2]
    x, y = point
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError("Skin sample is outside the image")
    x0, x1 = max(0, x - 2), min(w, x + 3)
    y0, y1 = max(0, y - 2), min(h, y + 3)
    patch = im[y0:y1, x0:x1].reshape(-1, 3)
    skin = np.median(patch, axis=0)
    return float(skin[0] - skin[1]), float(skin.mean()), [int(v) for v in np.round(skin)]


def _components(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask)
    found = []
    ys, xs = np.where(mask)
    for y, x in zip(ys.tolist(), xs.tolist()):
        if seen[y, x]:
            continue
        stack = [(y, x)]
        seen[y, x] = True
        pts = []
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        found.append(pts)
    found.sort(key=len, reverse=True)
    return found


def _paint(shape, pts):
    mask = np.zeros(shape, dtype=bool)
    for y, x in pts:
        mask[y, x] = True
    return mask


def _grow(seed, accept, radius=None):
    h, w = seed.shape
    seen = seed.copy()
    stack = [(int(y), int(x), 0) for y, x in zip(*np.where(seed))]
    while stack:
        y, x, dist = stack.pop()
        if radius is not None and dist >= radius:
            continue
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and accept(ny, nx):
                seen[ny, nx] = True
                stack.append((ny, nx, dist + 1))
    return seen


def _first_hair_cluster_rows(lum, skin_lum, x0, x1, y_from, y_to, drop=16, gap_limit=4):
    """Skip skin, keep dark rows, stop after a run of skin.

    The lower lip's own shadow and the soul patch are one short gap apart.
    A larger gap after that is the jaw. Above the lip, a short gap ends at
    the nostrils. gap_limit is how many skin rows end the cluster.
    """
    if x1 <= x0:
        return []
    step = 1 if y_to >= y_from else -1
    width = x1 - x0 + 1
    min_count = max(4, int(0.06 * width))
    started = False
    gap = 0
    rows = []
    y = y_from
    while (y_to - y) * step >= 0:
        if y < 0 or y >= lum.shape[0]:
            break
        count = int((lum[y, max(0, x0):min(lum.shape[1], x1 + 1)] <= skin_lum - drop).sum())
        if count >= min_count:
            started = True
            gap = 0
            rows.append(y)
        elif started:
            gap += 1
            if gap >= gap_limit:
                break
        y += step
    return rows


def _paint_lip_hair_rows(mask, lum, rows, x0, x1, skin_lum, drop=16):
    h, w = lum.shape
    x0 = max(0, int(x0))
    x1 = min(w - 1, int(x1))
    for y in rows:
        if not 0 <= y < h:
            continue
        dark = lum[y, x0:x1 + 1] <= skin_lum - drop
        mask[y, x0:x1 + 1] |= dark


def _bridge_to_lip(mask, lip_y, hair_rows, x0, x1):
    """Unused. Filling the skin between lip and mustache erases the nose tip."""
    if not hair_rows:
        return
    h, w = mask.shape
    x0 = max(0, int(x0))
    x1 = min(w - 1, int(x1))
    near = min(hair_rows, key=lambda y: abs(y - lip_y))
    y0, y1 = sorted((int(lip_y), int(near)))
    if y1 - y0 > 12:
        return
    mask[max(0, y0):min(h, y1 + 1), x0:x1 + 1] = True


def _bbox(mask):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise ValueError("Empty region")
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _eye_opening_shape(mask):
    """Geometry of one selected opening. Bangs/brows/ear hair fail these bounds.

    A normal eye opening is wider than tall, fills most of its box, and is not a
    thin temple strip. Eyebrows and bang sheets are too flat or too sprawling;
    ear/side hair is too tall and narrow.
    """
    x0, y0, x1, y1 = _bbox(mask)
    width = x1 - x0 + 1
    height = y1 - y0 + 1
    area = int(mask.sum())
    box = width * height
    fill = area / box if box else 0.0
    aspect = width / height if height else 0.0
    return {
        "width": width,
        "height": height,
        "area": area,
        "fill": fill,
        "aspect": aspect,
        "bbox": [x0, y0, x1, y1],
    }


def _eye_shape_ok(mask):
    s = _eye_opening_shape(mask)
    # Wider than tall (allow near-round); reject vertical hair strips.
    if s["aspect"] < 0.85:
        return False, s, "taller-than-wide like side hair"
    # A brow/bang sheet is extremely flat relative to its width.
    if s["aspect"] > 5.5:
        return False, s, "too flat like brow or bang sheet"
    # Sparse spikes / hair strands leave most of the bbox empty.
    if s["fill"] < 0.28:
        return False, s, "too sparse for an eye opening"
    if s["area"] < 20:
        return False, s, "too small"
    return True, s, "ok"


def _require_pair_eye_shapes(left, right):
    shapes = []
    for name, mask in (("imageLeft", left), ("imageRight", right)):
        ok, shape, reason = _eye_shape_ok(mask)
        shapes.append({"side": name, **shape, "ok": ok, "reason": reason})
        if not ok:
            raise ValueError(f"{name} selection shape is not an eye opening: {reason}")
    # A real pair is comparable; one brow + one eye diverge hard.
    ha, hb = shapes[0]["height"], shapes[1]["height"]
    aa, ab = shapes[0]["area"], shapes[1]["area"]
    if max(ha, hb) > 2.2 * min(ha, hb):
        raise ValueError("eye pair heights diverge like brow vs opening")
    if max(aa, ab) > 3.0 * min(aa, ab):
        raise ValueError("eye pair areas diverge like bang sheet vs opening")
    return shapes


def _skin_fraction(is_skin, y0, y1, x0, x1):
    y0, y1 = max(0, y0), min(is_skin.shape[0], y1)
    x0, x1 = max(0, x0), min(is_skin.shape[1], x1)
    if y1 <= y0 or x1 <= x0:
        return 0.0
    patch = is_skin[y0:y1, x0:x1]
    return float(patch.mean()) if patch.size else 0.0


def _touches_border(mask, box):
    x0, y0, x1, y1 = box
    sub = mask[y0:y1 + 1, x0:x1 + 1]
    return bool(sub[0].any() or sub[-1].any() or sub[:, 0].any() or sub[:, -1].any())


def _contour(mask):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise ValueError("Empty region")
    start = min(zip(ys.tolist(), xs.tolist()))
    # Clockwise from the first step that stays outside the region.
    dirs = ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))
    y, x = start
    direction = 0
    points = []
    for _ in range(len(xs) * 8):
        points.append((x, y))
        moved = False
        for turn in range(8):
            dy, dx = dirs[(direction + turn) % 8]
            ny, nx = y + dy, x + dx
            if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx]:
                y, x = ny, nx
                direction = (direction + turn - 2) % 8
                moved = True
                break
        if not moved or (y, x) == start:
            break
    if len(points) < 6:
        x0, y0, x1, y1 = _bbox(mask)
        return [(x0, y0), (x1, y0), (x1, (y0 + y1) // 2), (x1, y1), (x0, y1), (x0, (y0 + y1) // 2)]
    return points


def _rdp(points, epsilon):
    if len(points) < 3:
        return points
    start = np.array(points[0], float)
    end = np.array(points[-1], float)
    seg = end - start
    length = float(np.linalg.norm(seg))
    if length == 0:
        return [points[0], points[-1]]
    rel = np.array(points[1:-1], float) - start
    dist = np.abs(seg[0] * rel[:, 1] - seg[1] * rel[:, 0]) / length
    index = int(dist.argmax()) + 1
    if dist[index - 1] > epsilon:
        left = _rdp(points[: index + 1], epsilon)
        right = _rdp(points[index:], epsilon)
        return left[:-1] + right
    return [points[0], points[-1]]


def _polygon(mask):
    ring = _contour(mask)
    # RDP on the open ring. Closing it first makes the first and last points
    # identical, the segment length is 0, and the whole outline is discarded.
    simple = _rdp(ring, 1.6)
    if simple[0] == simple[-1]:
        simple = simple[:-1]
    if len(simple) < 6:
        simple = ring[:: max(1, len(ring) // 8)]
    # An axis-aligned rectangle is not an observed feature.
    if len(simple) == 4 and len({p[0] for p in simple}) == 2 and len({p[1] for p in simple}) == 2:
        x0, y0, x1, y1 = _bbox(mask)
        simple = [(x0, y0), (x1, (y0 + y1) // 2), (x1, y1), ((x0 + x1) // 2, y1), (x0, y1), (x0, (y0 + y1) // 2)]
    return [[int(x), int(y)] for x, y in simple]


def _extreme(mask, horizontal, side):
    ys, xs = np.where(mask)
    values = xs if horizontal else ys
    chosen = values.min() if side < 0 else values.max()
    hit = np.where(values == chosen)[0]
    return [int(xs[hit].mean()), int(ys[hit].mean())]


def _opening_outer(mask, side):
    """Outer canthus of the opening, not a one-or-two-pixel lash tip.

    A tip whose column misses the opening's middle is the lash. Walk inward
    until the column contains that middle. The clear mask still keeps the lash.
    """
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise ValueError("Empty eye")
    mean_x, mean_y = float(xs.mean()), float(ys.mean())
    variance = float(np.sum((xs - mean_x) ** 2))
    slope = float(np.sum((xs - mean_x) * (ys - mean_y)) / variance) if variance else 0.0
    tolerance = max(1.5, 0.12 * (float(ys.max()) - float(ys.min()) + 1))
    x = int(xs.min() if side < 0 else xs.max())
    step = 1 if side < 0 else -1
    for _ in range(40):
        col = ys[xs == x]
        middle = mean_y + slope * (x - mean_x)
        if len(col) >= 2 and col.min() - tolerance <= middle <= col.max() + tolerance:
            break
        if not (xs == x + step).any():
            break
        x = int(x + step)
    col = ys[xs == x]
    middle = mean_y + slope * (x - mean_x)
    y = int(col[np.argmin(np.abs(col.astype(float) - middle))])
    return [int(x), y]


def _convex_hull(points):
    """Outer shuttle of a mouth. Inward notches are not part of the lip."""
    pts = sorted({(int(p[0]), int(p[1])) for p in points})
    if len(pts) <= 1:
        return [[int(p[0]), int(p[1])] for p in pts]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return [[int(x), int(y)] for x, y in lower[:-1] + upper[:-1]]


def _lip_shuttle_points(polygon):
    """Drop a contour spike that left the lip and ran toward the nose.

    The two farthest points are the lip corners. On the nose side of that
    axis, an isolated cluster beyond a gap is not the upper lip.
    """
    pts = [(int(p[0]), int(p[1])) for p in polygon]
    if len(pts) < 4:
        return pts
    best = 0.0
    tips = (pts[0], pts[1])
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            dist = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
            if dist > best:
                best = dist
                tips = (a, b)
    ax, ay = tips[0]
    bx, by = tips[1]
    dx, dy = bx - ax, by - ay
    length = (dx * dx + dy * dy) ** 0.5
    if length == 0:
        return pts
    # Nose is above the lip in the picture. Image y grows downward.
    nose = []
    for x, y in pts:
        axis_y = ay if abs(dx) < 1e-6 else ay + (x - ax) * dy / dx
        if y < axis_y - 0.5:
            nose.append((axis_y - y, (x, y)))
    nose.sort(reverse=True)
    if len(nose) < 4:
        return pts
    drop = set()
    for i in range(len(nose) - 1):
        gap = nose[i][0] - nose[i + 1][0]
        closer = len(nose) - (i + 1)
        if gap >= 5 and closer >= 3:
            drop = {item[1] for item in nose[: i + 1]}
            break
    if not drop:
        return pts
    kept = [p for p in pts if p not in drop]
    return kept or pts


def expand_confirmed_mouth(size, polygon, pixels):
    """Grow the lip shuttle outward. The two lip corners stay where they were.

    A lip is a shuttle. Offsetting that shuttle by a fixed radius is still a
    shuttle. The traced color contour can have notches where the mustache
    crosses the lip; those notches are not grown into the clear.
    """
    if not isinstance(pixels, int) or not 0 <= pixels <= 24:
        raise ValueError("Mouth expansion is a per-plate pixel count from 0 through 24")
    shuttle = _convex_hull(_lip_shuttle_points(polygon))
    canvas = Image.new("L", size, 0)
    ImageDraw.Draw(canvas).polygon([tuple(p) for p in shuttle], fill=255)
    mask = np.asarray(canvas) > 0
    if pixels:
        ys, xs = np.where(mask)
        y0 = max(0, int(ys.min()) - pixels)
        y1 = min(mask.shape[0], int(ys.max()) + pixels + 1)
        x0 = max(0, int(xs.min()) - pixels)
        x1 = min(mask.shape[1], int(xs.max()) + pixels + 1)
        grown = mask.copy()
        grown[y0:y1, x0:x1] = dilate(mask[y0:y1, x0:x1], pixels)
        mask = grown
    edge = mask.copy()
    edge[1:] &= mask[:-1]
    edge[:-1] &= mask[1:]
    edge[:, 1:] &= mask[:, :-1]
    edge[:, :-1] &= mask[:, 1:]
    by, bx = np.where(mask & ~edge)
    if len(bx) < 6:
        by, bx = np.where(mask)
    return _convex_hull(zip(bx.tolist(), by.tolist()))


def dilate(mask, pixels):
    """Grow the selection outward by a disk. Zero leaves the color boundary unchanged."""
    if pixels <= 0:
        return mask
    out = mask.copy()
    height, width = mask.shape
    radius2 = pixels * pixels
    ys, xs = np.where(mask)
    for y, x in zip(ys.tolist(), xs.tolist()):
        y0, y1 = max(0, y - pixels), min(height, y + pixels + 1)
        x0, x1 = max(0, x - pixels), min(width, x + pixels + 1)
        yy, xx = np.ogrid[y0:y1, x0:x1]
        out[y0:y1, x0:x1] |= (yy - y) ** 2 + (xx - x) ** 2 <= radius2
    return out


def feather_alpha(mask, radius):
    """Soft rim. Fully selected pixels stay 255; only the edge falls off."""
    hard = np.where(mask, 255, 0).astype(np.uint8)
    if radius <= 0:
        return hard
    return np.asarray(Image.fromarray(hard).filter(ImageFilter.GaussianBlur(radius)))


def _choose_eye_pair(candidates, face_height):
    """Two openings sit side by side. A darker band above them is the brow."""
    sized = []
    for mask in candidates:
        x0, y0, x1, y1 = _bbox(mask)
        sized.append((int(mask.sum()), y1 - y0 + 1, (x0, y0, x1, y1), mask))
    largest = max(item[0] for item in sized)
    sized = [item for item in sized if item[0] >= 0.35 * largest and item[1] >= 6]
    if len(sized) < 2:
        raise ValueError("Need two eye openings separated from the eyebrow by skin")
    if len(sized) == 2:
        sized.sort(key=lambda item: item[2][0])
        return [item[3] for item in sized]
    best = None
    for i in range(len(sized)):
        for j in range(i + 1, len(sized)):
            a, b = sized[i][2], sized[j][2]
            overlap = min(a[2], b[2]) - max(a[0], b[0])
            narrow = min(a[2] - a[0], b[2] - b[0])
            if overlap > 0.35 * max(narrow, 1):
                continue
            if abs((a[1] + a[3]) / 2 - (b[1] + b[3]) / 2) > 0.2 * face_height:
                continue
            lower = (a[3] + b[3]) / 2
            if best is None or lower > best[0]:
                best = (lower, sized[i][3], sized[j][3])
    if best is None:
        sized.sort(key=lambda item: item[0], reverse=True)
        chosen = [sized[0][3], sized[1][3]]
    else:
        chosen = [best[1], best[2]]
    chosen.sort(key=lambda mask: _bbox(mask)[0])
    return chosen


def _erode_1px(mask):
    """Break 1px bridges (e.g. outer eyelash touching side hair)."""
    out = np.zeros_like(mask)
    out[1:-1, 1:-1] = (
        mask[1:-1, 1:-1]
        & mask[:-2, 1:-1] & mask[2:, 1:-1]
        & mask[1:-1, :-2] & mask[1:-1, 2:]
    )
    return out


def _join_highlight_split(candidates, skin_mask=None):
    """A bright catchlight can split one iris into two eye-shaped masses.

    Those two masses are one opening. The gap has to be skin-bright. A dark
    gap is the lid or the glasses, not a catchlight, and stays split. A flat
    eyebrow fails the eye-shape gate and is not joined.
    """
    used = set()
    joined = []
    for i, upper in enumerate(candidates):
        if i in used:
            continue
        ok_u, _, _ = _eye_shape_ok(upper)
        if not ok_u:
            continue
        ax0, ay0, ax1, ay1 = _bbox(upper)
        best = None
        for j, other in enumerate(candidates):
            if j <= i or j in used:
                continue
            ok_l, _, _ = _eye_shape_ok(other)
            if not ok_l:
                continue
            bx0, by0, bx1, by1 = _bbox(other)
            top, bot = upper, other
            tx0, ty0, tx1, ty1 = ax0, ay0, ax1, ay1
            lx0, ly0, lx1, ly1 = bx0, by0, bx1, by1
            if ly0 < ty0:
                top, bot = other, upper
                tx0, ty0, tx1, ty1, lx0, ly0, lx1, ly1 = lx0, ly0, lx1, ly1, tx0, ty0, tx1, ty1
            gap = ly0 - ty1 - 1
            if gap < 0 or gap > 16:
                continue
            top_h = ty1 - ty0 + 1
            bot_h = ly1 - ly0 + 1
            # A brow is a thin band over a taller opening. Two iris halves match.
            if max(top_h, bot_h) > 1.8 * min(top_h, bot_h):
                continue
            overlap = min(tx1, lx1) - max(tx0, lx0)
            narrow = min(tx1 - tx0, lx1 - lx0)
            if overlap < 0.55 * max(narrow, 1):
                continue
            if gap > 0 and skin_mask is not None:
                bright = _skin_fraction(skin_mask, ty1 + 1, ly0, max(tx0, lx0), min(tx1, lx1) + 1)
                if bright < 0.55:
                    continue
            if best is None or gap < best[0]:
                best = (gap, j, top, bot, tx0, ty0, tx1, ty1, lx0, ly0, lx1, ly1)
        if best is None:
            continue
        _, j, upper, lower, ux0, uy0, ux1, uy1, lx0, ly0, lx1, ly1 = best
        mask = upper | lower
        xa, xb = max(ux0, lx0), min(ux1, lx1)
        if ly0 > uy1 + 1 and xb >= xa:
            mask[uy1 + 1:ly0, xa:xb + 1] = True
        ok, _, _ = _eye_shape_ok(mask)
        if not ok:
            continue
        used.add(i)
        used.add(j)
        joined.append(mask)
    return joined + [mask for i, mask in enumerate(candidates) if i not in used]


def _find_eyes_from_dark(dark, skin_mask, face_box, my0):
    x0, y0, x1, y1 = face_box
    candidates = []
    for part in _components(dark):
        if len(part) < 12:
            continue
        mask = _paint(dark.shape, part)
        if _touches_border(mask, face_box):
            continue
        candidates.append(mask)
    candidates = _join_highlight_split(candidates, skin_mask)
    # A darker band with skin between it and another dark band is the eyebrow or hair.
    # The eye is the lower opening. A catchlight inside one iris is already joined.
    eyebrow = set()
    for i, upper in enumerate(candidates):
        ux0, uy0, ux1, uy1 = _bbox(upper)
        for lower in candidates:
            lx0, ly0, lx1, ly1 = _bbox(lower)
            if ly0 <= uy1 or ly0 - uy1 > 0.12 * (y1 - y0):
                continue
            overlap = min(ux1, lx1) - max(ux0, lx0)
            if overlap < 0.4 * min(ux1 - ux0, lx1 - lx0):
                continue
            gap = _skin_fraction(skin_mask, uy1 + 1, ly0, max(ux0, lx0), min(ux1, lx1) + 1)
            if gap >= 0.45:
                eyebrow.add(i)
    eyes = []
    for i, mask in enumerate(candidates):
        if i in eyebrow:
            continue
        bx0, by0, bx1, by1 = _bbox(mask)
        width, height = bx1 - bx0 + 1, by1 - by0 + 1
        below = _skin_fraction(skin_mask, by1 + 1, by1 + 5, bx0, bx1 + 1)
        # The lower lash sits in those first pixels. Cheek skin just under it
        # still means this is an opening, not a brow over more darkness.
        if below < 0.45:
            below = _skin_fraction(skin_mask, by1 + 1, by1 + 8, bx0, bx1 + 1)
            below = below if below >= 0.50 else 0.0
        # The opening is a wide dark region. A hair edge is a tall strip.
        if below >= 0.45 and by1 < my0 and width >= height * 0.8:
            ok, _, _ = _eye_shape_ok(mask)
            if ok:
                eyes.append(mask)
    return eyes


def _eyes_from_symmetric_runs(lum, rg, skin_lum, skin_rg, face_box, mouth_top):
    """When bangs join the eyes into one dark mass, take compact runs near the face center.

    Only the eye-sized dark runs with skin between them and skin on both outer
    flanks are kept. A face-box center that includes the ear must not pull the
    pair onto temple hair; the midline comes from skin columns in the eye band.
    Side hair is not grown into afterward.
    """
    x0, y0, x1, y1 = face_box
    face_w, face_h = x1 - x0, y1 - y0
    # Brown iris is lighter than the pupil; a hard pupil-only cut misses one eye
    # when the two openings sit on different rows (common on near-front plates).
    dark = lum <= skin_lum - max(70, EYE_DROP - 30)
    y_lo = y0 + int(0.22 * face_h)
    y_hi = min(int(mouth_top) - 4, y0 + int(0.45 * face_h))
    skin_band = (
        (np.abs(lum[y_lo:y_hi + 1, x0:x1 + 1] - skin_lum) <= SKIN_LUM)
        & (np.abs(rg[y_lo:y_hi + 1, x0:x1 + 1] - skin_rg) <= SKIN_RG)
    )
    skin_cols = np.where(skin_band.any(axis=0))[0]
    if len(skin_cols):
        cx = x0 + (float(skin_cols.min()) + float(skin_cols.max())) / 2
    else:
        cx = (x0 + x1) / 2

    def flank_skin_frac(y, a, b):
        left = slice(max(x0, x0 + a - 7), x0 + a)
        right = slice(x0 + b + 1, min(x1 + 1, x0 + b + 8))
        fracs = []
        for sl in (left, right):
            if sl.start >= sl.stop:
                fracs.append(0.0)
                continue
            # Flanks use a slightly looser skin gate than fill sampling; transitional
            # lid/cheek pixels next to the iris still count as skin sides.
            near = (np.abs(lum[y, sl] - skin_lum) <= SKIN_LUM + 10) & (np.abs(rg[y, sl] - skin_rg) <= SKIN_RG + 6)
            fracs.append(float(near.mean()))
        return fracs[0], fracs[1]

    def trim_to_skin_flanks(y, a, b):
        """Shrink a dark run until both outer sides are skin. Stops eye+ear bridges."""
        a2, b2 = a, b
        while b2 - a2 + 1 >= 8:
            left_f, right_f = flank_skin_frac(y, a2, b2)
            if left_f >= 0.35 and right_f >= 0.35:
                return a2, b2
            if right_f <= left_f:
                b2 -= 1
            else:
                a2 += 1
        return None

    def skin_below(y, a, b):
        """Eyebrows sit over more darkness; openings clear to cheek skin within a short band."""
        y1b = min(y1, y + 14)
        if y + 1 > y1b:
            return False
        band = (
            (np.abs(lum[y + 1:y1b + 1, x0 + a:x0 + b + 1] - skin_lum) <= SKIN_LUM + 8)
            & (np.abs(rg[y + 1:y1b + 1, x0 + a:x0 + b + 1] - skin_rg) <= SKIN_RG + 4)
        )
        return float(band.mean()) >= 0.2 if band.size else False

    flanked = []
    good = []
    for y in range(y_lo, y_hi):
        xs = np.where(dark[y, x0:x1 + 1])[0]
        if len(xs) == 0:
            continue
        runs = []
        start = prev = int(xs[0])
        for x in (int(v) for v in xs[1:]):
            if x > prev + 2:
                runs.append((start, prev))
                start = x
            prev = x
        runs.append((start, prev))
        cands = []
        for a, b in runs:
            width = b - a + 1
            if not 8 <= width <= 70:
                continue
            if a < 0.08 * face_w or b > face_w - 0.08 * face_w:
                continue
            trimmed = trim_to_skin_flanks(y, a, b)
            if trimmed is None:
                continue
            a, b = trimmed
            if not 8 <= (b - a + 1) <= 55:
                continue
            if not skin_below(y, a, b):
                continue
            cands.append((a, b))
            flanked.append((y, a, b))
        best = None
        for i in range(len(cands)):
            for j in range(i + 1, len(cands)):
                a, b = sorted((cands[i], cands[j]))
                gap_l, gap_r = x0 + a[1] + 1, x0 + b[0]
                gap = gap_r - gap_l
                if gap < 0.15 * face_w or gap > 0.4 * face_w:
                    continue
                if not (gap_l < cx < gap_r):
                    continue
                if abs(float(np.median(lum[y, gap_l:gap_r])) - skin_lum) > SKIN_LUM:
                    continue
                if abs(float(np.median(rg[y, gap_l:gap_r])) - skin_rg) > SKIN_RG:
                    continue
                left_c = x0 + (a[0] + a[1]) / 2
                right_c = x0 + (b[0] + b[1]) / 2
                if not (left_c < cx < right_c):
                    continue
                asym = abs((cx - left_c) - (right_c - cx))
                # Side hair pairs are much less symmetric than the real eyes.
                if asym > 0.08 * face_w:
                    continue
                # Prefer the tighter, more central pair over temple hair.
                span = (x0 + b[1]) - (x0 + a[0])
                score = (-asym, -span, min(a[1] - a[0], b[1] - b[0]))
                if best is None or score > best[0]:
                    best = (score, a, b)
        if best:
            good.append((y, best[1], best[2]))

    members = None
    if len(good) >= 3:
        window = max(12, int(0.08 * face_h))
        best_win = None
        for y, _, _ in good:
            rows = [row for row in good if y <= row[0] < y + window]
            if len(rows) < 3:
                continue
            center = (rows[0][0] + rows[-1][0]) / 2
            score = (len(rows), -abs((center - y0) / face_h - 0.30))
            if best_win is None or score > best_win[0]:
                best_win = (score, rows)
        if best_win:
            members = best_win[1]
    if members is None:
        # Eyes on different rows still form two flanked x-clusters. Ear hair is
        # already removed by the outer-skin flank, so the two densest clusters win.
        if len(flanked) < 6:
            return None
        centers = sorted(x0 + (a + b) / 2 for _, a, b in flanked)
        split = None
        for i in range(len(centers) - 1):
            gap = centers[i + 1] - centers[i]
            if gap < 0.12 * face_w:
                continue
            left_n = i + 1
            right_n = len(centers) - left_n
            if left_n < 3 or right_n < 3:
                continue
            mid = (centers[i] + centers[i + 1]) / 2
            if abs(mid - cx) > 0.2 * face_w:
                continue
            score = (gap, -abs(left_n - right_n))
            if split is None or score > split[0]:
                split = (score, mid)
        if split is None:
            return None
        mid = split[1]
        left_rows = [(y, a, b) for y, a, b in flanked if x0 + (a + b) / 2 < mid]
        right_rows = [(y, a, b) for y, a, b in flanked if x0 + (a + b) / 2 >= mid]

        def keep_opening(rows):
            """If brow and eye both flank-pass, keep the lower dense band (the opening)."""
            if len(rows) < 3:
                return rows
            ys = sorted(y for y, _, _ in rows)
            # Drop the upper third when the vertical span looks like brow+eye.
            if ys[-1] - ys[0] < max(10, int(0.05 * face_h)):
                return rows
            cut = ys[0] + 0.45 * (ys[-1] - ys[0])
            lower = [row for row in rows if row[0] >= cut]
            return lower if len(lower) >= 3 else rows

        left_rows = keep_opening(left_rows)
        right_rows = keep_opening(right_rows)
        if len(left_rows) < 3 or len(right_rows) < 3:
            return None
        left = np.zeros(lum.shape, dtype=bool)
        right = np.zeros(lum.shape, dtype=bool)
        for y, a, b in left_rows:
            left[y, x0 + a:x0 + b + 1] = True
        for y, a, b in right_rows:
            right[y, x0 + a:x0 + b + 1] = True
    else:
        left = np.zeros(lum.shape, dtype=bool)
        right = np.zeros(lum.shape, dtype=bool)
        for y, a, b in members:
            left[y, x0 + a[0]:x0 + a[1] + 1] = True
            right[y, x0 + b[0]:x0 + b[1] + 1] = True

    def thicken(seed):
        """Spread into lid/lash dark within this eye's own x-span, not into side hair."""
        sx0, sy0, sx1, sy1 = _bbox(seed)
        pad = max(3, int(0.02 * face_w))
        x_lo, x_hi = max(x0, sx0 - pad), min(x1, sx1 + pad)
        y_lo2, y_hi2 = max(y0, sy0 - int(0.08 * face_h)), min(int(mouth_top) - 2, sy1 + int(0.06 * face_h))

        def accept(y, x):
            if not (x_lo <= x <= x_hi and y_lo2 <= y <= y_hi2):
                return False
            if abs(float(lum[y, x]) - skin_lum) <= SKIN_LUM and abs(float(rg[y, x]) - skin_rg) <= SKIN_RG:
                return False
            return float(lum[y, x]) <= skin_lum - 30

        region = _grow(seed, accept, radius=max(6, int(0.05 * face_h)))
        eroded = region.copy()
        ys, xs = np.where(region)
        for y, x in zip(ys.tolist(), xs.tolist()):
            if not region[max(0, y - 1):y + 2, max(0, x - 1):x + 2].all():
                eroded[y, x] = False
        if eroded.any():
            region = _grow(eroded, lambda y, x: region[y, x])
        return region

    left_t, right_t = thicken(left), thicken(right)
    # Brow/bang sheets often survive darkness checks; eye-shape rejects them here.
    if not (_eye_shape_ok(left_t)[0] and _eye_shape_ok(right_t)[0]):
        return None
    return [left_t, right_t]


def select(image, skin_point, face_box=None, expand=3, feather_radius=2, mouth_hair=False, mouth_seed_box=None, eye_search_boxes=None):
    im, rg, lum = _split(image)
    h, w = lum.shape
    if face_box is None:
        face_box = (0, 0, w - 1, h - 1)
    x0, y0, x1, y1 = face_box
    if not (0 <= x0 < x1 < w and 0 <= y0 < y1 < h):
        raise ValueError("Face box is outside the image")
    sx, sy = skin_point
    skin_rg, skin_lum, _median_rgb = _skin_reference(im, skin_point)
    skin_rgb = [int(v) for v in im[sy, sx]]

    def is_skin(y, x):
        return abs(float(lum[y, x]) - skin_lum) <= SKIN_LUM and abs(float(rg[y, x]) - skin_rg) <= SKIN_RG

    skin_mask = np.zeros_like(lum, dtype=bool)
    skin_mask[y0:y1 + 1, x0:x1 + 1] = (
        (np.abs(lum[y0:y1 + 1, x0:x1 + 1] - skin_lum) <= SKIN_LUM)
        & (np.abs(rg[y0:y1 + 1, x0:x1 + 1] - skin_rg) <= SKIN_RG)
    )

    lip_seed = np.zeros_like(skin_mask)
    lip_seed[y0:y1 + 1, x0:x1 + 1] = (
        (rg[y0:y1 + 1, x0:x1 + 1] >= skin_rg + LIP_RG)
        & (lum[y0:y1 + 1, x0:x1 + 1] > skin_lum - 110)
        & (lum[y0:y1 + 1, x0:x1 + 1] < skin_lum + 25)
    )
    if mouth_seed_box is not None:
        # A brown iris can be redder than cheek skin. An independently observed
        # native lip region constrains seeds only; it never supplies anchors or
        # relaxes eye-shape, skin, border, or later registration checks.
        ax, ay, bx, by = map(int, mouth_seed_box)
        if not (x0 <= ax < bx <= x1 and y0 <= ay < by <= y1):
            raise ValueError('Observed mouth seed box must lie inside the native face box')
        allowed = np.zeros_like(lip_seed)
        allowed[ay:by + 1, ax:bx + 1] = True
        lip_seed = allowed & (lip_seed | (lum < skin_lum - 35))

    def mouth_accept(y, x):
        if skin_mask[y, x] or not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        return float(rg[y, x]) >= skin_rg + 5 or float(lum[y, x]) < skin_lum - 35

    face_area = (x1 - x0 + 1) * (y1 - y0 + 1)
    face_h = y1 - y0
    mouth_parts = []
    for part in _components(_grow(lip_seed, mouth_accept)):
        if len(part) < 40 or len(part) > 0.15 * face_area:
            continue
        mask = _paint(lum.shape, part)
        if _touches_border(mask, face_box):
            continue
        bx0, by0, bx1, by1 = _bbox(mask)
        if bx1 - bx0 < by1 - by0:
            continue
        mouth_parts.append((float(rg[mask].mean()), int(mask.sum()), mask))
    if not mouth_parts:
        raise ValueError("No lip region is redder than this skin sample")
    # A small redder speck above the lips must not replace the larger lip.
    largest = max(item[1] for item in mouth_parts)
    mouth_parts = [item for item in mouth_parts if item[1] >= 0.25 * largest]
    mouth_parts.sort(reverse=True)
    mouth_mask = mouth_parts[0][2]
    # Lip corners stay on the red lip. Hair added below must not move them.
    lip_corner_mask = mouth_mask.copy()
    # Mustache and soul patch are their own dark-pixel polygons. The skin
    # between them and the lip stays, because that skin is the nose tip.
    hair_masks = []
    if mouth_hair:
        mx0, my0b, mx1, my1b = _bbox(mouth_mask)
        mouth_w = max(1, mx1 - mx0 + 1)
        reach_h = max(10, int(0.12 * mouth_w))
        # The mustache sits on the red lip and sticks out past the corners.
        # Measure from the lip corners, not from the mask top: the mask top
        # can already be the nose, and the ink then hides in the gap.
        left_c = _extreme(lip_corner_mask, True, -1)
        right_c = _extreme(lip_corner_mask, True, 1)
        corner_y = min(int(left_c[1]), int(right_c[1]))
        band_top = max(y0, corner_y - max(22, int(0.35 * mouth_w)))
        band_bot = min(y1, corner_y + 6)
        wing = max(24, int(0.42 * mouth_w))
        up_x0, up_x1 = int(left_c[0]) - wing, int(right_c[0]) + wing
        up = np.zeros_like(mouth_mask)
        _paint_lip_hair_rows(up, lum, range(band_top, band_bot + 1), up_x0, up_x1, skin_lum)
        up &= ~lip_corner_mask
        if int(up.sum()) >= 12:
            ux0, uy0, ux1, uy1 = _bbox(up)
            if ux1 - ux0 + 1 >= int(0.45 * mouth_w) and uy1 - uy0 + 1 <= max(28, int(0.4 * mouth_w)):
                hair_masks.append(up)
        inset = int(mouth_w * 0.28)
        dn_x0, dn_x1 = mx0 + inset, mx1 - inset
        if dn_x1 - dn_x0 >= 6:
            dn_rows = _first_hair_cluster_rows(
                lum, skin_lum, dn_x0, dn_x1, my1b + 1, min(y1, my1b + int(0.7 * mouth_w)), gap_limit=10
            )
            dn_rows = [y for y in dn_rows if 0 < y - my1b <= max(reach_h, int(0.45 * mouth_w))]
            dn = np.zeros_like(mouth_mask)
            _paint_lip_hair_rows(dn, lum, dn_rows, dn_x0, dn_x1, skin_lum)
            if int(dn.sum()) >= 8:
                hair_masks.append(dn)
    my0 = _bbox(mouth_mask)[1]

    dark = np.zeros_like(skin_mask)
    dark[y0:y1 + 1, x0:x1 + 1] = lum[y0:y1 + 1, x0:x1 + 1] <= skin_lum - EYE_DROP
    if eye_search_boxes is not None:
        if len(eye_search_boxes) != 2:
            raise ValueError('Observe exactly two native eye-opening search regions')
        eyes = []
        for box in eye_search_boxes:
            ax, ay, bx, by = map(int, box)
            if not (x0 <= ax < bx <= x1 and y0 <= ay < by < my0):
                raise ValueError('Observed eye search region must be inside this face and above the lips')
            seed = np.zeros_like(dark)
            seed[ay:by + 1, ax:bx + 1] = dark[ay:by + 1, ax:bx + 1]
            parts = _components(seed)
            if not parts:
                raise ValueError('Observed eye search region has no native ink')
            eyes.append(_paint(dark.shape, max(parts, key=len)))
    else:
        eyes = _find_eyes_from_dark(dark, skin_mask, face_box, my0)
    if len(eyes) < 2:
        eyes = _find_eyes_from_dark(_erode_1px(dark), skin_mask, face_box, my0)
    from_runs = False
    if len(eyes) < 2:
        eyes = _eyes_from_symmetric_runs(lum, rg, skin_lum, skin_rg, face_box, my0)
        if not eyes:
            raise ValueError("Need two eye openings separated from the eyebrow by skin")
        from_runs = True
    else:
        eyes = _choose_eye_pair(eyes, y1 - y0)

    def eye_accept(y, x):
        if eye_search_boxes is not None:
            ax, ay, bx, by = active_eye_box
            if not (ax <= x <= bx and ay <= y <= by):
                return False
        if skin_mask[y, x] or not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        return float(lum[y, x]) <= skin_lum - 30

    # Symmetric-run seeds are already the eye openings. Growing them reattaches side hair.
    grown = list(eyes) if from_runs else []
    for eye_index, eye in enumerate([] if from_runs else eyes):
        if eye_search_boxes is not None:
            active_eye_box = eye_search_boxes[eye_index]
        region = _grow(eye, eye_accept, radius=4)
        # A spike is a dark pixel that is no longer attached after a 1px opening.
        eroded = region.copy()
        ys, xs = np.where(region)
        for y, x in zip(ys.tolist(), xs.tolist()):
            if not region[max(0, y - 1):y + 2, max(0, x - 1):x + 2].all():
                eroded[y, x] = False
        if eroded.any():
            region = _grow(eroded, lambda y, x: region[y, x])
        grown.append(region)

    if not isinstance(expand, int) or not isinstance(feather_radius, int) or not 0 <= expand <= 8 or not 0 <= feather_radius <= 8:
        raise ValueError("Expand and feather are a few pixels, from 0 through 8")

    def side_points(mask, image_left):
        outer = _opening_outer(mask, -1 if image_left else 1)
        inner = _extreme(mask, True, 1 if image_left else -1)
        return {"outer": outer, "inner": inner}

    # Clear polygons expand past the stroke. Placement anchors stay on the
    # pre-expand color boundary of that same selection — one confirmed selection
    # owns both the erase region and the registration corners.
    reach = expand + feather_radius
    mouth_clear = dilate(mouth_mask, reach)
    eye_left = dilate(grown[0], reach)
    eye_right = dilate(grown[1], reach)
    # Shape gate before expand: bangs/brows/ear hair fail here even if dark enough.
    eye_shapes = _require_pair_eye_shapes(grown[0], grown[1])
    corner_mask = lip_corner_mask if mouth_hair else mouth_mask
    mouth_corners = [_extreme(corner_mask, True, -1), _extreme(corner_mask, True, 1)]
    eye_left_pts = side_points(grown[0], True)
    eye_right_pts = side_points(grown[1], False)
    target_eyes = [eye_left_pts["outer"], eye_right_pts["outer"]]
    return {
        "skinSample": {"point": [int(sx), int(sy)], "rgb": skin_rgb},
        "expandPixels": expand,
        "edgeFeatherPixels": feather_radius,
        "mouthClearPolygons": [_polygon(mouth_clear)] + [_polygon(dilate(extra, reach)) for extra in hair_masks],
        "eyeClearPolygons": [_polygon(eye_left), _polygon(eye_right)],
        "mouthCorners": mouth_corners,
        "targetMouthCorners": mouth_corners,
        "eyes": {"imageLeft": eye_left_pts, "imageRight": eye_right_pts},
        "targetEyeReferences": target_eyes,
        "eyeShapeAudit": eye_shapes,
        "anchorPolicy": "selection-boundary-v1",
        "nativeSearchRegions": {"mouth": mouth_seed_box, "eyes": eye_search_boxes},
        "scope": "One confirmed color selection owns the clear polygons and the mouth/outer-eye placement anchors. Corners stay on the pre-expand boundary; eye openings must keep eye-like shape (reject bang/brow/ear strips). Confirm on the unchanged image before filling or registering.",
    }


def _self_test():
    skin = (220, 170, 120)
    image = Image.new("RGB", (140, 90), skin)
    draw = ImageDraw.Draw(image)
    draw.rectangle((10, 0, 130, 8), fill=(40, 32, 28))
    draw.rectangle((24, 12, 48, 16), fill=(45, 36, 30))
    draw.rectangle((88, 12, 112, 16), fill=(45, 36, 30))
    draw.ellipse((26, 24, 50, 36), fill=(50, 36, 24))
    draw.ellipse((90, 24, 114, 36), fill=(50, 36, 24))
    draw.ellipse((48, 58, 96, 70), fill=(200, 110, 90))
    draw.rectangle((64, 48, 78, 52), fill=(230, 80, 80))
    result = select(image, (70, 46), (8, 0, 131, 85))
    im = np.asarray(image)
    mouth = result["mouthClearPolygons"][0]
    eyes = result["eyeClearPolygons"]
    assert _point_in(mouth, 72, 64), "mouth missed the redder lip"
    assert not _point_in(mouth, 70, 50), "a small redder speck replaced the lip"
    assert not _point_in(mouth, 72, 30), "mouth included an eye"
    assert _point_in(mouth, 72, 56), "expanded mouth did not cover the stroke just outside the lip"
    assert _point_in(eyes[0], 38, 30) and _point_in(eyes[1], 102, 30), "eyes missed the dark openings"
    assert not _point_in(eyes[0], 36, 14) and not _point_in(eyes[1], 100, 14), "eyebrow was selected"
    assert result["expandPixels"] == 3 and result["edgeFeatherPixels"] == 2
    block = np.zeros((30, 30), dtype=bool)
    block[10:20, 10:20] = True
    grown = dilate(block, 3)
    assert grown[8, 15] and not grown[4, 15], "expansion did not move the boundary by a few pixels"
    soft = feather_alpha(grown, 2)
    assert int(soft[15, 15]) >= 250, "feather changed the interior"
    assert 0 < int(soft[6, 15]) < 255, "feather did not soften the rim"
    assert im[46, 70].tolist() == list(skin)
    assert result["skinSample"]["point"] == [70, 46]
    # Ear/temple hair can sit as far from box-center as a real eye. Outer flanks
    # of skin must keep that dark strip from replacing the right opening.
    ear = Image.new("RGB", (200, 110), skin)
    ed = ImageDraw.Draw(ear)
    ed.ellipse((40, 30, 70, 48), fill=(50, 36, 24))
    ed.ellipse((100, 30, 130, 48), fill=(50, 36, 24))
    ed.rectangle((155, 20, 175, 70), fill=(40, 28, 22))
    ed.ellipse((70, 72, 120, 88), fill=(200, 110, 90))
    ear_sel = select(ear, (90, 60), (20, 10, 185, 100))
    assert _point_in(ear_sel["eyeClearPolygons"][1], 115, 39, ear.size), "right eye missed when an ear strip exists"
    assert not _point_in(ear_sel["eyeClearPolygons"][1], 165, 45, ear.size), "ear/temple hair replaced the right eye"
    assert ear_sel["eyes"]["imageRight"]["outer"][0] < 145, "right outer canthus landed on the ear"
    assert result.get("targetEyeReferences") == [
        result["eyes"]["imageLeft"]["outer"],
        result["eyes"]["imageRight"]["outer"],
    ], "placement anchors must come from the selection outers"
    assert result.get("anchorPolicy") == "selection-boundary-v1"
    # Tall temple strip and flat brow sheet are not eye openings.
    tall = np.zeros((40, 40), dtype=bool)
    tall[5:35, 18:22] = True
    ok, _, reason = _eye_shape_ok(tall)
    assert not ok and "taller" in reason, "tall hair strip passed as an eye"
    flat = np.zeros((40, 80), dtype=bool)
    flat[18:22, 5:75] = True
    ok, _, reason = _eye_shape_ok(flat)
    assert not ok and "flat" in reason, "brow/bang sheet passed as an eye"
    almond = np.zeros((40, 60), dtype=bool)
    for y in range(14, 28):
        for x in range(10, 50):
            if ((x - 30) / 18) ** 2 + ((y - 21) / 7) ** 2 <= 1:
                almond[y, x] = True
    ok, _, _ = _eye_shape_ok(almond)
    assert ok, "normal eye opening rejected by shape gate"
    # A catchlight splits one iris. The two eye-shaped halves are one opening.
    # The flat brow above stays out.
    split = Image.new("RGB", (160, 100), skin)
    sd = ImageDraw.Draw(split)
    sd.rectangle((18, 8, 58, 14), fill=(45, 36, 30))
    sd.rectangle((96, 8, 136, 14), fill=(45, 36, 30))
    sd.ellipse((22, 28, 62, 40), fill=(50, 36, 24))
    sd.rectangle((24, 40, 60, 46), fill=skin)
    sd.ellipse((22, 46, 62, 58), fill=(50, 36, 24))
    sd.ellipse((98, 28, 138, 40), fill=(50, 36, 24))
    sd.rectangle((100, 40, 136, 46), fill=skin)
    sd.ellipse((98, 46, 138, 58), fill=(50, 36, 24))
    sd.ellipse((50, 72, 110, 86), fill=(200, 110, 90))
    split_sel = select(split, (80, 66), (8, 0, 150, 96), expand=0, feather_radius=0)
    seyes = split_sel["eyeClearPolygons"]
    assert _point_in(seyes[0], 40, 34, split.size) and _point_in(seyes[0], 40, 52, split.size), "split iris was not one opening"
    assert _point_in(seyes[0], 40, 43, split.size), "catchlight stayed out of the opening"
    assert not _point_in(seyes[0], 38, 11, split.size), "brow joined the split iris"
    lash = np.zeros((40, 70), dtype=bool)
    for y in range(16, 28):
        for x in range(12, 50):
            if ((x - 30) / 16) ** 2 + ((y - 22) / 6) ** 2 <= 1:
                lash[y, x] = True
    lash[12:16, 8:15] = True
    canthus = _opening_outer(lash, -1)
    assert canthus[0] > 11, "lash tip became the outer canthus"
    assert 16 <= canthus[1] <= 28, "canthus left the opening"
    # Mustache and soul patch sit off the lip, across a skin gap. Nostrils above
    # that gap and jaw stubble below the next gap stay on the plate.
    beard = Image.new("RGB", (160, 150), skin)
    bd = ImageDraw.Draw(beard)
    bd.ellipse((30, 28, 58, 42), fill=(50, 36, 24))
    bd.ellipse((96, 28, 124, 42), fill=(50, 36, 24))
    bd.rectangle((70, 52, 78, 58), fill=(40, 32, 28))
    bd.rectangle((78, 52, 86, 58), fill=(40, 32, 28))
    bd.rectangle((52, 78, 108, 86), fill=(45, 36, 30))
    bd.ellipse((48, 96, 112, 112), fill=(200, 110, 90))
    bd.rectangle((70, 122, 90, 130), fill=(45, 36, 30))
    bd.rectangle((40, 142, 120, 148), fill=(40, 32, 28))
    beard_sel = select(beard, (24, 70), (8, 8, 150, 148), mouth_hair=True)
    bpolys = beard_sel["mouthClearPolygons"]
    bsize = beard.size

    def covered(x, y):
        return any(_point_in(poly, x, y, bsize) for poly in bpolys)

    assert covered(80, 104), "mouth missed the lip when hair is separated"
    assert covered(80, 82), "upper-lip mustache stayed outside the mouth clear"
    assert covered(80, 126), "soul patch stayed outside the mouth clear"
    assert not covered(74, 55), "nostril was cleared with the mustache"
    assert not covered(80, 145), "jaw stubble was cleared with the soul patch"
    notched = [[20, 40], [50, 18], [55, 46], [100, 22], [110, 55], [70, 78], [30, 70]]
    grown = expand_confirmed_mouth((140, 110), notched, 8)
    signs = []
    for i, (x1, y1) in enumerate(grown):
        x2, y2 = grown[(i + 1) % len(grown)]
        x3, y3 = grown[(i + 2) % len(grown)]
        turn = (x2 - x1) * (y3 - y2) - (y2 - y1) * (x3 - x2)
        if turn:
            signs.append(turn > 0)
    assert signs and (all(signs) or not any(signs)), "expanded mouth kept a notch"
    return {
        "passed": True,
        "checks": [
            "lip redder than skin",
            "two eyes",
            "eyebrow excluded",
            "expanded a few pixels",
            "rim feathered",
            "ear hair rejected",
            "selection owns anchors",
            "eye shape rejects brow/hair",
            "lip hair crosses the skin gap; nose and jaw stubble stay",
            "expanded mouth stays a shuttle",
        ],
    }


def _point_in(polygon, x, y, size=(160, 100)):
    probe = Image.new("L", size, 0)
    ImageDraw.Draw(probe).polygon([tuple(p) for p in polygon], fill=255)
    if not (0 <= x < probe.width and 0 <= y < probe.height):
        return False
    return probe.getpixel((x, y)) > 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--skin", help="x,y of healthy skin on this face")
    parser.add_argument("--face", help="x0,y0,x1,y1 search limit around the head")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--expand", type=int, default=3, help="pixels to grow the color region outward")
    parser.add_argument("--feather", type=int, default=2, help="pixels of soft rim outside that growth")
    parser.add_argument("--mouth-hair", action="store_true", help="include replaceable mustache/lip hair in the mouth clear")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(json.dumps(_self_test(), ensure_ascii=False))
        return
    if not args.image or not args.skin or not args.output:
        raise SystemExit("Need --image, --skin x,y and --output, or --self-test")
    skin = [int(v) for v in args.skin.split(",")]
    face = [int(v) for v in args.face.split(",")] if args.face else None
    result = select(Image.open(args.image), skin, face, args.expand, args.feather, mouth_hair=args.mouth_hair)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "output": str(args.output),
        "mouthCorners": result["mouthCorners"],
        "imageLeftOuter": result["eyes"]["imageLeft"]["outer"],
        "imageRightOuter": result["eyes"]["imageRight"]["outer"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
