"""Package individually generated, master-locked RGBA mouth/eye art by angle.

No background or skin from the source master is included. The output remains
candidate until shot-specific bare-face registration and normal-speed proof QA.
"""

from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image, ImageDraw


MOUTH_NAMES = ("REST", "MBP", "AH", "EE", "O", "U")
EYE_NAMES = ("OPEN", "HALF", "CLOSED")


def normalize(source: Path, canvas: tuple[int, int], target_width: int, cut_source_y=None):
    image = Image.open(source).convert("RGBA")
    array = np.array(image)
    alpha = array[:, :, 3]
    alpha[alpha < 20] = 0
    if cut_source_y is not None:
        alpha[int(cut_source_y):] = 0
    valid = alpha > 30
    ys, xs = np.where(valid)
    if not len(xs):
        raise ValueError(f"No visible feature in {source}")
    crop = Image.fromarray(array).crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    height = round(crop.height * target_width / crop.width)
    if height >= canvas[1] - 24:
        raise ValueError(f"Feature exceeds canvas height: {source}, {height}")
    art = crop.resize((target_width, height), Image.Resampling.LANCZOS)
    output = Image.new("RGBA", canvas, (0, 0, 0, 0))
    output.alpha_composite(art, ((canvas[0] - target_width) // 2, (canvas[1] - height) // 2))
    return output


def main():
    config = json.loads(Path(sys.argv[1]).read_text())
    role = Path(config["roleDirectory"]).resolve()
    root = role / config["libraryVersion"] / config["angle"]
    root.mkdir(parents=True, exist_ok=True)
    master = Path(config["characterMaster"]).resolve()
    records = {}
    for category, names, canvas in (("mouth", MOUTH_NAMES, (512, 256)),
                                    ("eyes", EYE_NAMES, (768, 256))):
        folder = root / category
        folder.mkdir(exist_ok=True)
        records[category] = {}
        for name in names:
            source_key = config[category][name]
            source = Path(source_key["source"]).resolve()
            output = normalize(source, canvas, source_key["width"], source_key.get("cutSourceY"))
            target = folder / f"{name}.png"
            output.save(target)
            records[category][name] = {"path": str(target), "source": str(source),
                                       "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                                       "targetWidth": source_key["width"]}
    # This is a visual index, not a substitute for full-scene composite checks.
    contact = Image.new("RGB", (1536, 960), "#dfdad1")
    draw = ImageDraw.Draw(contact)
    for index, name in enumerate(EYE_NAMES):
        art = Image.open(root / "eyes" / f"{name}.png").convert("RGBA")
        art.thumbnail((490, 230))
        x = index * 512 + (512 - art.width) // 2
        contact.paste(art, (x, 18), art)
        draw.text((index * 512 + 12, 250), f"eyes/{name}", fill="#29231f")
    for index, name in enumerate(MOUTH_NAMES):
        art = Image.open(root / "mouth" / f"{name}.png").convert("RGBA")
        x, y = index % 3 * 512, 310 + index // 3 * 320
        contact.paste(art, (x, y), art)
        draw.text((x + 12, y + 270), f"mouth/{name}", fill="#29231f")
    contact.save(root / "contact.png")
    manifest = {
        "schemaVersion": "1.0", "role": role.name, "angle": config["angle"],
        "version": config["libraryVersion"], "status": "candidate-shot-proof-required",
        "characterMaster": str(master),
        "characterMasterSha256": hashlib.sha256(master.read_bytes()).hexdigest(),
        "transparentFeatureOnly": True, "noSkinHeadCostumeOrBackground": True,
        "canonicalOrientation": config["canonicalOrientation"],
        "mouthCanvas": [512, 256], "eyesCanvas": [768, 256],
        "states": records,
    }
    (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(root)


if __name__ == "__main__":
    main()
