"""Create candidate HALF/CLOSED eye cels from a locked OPEN-eye cel.

This performs a constrained 2D cleanup only: all geometry is supplied as
explicit eye corners from the approved open cel; it does not generate a face,
glasses, skin or background.  Outputs remain candidates pending same-scale
master comparison and a real-scene blink proof.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def curve(draw: ImageDraw.ImageDraw, p0, p1, p2, p3, color, width, scale):
    points = []
    for step in range(25):
        t = step / 24
        u = 1 - t
        points.append((round((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]) * scale),
                       round((u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]) * scale)))
    draw.line(points, fill=color, width=round(width * scale), joint="curve")


def cel(size: tuple[int, int], state: str, corners: list[tuple[int, int]]) -> Image.Image:
    if state not in {"HALF", "CLOSED"}:
        raise ValueError(state)
    scale = 4
    layer = Image.new("RGBA", (size[0] * scale, size[1] * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    ink = (66, 47, 39, 255)
    warm_lower = (112, 77, 62, 255)
    iris = (89, 58, 45, 255)
    sclera = (248, 238, 217, 255)
    for left, right in zip(corners[::2], corners[1::2]):
        lx, ly, rx, ry = *left, *right
        cx = (lx + rx) / 2
        if state == "CLOSED":
            curve(draw, (lx, ly), (lx + (rx-lx)*.30, ly+6), (rx-(rx-lx)*.30, ry+6), (rx, ry), ink, 2.3, scale)
            continue
        # Restrained half blink: a narrow, source-anchored eye aperture.  The
        # eye corners remain fixed; only the lids/iris visibility changes.
        top_y, bottom_y = ly-2, ly+8
        polygon = [(round(lx*scale), round(ly*scale)), (round((lx+rx)*.5*scale), round(top_y*scale)),
                   (round(rx*scale), round(ry*scale)), (round((lx+rx)*.5*scale), round(bottom_y*scale))]
        draw.polygon(polygon, fill=sclera)
        draw.ellipse((round((cx-4)*scale), round((ly+1)*scale), round((cx+4)*scale), round((ly+9)*scale)), fill=iris)
        curve(draw, (lx, ly), (lx+(rx-lx)*.30, top_y), (rx-(rx-lx)*.30, top_y), (rx, ry), ink, 2.4, scale)
        curve(draw, (lx, ly+1), (lx+(rx-lx)*.30, bottom_y), (rx-(rx-lx)*.30, bottom_y), (rx, ry+1), warm_lower, 1.1, scale)
    return layer.resize(size, Image.Resampling.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", required=True, type=Path)
    parser.add_argument("--state", required=True, choices=("HALF", "CLOSED"))
    parser.add_argument("--corners", required=True, help="lx,ly,rx,ry,lx,ly,rx,ry")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    nums = [int(v) for v in args.corners.split(",")]
    if len(nums) != 8:
        raise ValueError("need two left/right corner pairs")
    corners = [tuple(nums[index:index+2]) for index in range(0, 8, 2)]
    size = Image.open(args.open).convert("RGBA").size
    output = cel(size, args.state, corners)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output)


if __name__ == "__main__":
    main()
