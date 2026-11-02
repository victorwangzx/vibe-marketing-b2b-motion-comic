"""Draw a conservative rounded-mouth candidate while preserving source facial hair.

This is a local 2D cleanup helper for a character master that does not include
every Mandarin viseme.  It never creates a head, skin, background or new
facial-hair design: the moustache and lower-lip stubble are copied from the
approved REST cel, then scaled with the mouth aperture.  The output is a
candidate and requires master comparison plus real-shot proof.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def overlay_scaled(base: Image.Image, source: Image.Image, box: tuple[int, int, int, int], scale: float, y: int) -> None:
    crop = source.crop(box)
    alpha = crop.getchannel("A")
    bounds = alpha.getbbox()
    if not bounds:
        return
    crop = crop.crop(bounds)
    width = max(1, round(crop.width * scale))
    height = max(1, round(crop.height * scale))
    crop = crop.resize((width, height), Image.Resampling.LANCZOS)
    base.alpha_composite(crop, ((base.width - width) // 2, y))


def rounded_cel(rest: Image.Image, state: str) -> Image.Image:
    if state not in {"O", "U"}:
        raise ValueError("state must be O or U")
    output = Image.new("RGBA", rest.size, (0, 0, 0, 0))
    # Source-derived hair groups from the REST cel.  The original positive
    # strokes are retained; only their local spacing follows the rounded lips.
    factor = 0.56 if state == "O" else 0.42
    overlay_scaled(output, rest, (185, 91, 326, 121), factor, 98)
    overlay_scaled(output, rest, (215, 138, 300, 166), factor, 145)

    scale = 4
    lips = Image.new("RGBA", (rest.width * scale, rest.height * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(lips)
    if state == "O":
        outer = (242 * scale, 117 * scale, 270 * scale, 145 * scale)
        inner = (247 * scale, 122 * scale, 265 * scale, 140 * scale)
        tongue = (250 * scale, 133 * scale, 262 * scale, 140 * scale)
    else:
        outer = (247 * scale, 120 * scale, 265 * scale, 141 * scale)
        inner = (251 * scale, 124 * scale, 261 * scale, 138 * scale)
        tongue = (253 * scale, 132 * scale, 259 * scale, 138 * scale)
    # Colors are sampled from Victor's approved master-derived REST cel:
    # muted rose lip rim, warm dark oral ink and restrained tongue highlight.
    draw.ellipse(outer, fill=(142, 74, 65, 255), outline=(67, 42, 35, 255), width=2 * scale)
    draw.ellipse(inner, fill=(64, 40, 35, 255))
    draw.ellipse(tongue, fill=(177, 98, 88, 255))
    lips = lips.resize(rest.size, Image.Resampling.LANCZOS)
    output.alpha_composite(lips)
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rest", required=True, type=Path)
    parser.add_argument("--state", required=True, choices=("O", "U"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rest = Image.open(args.rest).convert("RGBA")
    result = rounded_cel(rest, args.state)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.save(args.output)


if __name__ == "__main__":
    main()
