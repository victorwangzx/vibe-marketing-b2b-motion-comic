"""Render a compact QA contact sheet from full-scene transparent feature layers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True,
                        help="JSON list of {label, layers:[absolute-or-relative paths]}")
    parser.add_argument("--crop", required=True, help="x,y,width,height")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    x, y, width, height = (int(item) for item in args.crop.split(","))
    base = Image.open(args.base).convert("RGBA")
    cases = json.loads(args.cases.read_text())
    columns = 3
    rows = (len(cases) + columns - 1) // columns
    contact = Image.new("RGB", (width * columns, (height + 28) * rows), "#e8e1d5")
    draw = ImageDraw.Draw(contact)
    for index, case in enumerate(cases):
        frame = base.copy()
        for layer_path in case["layers"]:
            layer = Image.open(layer_path).convert("RGBA")
            if layer.size != frame.size:
                raise ValueError(f"layer size mismatch: {layer_path}")
            frame.alpha_composite(layer)
        col, row = index % columns, index // columns
        contact.paste(frame.crop((x, y, x + width, y + height)).convert("RGB"), (col * width, row * (height + 28)))
        draw.text((col * width + 8, row * (height + 28) + height + 5), case["label"], fill="#25211f")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    contact.save(args.output)


if __name__ == "__main__":
    main()
