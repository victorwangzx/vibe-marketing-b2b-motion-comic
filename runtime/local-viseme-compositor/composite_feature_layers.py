"""Composite one or more same-size transparent scene feature layers for QA."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--layer", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    frame = Image.open(args.base).convert("RGBA")
    for path in args.layer:
        layer = Image.open(path).convert("RGBA")
        if layer.size != frame.size:
            raise ValueError(f"Layer size mismatch: {path}: {layer.size} vs {frame.size}")
        frame.alpha_composite(layer)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.convert("RGB").save(args.output)


if __name__ == "__main__":
    main()
