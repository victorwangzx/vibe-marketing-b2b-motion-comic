"""Derive a scene-registered transparent mouth/facial-hair layer.

The source and bare plate must be pixel-aligned versions of the same shot.
Unlike a color key, this keeps the source's changing mouth, moustache and chin
stubble together, while excluding the fixed face, head and background.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def rect(value: str) -> tuple[int, int, int, int]:
    parts = tuple(int(item) for item in value.split(","))
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("expected x,y,width,height")
    return parts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--bare", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--box", required=True, type=rect)
    parser.add_argument("--threshold", type=int, default=22)
    parser.add_argument("--full-scene-layer", action="store_true")
    args = parser.parse_args()

    source = Image.open(args.source).convert("RGBA")
    bare = Image.open(args.bare).convert("RGBA")
    if source.size != bare.size:
        raise ValueError("source and bare plate dimensions differ")
    x, y, width, height = args.box
    if x < 0 or y < 0 or x + width > source.width or y + height > source.height:
        raise ValueError("mouth box exceeds source dimensions")

    original = np.asarray(source.crop((x, y, x + width, y + height))).copy()
    blank = np.asarray(bare.crop((x, y, x + width, y + height)))
    distance = np.linalg.norm(original[..., :3].astype(np.int16) - blank[..., :3].astype(np.int16), axis=2)
    # A larger connected mouth/facial-hair box is intentional: the moustache
    # and chin stubble are part of every mouth articulation, never a fixed
    # layer underneath it.
    keep = distance >= args.threshold
    original[..., 3] = np.where(keep, 255, 0).astype(np.uint8)
    original[original[..., 3] == 0] = 0
    feature = Image.fromarray(original, "RGBA")

    if args.full_scene_layer:
        result = Image.new("RGBA", source.size, (0, 0, 0, 0))
        result.alpha_composite(feature, (x, y))
    else:
        result = feature
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.save(args.output)


if __name__ == "__main__":
    main()
