"""Create a shot-level transparent-mouth contact sheet without altering its source.

This is a diagnostic helper for mouth registration before eye assets are ready.
It takes a prepared bare plate, composites named RGBA mouth cels at one fixed
anchor, and saves full-size frames plus readable face crops for review.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


def point(value: str) -> tuple[int, int]:
    x, y = (int(part) for part in value.split(","))
    return x, y


def box(value: str) -> tuple[int, int, int, int]:
    x, y, width, height = (int(part) for part in value.split(","))
    return x, y, width, height


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bare", type=Path, required=True)
    parser.add_argument("--mouth-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--xy", type=point, required=True)
    parser.add_argument("--scale", type=float, required=True)
    parser.add_argument("--crop", type=box, required=True)
    parser.add_argument("--states", default="REST,AH,EE,O,U")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    base = Image.open(args.bare).convert("RGBA")
    states = [state.strip() for state in args.states.split(",")]
    x, y, width, height = args.crop
    contact = Image.new("RGB", (width * min(3, len(states)), (height + 28) * ((len(states) + 2) // 3)), "#e8e1d5")
    records = []
    for index, state in enumerate(states):
        mouth = Image.open(args.mouth_dir / f"{state}.png").convert("RGBA")
        mouth = mouth.resize((round(mouth.width * args.scale), round(mouth.height * args.scale)), Image.Resampling.LANCZOS)
        frame = base.copy()
        frame.alpha_composite(mouth, args.xy)
        full_path = args.out / f"composited-{state}.png"
        frame.convert("RGB").save(full_path)
        tile = frame.crop((x, y, x + width, y + height)).convert("RGB")
        col, row = index % 3, index // 3
        contact.paste(tile, (col * width, row * (height + 28)))
        ImageDraw.Draw(contact).text((col * width + 8, row * (height + 28) + height + 5), state, fill="#25211f")
        records.append({"state": state, "frame": str(full_path), "mouthCel": str(args.mouth_dir / f"{state}.png")})
    contact.save(args.out / "mouth-contact.png")
    (args.out / "mouth-registration.json").write_text(json.dumps({
        "schemaVersion": "1.0", "bare": str(args.bare), "mouthDirectory": str(args.mouth_dir),
        "celTopLeft": list(args.xy), "scale": args.scale,
        "crop": [x, y, width, height], "states": records,
    }, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
