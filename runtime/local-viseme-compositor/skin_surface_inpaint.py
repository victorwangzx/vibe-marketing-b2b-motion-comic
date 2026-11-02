"""Remove small facial drawings from a *copy* of a complete scene.

Fits the surrounding skin surface instead of diffusing dark eye/lip pixels into
the fill. The complete source scene is checksum-verified and never rewritten.
"""

from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def erase_feature(rgb: np.ndarray, polygon: list[list[int]], sample_pad: int = 16,
                  method: str = "surface", feather_mode: str = "hard-core"):
    height, width = rgb.shape[:2]
    mask_image = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask_image).polygon([tuple(p) for p in polygon], fill=255)
    mask_image = mask_image.filter(ImageFilter.MaxFilter(3))
    mask = np.asarray(mask_image) > 0
    ys, xs = np.where(mask)
    x0, x1 = max(0, xs.min() - sample_pad), min(width, xs.max() + sample_pad + 1)
    y0, y1 = max(0, ys.min() - sample_pad), min(height, ys.max() + sample_pad + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    local = rgb[y0:y1, x0:x1].astype(np.float64)
    local_mask = mask[y0:y1, x0:x1]
    if method == "harmonic":
        # For a small, high-contrast mouth region with uneven scene lighting,
        # use the immediate boundary as the color source instead of fitting one
        # smooth plane across the entire face.  Only the masked pixels change.
        fill = local.copy()
        for _ in range(640):
            neighbors = (np.roll(fill, 1, 0) + np.roll(fill, -1, 0)
                         + np.roll(fill, 1, 1) + np.roll(fill, -1, 1)) * .25
            fill[local_mask] = neighbors[local_mask]
    elif method == "surface":
        red, green, blue = local[:, :, 0], local[:, :, 1], local[:, :, 2]
        skin = (~local_mask) & (red > 150) & (green > 100) & (blue > 55) & (red > green + 28) & (green > blue + 22)
        if skin.sum() < 80:
            raise ValueError(f"Not enough surrounding skin: {polygon}, {skin.sum()}")
        cx, cy = xs.mean(), ys.mean()
        u, v = (xx - cx) / 30.0, (yy - cy) / 30.0
        design = np.stack([np.ones_like(u), u, v, u * v, u * u, v * v], axis=-1)
        features = design[skin]
        # Clip high-contrast wrinkles/nose/hair outliers before final fit.
        values = local[skin]
        median = np.median(values, axis=0)
        good = np.linalg.norm(values - median, axis=1) < 42
        if good.sum() < 60:
            good = np.ones(len(values), dtype=bool)
        coeff = np.linalg.lstsq(features[good], values[good], rcond=None)[0]
        fill = np.clip(design @ coeff, 0, 255)
    else:
        raise ValueError(f"Unknown inpaint method: {method}")
    # The mask is entirely inside the user's facial feature only. Feathering
    # prevents a hard plate; it does not introduce skin in the cel.
    if feather_mode == "soft-boundary":
        # Explicitly selected for masks with a skin-only guard band. Preserve
        # surrounding shading rather than making a hard polygonal color patch.
        feather = np.asarray(mask_image.filter(ImageFilter.GaussianBlur(4.0)), dtype=np.float64)[y0:y1, x0:x1] / 255.0
    else:
        feather = np.asarray(mask_image.filter(ImageFilter.GaussianBlur(1.1)), dtype=np.float64)[y0:y1, x0:x1] / 255.0
        feather = np.maximum(feather, local_mask.astype(np.float64))
    rgb[y0:y1, x0:x1] = np.uint8(np.clip(local * (1 - feather[..., None]) + fill * feather[..., None], 0, 255))
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def main():
    source = Path(sys.argv[1])
    spec = json.loads(Path(sys.argv[2]).read_text())
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    image = Image.open(source).convert("RGB")
    rgb = np.array(image)
    removed = []
    for feature in spec["features"]:
        box = erase_feature(rgb, feature["polygon"], feature.get("samplePad", 16),
                            feature.get("method", "surface"))
        removed.append({"name": feature["name"], "box": box})
    result = out / "bare-face.png"
    Image.fromarray(rgb).save(result)
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Complete source scene changed")
    if Image.open(result).size != image.size:
        raise RuntimeError("Bare-face geometry changed")
    manifest = {
        "schemaVersion": "2.0", "status": "candidate-awaiting-composite-proof",
        "sourceCompleteScene": str(source.resolve()), "sourceCompleteSceneSha256": digest,
        "productionBareFace": str(result.resolve()),
        "productionBareFaceSha256": hashlib.sha256(result.read_bytes()).hexdigest(),
        "sceneSize": list(image.size), "role": spec["role"], "angle": spec["angle"],
        "erasedOriginalFeatures": removed, "anchors": spec["anchors"],
        "coordinateSystem": "full source-scene pixels, origin top-left; anchors name eye-pair/mouth center",
    }
    (out / "registration.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(result)


if __name__ == "__main__":
    main()
