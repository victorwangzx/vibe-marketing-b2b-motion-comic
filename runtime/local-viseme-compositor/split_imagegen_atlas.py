"""Split approved-direction mouth/eye atlases into transparent feature-only cels.

This is a deterministic packaging helper, not an artistic generator. It preserves
source pixels and removes only nearly invisible alpha residue. The resulting
cels remain candidates until a full-scene bare-face composite is inspected.
"""

from pathlib import Path
import json
import sys
from PIL import Image, ImageDraw


def split(source: Path, destination: Path, names: list[str], cuts: list[int], canvas: tuple[int, int]):
    image = Image.open(source).convert("RGBA")
    if cuts[-1] != image.width or len(cuts) != len(names) + 1:
        raise ValueError(f"Bad cuts for {source}: {image.size}, {cuts}")
    destination.mkdir(parents=True, exist_ok=True)
    records = []
    for index, name in enumerate(names):
        cell = image.crop((cuts[index], 0, cuts[index + 1], image.height))
        alpha = cell.getchannel("A")
        alpha = alpha.point(lambda value: 0 if value < 24 else value)
        cell.putalpha(alpha)
        bbox = alpha.getbbox()
        if not bbox:
            raise ValueError(f"Empty cell {name} in {source}")
        art = cell.crop(bbox)
        margin = 20
        usable = (canvas[0] - 2 * margin, canvas[1] - 2 * margin)
        factor = min(usable[0] / art.width, usable[1] / art.height, 1.0)
        size = (round(art.width * factor), round(art.height * factor))
        art = art.resize(size, Image.Resampling.LANCZOS)
        result = Image.new("RGBA", canvas, (0, 0, 0, 0))
        offset = ((canvas[0] - size[0]) // 2, (canvas[1] - size[1]) // 2)
        result.alpha_composite(art, offset)
        target = destination / f"{name}.png"
        result.save(target)
        records.append({"state": name, "file": str(target), "contentSize": size})
    return records


def main():
    role = Path(sys.argv[1])
    angle = sys.argv[2]
    mouth_source = Path(sys.argv[3])
    eye_source = Path(sys.argv[4])
    root = role / "facial-features-v1.2" / angle
    mouth = split(mouth_source, root / "mouth", ["REST", "MBP", "AH", "EE", "O"],
                  [0, 480, 930, 1300, 1830, 2172], (512, 256))
    eye_width = Image.open(eye_source).width
    eyes = split(eye_source, root / "eyes", ["OPEN", "HALF", "CLOSED"],
                 [0, round(eye_width / 3), round(2 * eye_width / 3), eye_width], (768, 256))
    sheet = Image.new("RGB", (1536, 960), "#ded9ce")
    draw = ImageDraw.Draw(sheet)
    for n, record in enumerate(eyes):
        cel = Image.open(record["file"]).convert("RGBA")
        cel.thumbnail((480, 175))
        x = n * 512 + (512 - cel.width) // 2
        sheet.paste(cel, (x, 30), cel)
        draw.text((n * 512 + 20, 230), f"eyes/{record['state']}", fill="#27221e")
    for n, record in enumerate(mouth):
        cel = Image.open(record["file"]).convert("RGBA")
        cel.thumbnail((480, 255))
        col, row = n % 3, n // 3
        x = col * 512 + (512 - cel.width) // 2
        y = 300 + row * 320
        sheet.paste(cel, (x, y), cel)
        draw.text((col * 512 + 20, y + 260), f"mouth/{record['state']}", fill="#27221e")
    sheet.save(root / "contact.png")
    manifest = {
        "schemaVersion": "1.0",
        "role": role.name,
        "angle": angle,
        "status": "candidate-awaiting-in-scene-proof",
        "sourceCharacterMaster": str(next(role.glob("*角色母版*v1*.png"))),
        "mouthSourceAtlas": str(mouth_source),
        "eyeSourceAtlas": str(eye_source),
        "transparentFeatureOnly": True,
        "doNotUseAsSkinPatch": True,
        "noProfileInThisVersion": True,
        "mouth": mouth,
        "eyes": eyes,
    }
    (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(root)


if __name__ == "__main__":
    main()
