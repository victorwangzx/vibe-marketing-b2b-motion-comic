"""Extract skin-free, glasses-free paired eye cels from a real shot source.

The caller supplies two crops that sit wholly inside the glasses lenses; this
prevents fixed frames from entering variable eye states.  Only dark lashes /
iris and near-neutral sclera survive alpha cleanup.  The helper is for project
candidate tests, never a substitute for full-scene registration QA.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def rect(value: str) -> tuple[int, int, int, int]:
    numbers = tuple(int(item) for item in value.split(","))
    if len(numbers) != 4:
        raise argparse.ArgumentTypeError("expected x,y,width,height")
    return numbers


def part(image: Image.Image, source_rect: tuple[int, int, int, int]) -> Image.Image:
    x, y, width, height = source_rect
    crop = image.crop((x, y, x + width, y + height)).convert("RGBA")
    pixels = np.asarray(crop).copy()
    rgb = pixels[..., :3].astype(np.int16)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maximum, minimum = rgb.max(axis=2), rgb.min(axis=2)
    saturation = maximum - minimum
    # Lashes / iris / pupil: reject light warm skin, retain actual dark eye ink.
    dark = (maximum < 148) & (saturation > 10)
    # Sclera: near-neutral high-value pixels. Warm face skin has a materially
    # larger red-green and green-blue separation, so it does not enter the cel.
    # Eye white in these approved anime masters is near-neutral.  The former
    # 35-point warm-channel tolerance admitted peach facial skin under a lens,
    # which survives as an opaque rectangle when composited.  Keep only the
    # visibly neutral high-value pixels; low-saturation warm skin must stay
    # transparent even if it is bright.
    sclera = (red > 185) & (green > 180) & (blue > 170) & ((red - green) < 18) & ((green - blue) < 18)
    keep = dark | sclera
    pixels[..., 3] = np.where(keep, 255, 0).astype(np.uint8)
    pixels[pixels[..., 3] == 0] = 0
    return Image.fromarray(pixels, "RGBA")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--left", type=rect, required=True)
    parser.add_argument("--right", type=rect, required=True)
    parser.add_argument("--canvas", default="512,192")
    parser.add_argument("--left-place", default="171,80")
    parser.add_argument("--right-place", default="279,80")
    args = parser.parse_args()
    canvas = tuple(int(item) for item in args.canvas.split(","))
    left_place = tuple(int(item) for item in args.left_place.split(","))
    right_place = tuple(int(item) for item in args.right_place.split(","))
    source = Image.open(args.source).convert("RGBA")
    output = Image.new("RGBA", canvas, (0, 0, 0, 0))
    output.alpha_composite(part(source, args.left), left_place)
    output.alpha_composite(part(source, args.right), right_place)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output)


if __name__ == "__main__":
    main()
