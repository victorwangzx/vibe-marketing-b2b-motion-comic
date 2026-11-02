"""Extract skin-free ink/lip pixels from a role-specific facial reference cell.

This helper is intentionally conservative: it removes skin, background and
portrait structure, retaining only dark linework/facial hair and saturated
red lip pixels. It produces a *test component*, never a released library on
its own. A scene proof must reject any remaining skin halo or identity drift.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def parse_box(value: str) -> tuple[int, int, int, int]:
    values = tuple(int(x) for x in value.split(","))
    if len(values) != 4:
        raise argparse.ArgumentTypeError("box must be x,y,width,height")
    return values


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--box", required=True, type=parse_box)
    parser.add_argument("--canvas", default="1024,512")
    args = parser.parse_args()
    canvas = tuple(int(x) for x in args.canvas.split(","))
    x, y, width, height = args.box
    image = Image.open(args.source).convert("RGBA").crop((x, y, x + width, y + height))
    pixels = np.asarray(image).copy()
    rgb = pixels[..., :3].astype(np.int16)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maximum = rgb.max(axis=2)
    minimum = rgb.min(axis=2)
    saturation = maximum - minimum

    # Keep only genuinely dark linework / moustache / oral cavity.  The earlier
    # 165 threshold admitted warm facial shadows from anime skin rendering;
    # their pixels are not valid mouth components.
    ink = (maximum < 130) & (saturation > 14)
    # Lip paint differs from the warm peach skin not merely by redness, but by
    # having a sufficiently cool blue component.  This rejects orange/brown
    # cheek and chin shading while retaining pink-red lips.
    lip = (
        (red > 120)
        & (green < 145)
        & (blue > 52)
        & (red - green > 34)
        & (blue > green * 0.42)
    )
    keep = ink | lip
    pixels[..., 3] = np.where(keep, pixels[..., 3], 0).astype(np.uint8)
    pixels[pixels[..., 3] == 0] = 0
    component = Image.fromarray(pixels, "RGBA")
    bbox = component.getchannel("A").getbbox()
    if not bbox:
        raise ValueError("selection retained no pixels")
    component = component.crop(bbox)
    max_width, max_height = canvas[0] - 96, canvas[1] - 96
    scale = min(max_width / component.width, max_height / component.height, 1.0)
    component = component.resize((round(component.width * scale), round(component.height * scale)), Image.Resampling.LANCZOS)
    result = Image.new("RGBA", canvas, (0, 0, 0, 0))
    result.alpha_composite(component, ((canvas[0] - component.width) // 2, (canvas[1] - component.height) // 2))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.save(args.output)


if __name__ == "__main__":
    main()
