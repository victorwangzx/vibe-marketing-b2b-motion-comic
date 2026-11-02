"""Crop ImageGen feature bands without redrawing or upscaling their pixels.

Config supplies exact source boxes and anatomy anchors. Alpha cleanup removes
only low-opacity residue; visual scene validation remains mandatory.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    spec = json.loads(args.config.read_text())
    source = Path(spec["source"])
    atlas = Image.open(source).convert("RGBA")
    root = Path(spec["output"])
    root.mkdir(parents=True, exist_ok=True)
    records = []
    proof = Image.new("RGB", (spec["canvas"][0], spec["canvas"][1] * len(spec["states"])), "#eee3d3")
    for index, state in enumerate(spec["states"]):
        state_source = Path(state.get("source", source))
        state_atlas = Image.open(state_source).convert("RGBA") if state_source != source else atlas
        box = state["sourceBox"]
        art = state_atlas.crop(box)
        a = np.array(art)
        cutoff = spec.get("alphaCutoff", 0)
        a[a[:, :, 3] < cutoff] = 0
        art = Image.fromarray(a)
        raw_bbox = art.getchannel("A").getbbox()
        resized = "resizeTo" in state
        if resized:
            target = tuple(state["resizeTo"])
            if min(target) <= 0 or target[0] > art.width or target[1] > art.height:
                raise ValueError("Feature normalization may downsample only; upscaling is forbidden")
            art = art.resize(target, Image.Resampling.LANCZOS)
        cel = Image.new("RGBA", tuple(spec["canvas"]))
        offset = tuple(state["place"])
        cel.alpha_composite(art, offset)
        path = root / (state["name"] + ".png")
        cel.save(path)
        proof.paste(cel, (0, index * cel.height), cel)
        bbox = cel.getchannel("A").getbbox()
        records.append({"state": state["name"], "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "source":str(state_source), "sourceSha256":hashlib.sha256(state_source.read_bytes()).hexdigest(), "sourceBox": box, "place": list(offset), "contentBBox": bbox, "effectivePixels": [bbox[2]-bbox[0], bbox[3]-bbox[1]] if bbox else [0,0], "sourceEffectivePixels":[raw_bbox[2]-raw_bbox[0],raw_bbox[3]-raw_bbox[1]] if raw_bbox else [0,0], "resized":resized, "resizeTo":list(art.size) if resized else None, "status": "candidate-scene-proof-required"})
    proof.save(root / spec.get("contactName", "alpha-contact.png"))
    (root / spec.get("recordName", "extraction.json")).write_text(json.dumps({"source": str(source), "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(), "sourceSize": atlas.size, "alphaCutoff": spec.get("alphaCutoff", 0), "operation": "crop, low-alpha cleanup, optional downsampling, anatomy registration; no drawing, recoloring or upscaling; per-state sources authoritative", "states": records}, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(records, ensure_ascii=False))


if __name__ == "__main__":
    main()
