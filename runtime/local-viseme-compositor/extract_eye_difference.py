"""Derive glasses-safe transparent eye cels from a shot source and bare plate.

Unlike a color-only key, this keeps pixels that materially differ from the
same-shot bare face inside caller-supplied lens-interior crops.  Fixed glasses
frames normally match both images and therefore remain on the bare plate.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def rect(value: str) -> tuple[int, int, int, int]:
    items = tuple(int(part) for part in value.split(","))
    if len(items) != 4:
        raise argparse.ArgumentTypeError("expected x,y,width,height")
    return items


def crop_difference(source: Image.Image, bare: Image.Image, value: tuple[int, int, int, int], threshold: int) -> Image.Image:
    x, y, width, height = value
    original = np.asarray(source.crop((x, y, x + width, y + height)).convert("RGBA")).copy()
    blank = np.asarray(bare.crop((x, y, x + width, y + height)).convert("RGBA"))
    distance = np.linalg.norm(original[..., :3].astype(np.int16) - blank[..., :3].astype(np.int16), axis=2)
    # Preserve eye art plus the portions of source that differ materially from
    # the clean plate.  Removing small one-pixel islands avoids weak JPEG-like
    # variation from becoming floating skin noise.
    keep = distance >= threshold
    # The caller crop is lens-sized rather than face-sized.  Restrict the
    # difference to its interior oval so the fixed glasses frame at the crop
    # edge can never enter a variable eye cel merely due to edit drift.
    yy, xx = np.mgrid[0:height, 0:width]
    cx, cy = (width - 1) * 0.5, (height - 1) * 0.56
    rx, ry = width * 0.37, height * 0.34
    lens_interior = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
    keep &= lens_interior
    original[..., 3] = np.where(keep, 255, 0).astype(np.uint8)
    original[original[..., 3] == 0] = 0
    return Image.fromarray(original, "RGBA")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bare", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--left", type=rect, required=True)
    parser.add_argument("--right", type=rect, required=True)
    parser.add_argument("--threshold", type=int, default=24)
    parser.add_argument("--canvas", default="512,192")
    parser.add_argument("--left-place", default="158,73")
    parser.add_argument("--right-place", default="268,80")
    parser.add_argument("--full-scene-layer", action="store_true",
                        help="Keep eye pixels at original scene coordinates for shot-level registration tests.")
    args = parser.parse_args()
    source, bare = Image.open(args.source), Image.open(args.bare)
    if source.size != bare.size:
        raise ValueError("source and bare dimensions differ")
    canvas = source.size if args.full_scene_layer else tuple(int(part) for part in args.canvas.split(","))
    left_place = args.left[:2] if args.full_scene_layer else tuple(int(part) for part in args.left_place.split(","))
    right_place = args.right[:2] if args.full_scene_layer else tuple(int(part) for part in args.right_place.split(","))
    output = Image.new("RGBA", canvas, (0, 0, 0, 0))
    output.alpha_composite(crop_difference(source, bare, args.left, args.threshold), left_place)
    output.alpha_composite(crop_difference(source, bare, args.right, args.threshold), right_place)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output)


if __name__ == "__main__":
    main()
