"""Place one transparent feature cel into a same-size transparent scene layer."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def point(value: str) -> tuple[int, int]:
    x, y = (int(part) for part in value.split(","))
    return x, y


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene-reference", type=Path, required=True)
    parser.add_argument("--feature", type=Path, required=True)
    parser.add_argument("--xy", type=point, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scene = Image.open(args.scene_reference)
    feature = Image.open(args.feature).convert("RGBA")
    if args.scale != 1.0:
        feature = feature.resize((round(feature.width * args.scale), round(feature.height * args.scale)), Image.Resampling.LANCZOS)
    layer = Image.new("RGBA", scene.size, (0, 0, 0, 0))
    layer.alpha_composite(feature, args.xy)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    layer.save(args.output)


if __name__ == "__main__":
    main()
