"""Make a shot-specific bare-face image, registration and visual contact sheet.

The complete scene is never modified.  This utility deliberately accepts the
project scene, role library and local feature coordinates as explicit CLI
arguments so a new project can use its own actual scene instead of inheriting
another project's geometry.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def box(value: str) -> tuple[int, int, int, int]:
    parts = tuple(int(x.strip()) for x in value.split(','))
    if len(parts) != 4 or parts[0] >= parts[2] or parts[1] >= parts[3]:
        raise argparse.ArgumentTypeError('mask must be x0,y0,x1,y1')
    return parts


def point(value: str) -> tuple[int, int]:
    parts = tuple(int(x.strip()) for x in value.split(','))
    if len(parts) != 2:
        raise argparse.ArgumentTypeError('point must be x,y')
    return parts


def erase_ellipse(image: Image.Image, value: tuple[int, int, int, int]) -> None:
    """Diffuse only the selected original-feature pixels from nearby skin."""
    x0, y0, x1, y1 = value
    margin = 8
    left, top = max(0, x0 - margin), max(0, y0 - margin)
    right, bottom = min(image.width, x1 + margin), min(image.height, y1 + margin)
    roi = np.asarray(image.crop((left, top, right, bottom))).astype(np.float32)
    h, w = roi.shape[:2]
    local = (x0 - left, y0 - top, x1 - left, y1 - top)
    mask_image = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask_image).ellipse(local, fill=255)
    mask = np.asarray(mask_image) > 0
    filled = roi.copy()
    for _ in range(420):
        neighbours = (np.roll(filled, 1, 0) + np.roll(filled, -1, 0)
                      + np.roll(filled, 1, 1) + np.roll(filled, -1, 1)) * .25
        filled[mask] = neighbours[mask]
    # Only the ellipse may change.  Pasting the whole padded ROI would blur
    # glasses, nose contours and adjacent scene pixels outside the mask.
    image.paste(Image.fromarray(np.uint8(np.clip(filled, 0, 255))), (left, top), mask_image)


def place(frame: Image.Image, asset: Path, xy: tuple[int, int], scale: float) -> None:
    cel = Image.open(asset).convert('RGBA')
    cel = cel.resize((round(cel.width * scale), round(cel.height * scale)), Image.Resampling.LANCZOS)
    frame.alpha_composite(cel, xy)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--scene', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--role', required=True)
    parser.add_argument('--angle', required=True)
    parser.add_argument('--library', type=Path, required=True)
    parser.add_argument('--mask', type=box, action='append', default=[])
    parser.add_argument('--bare-input', type=Path, help='Approved shot-specific bare plate; skips local erasure.')
    parser.add_argument('--eyes-xy', type=point, required=True)
    parser.add_argument('--mouth-xy', type=point, required=True)
    parser.add_argument('--eyes-scale', type=float, required=True)
    parser.add_argument('--mouth-scale', type=float, required=True)
    parser.add_argument('--crop', type=box, required=True)
    args = parser.parse_args()

    if not args.mask and not args.bare_input:
        parser.error('supply one or more --mask values or --bare-input')
    source_hash = digest(args.scene)
    complete = Image.open(args.scene).convert('RGB')
    bare = Image.open(args.bare_input).convert('RGB') if args.bare_input else complete.copy()
    if bare.size != complete.size:
        raise ValueError('bare-input must match the complete scene size')
    for item in args.mask:
        erase_ellipse(bare, item)
    args.out.mkdir(parents=True, exist_ok=True)
    bare_path = args.out / 'bare-face.png'
    bare.save(bare_path)
    assert digest(args.scene) == source_hash, 'source scene was modified'
    assert Image.open(bare_path).size == complete.size, 'bare scene size changed'

    registration = {
        'schemaVersion': '1.2',
        'coordinateSystem': 'source-scene pixels; origin top-left; feature xy is transparent-cel canvas top-left',
        'sceneSize': [complete.width, complete.height],
        'sourceCompleteScene': str(args.scene),
        'sourceCompleteSceneSha256': source_hash,
        'productionBareFace': str(bare_path),
        'productionBareFaceSha256': digest(bare_path),
        'role': args.role, 'angle': args.angle,
        'featureLibrary': str(args.library),
        'erasedOriginalFeatures': args.mask,
        'bareInput': str(args.bare_input) if args.bare_input else None,
        'bareInputSha256': digest(args.bare_input) if args.bare_input else None,
        'eyes': {'xy': args.eyes_xy, 'scale': args.eyes_scale},
        'mouth': {'xy': args.mouth_xy, 'scale': args.mouth_scale},
        'neverModifyOriginalScene': True,
    }
    (args.out / 'registration.json').write_text(json.dumps(registration, ensure_ascii=False, indent=2))

    cases = [('REST', 'OPEN'), ('AH', 'OPEN'), ('EE', 'OPEN'), ('O', 'OPEN'), ('REST', 'HALF'), ('REST', 'CLOSED')]
    crop_w, crop_h = args.crop[2] - args.crop[0], args.crop[3] - args.crop[1]
    sheet = Image.new('RGB', (crop_w * 3, (crop_h + 30) * 2), '#eee5d8')
    for index, (mouth, eyes) in enumerate(cases):
        frame = bare.convert('RGBA')
        place(frame, args.library / 'eyes' / f'{eyes}.png', args.eyes_xy, args.eyes_scale)
        place(frame, args.library / 'mouth' / f'{mouth}.png', args.mouth_xy, args.mouth_scale)
        tile = frame.crop(args.crop).convert('RGB')
        x, y = index % 3 * crop_w, index // 3 * (crop_h + 30)
        sheet.paste(tile, (x, y))
        ImageDraw.Draw(sheet).text((x + 8, y + crop_h + 6), f'{mouth} / {eyes}', fill='#25211f')
        if index == 0:
            frame.convert('RGB').save(args.out / 'composited-rest-open.png')
    sheet.save(args.out / 'contact.png')


if __name__ == '__main__':
    main()
