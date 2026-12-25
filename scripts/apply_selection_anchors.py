#!/usr/bin/env python3
# coding: utf-8
"""Bind a confirmed mouth/eye selection as the registration placement anchors.

After select_mouth_eyes.py is visually confirmed on the unchanged plate, the
same mouthCorners / outer canthi become targetMouthCorners and
targetEyeReferences. A second hand-marked anchor set is not allowed to disagree.
"""
from pathlib import Path
import argparse, hashlib, json, sys


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def same_point(a, b, tol=0):
    return abs(float(a[0]) - float(b[0])) <= tol and abs(float(a[1]) - float(b[1])) <= tol


def apply(selection, registration, scene_sha=None, require_policy=True):
    sel = json.loads(Path(selection).read_text()) if not isinstance(selection, dict) else selection
    reg = json.loads(Path(registration).read_text()) if not isinstance(registration, dict) else dict(registration)
    if require_policy and sel.get("anchorPolicy") != "selection-boundary-v1":
        raise ValueError("Selection must export anchorPolicy selection-boundary-v1")
    mouth = sel.get("targetMouthCorners") or sel["mouthCorners"]
    eyes = sel.get("targetEyeReferences") or [
        sel["eyes"]["imageLeft"]["outer"],
        sel["eyes"]["imageRight"]["outer"],
    ]
    if len(mouth) != 2 or len(eyes) != 2:
        raise ValueError("Selection must provide two mouth corners and two outer eye corners")
    reg["mouthClearPolygons"] = sel["mouthClearPolygons"]
    reg["eyeClearPolygons"] = sel["eyeClearPolygons"]
    reg["targetMouthCorners"] = mouth
    reg["targetEyeReferences"] = eyes
    reg["skinSample"] = sel["skinSample"]
    reg["expandPixels"] = sel.get("expandPixels", reg.get("expandPixels", 3))
    reg["edgeFeatherPixels"] = sel.get("edgeFeatherPixels", reg.get("edgeFeatherPixels", 2))
    binding = {
        "file": str(Path(selection).resolve()) if not isinstance(selection, dict) else None,
        "sha256": sha(selection) if not isinstance(selection, dict) else None,
        "anchorPolicy": "selection-boundary-v1",
        "targetMouthCorners": mouth,
        "targetEyeReferences": eyes,
    }
    if scene_sha:
        binding["sceneSha256"] = scene_sha
    reg["featureSelection"] = binding
    return reg


def require(config, selection=None, tol=0):
    """Registration targets must equal the bound selection corners."""
    c = json.loads(Path(config).read_text()) if not isinstance(config, dict) else config
    bind = c.get("featureSelection")
    if not bind:
        raise ValueError("flat-lasso registration needs featureSelection bound from confirmed select_mouth_eyes output")
    if bind.get("anchorPolicy") != "selection-boundary-v1":
        raise ValueError("featureSelection.anchorPolicy must be selection-boundary-v1")
    sel = selection
    if sel is None and bind.get("file"):
        sel = json.loads(Path(bind["file"]).read_text())
        if bind.get("sha256") and sha(bind["file"]) != bind["sha256"]:
            raise ValueError("featureSelection file sha drifted")
    if sel is None:
        mouth, eyes = bind["targetMouthCorners"], bind["targetEyeReferences"]
    else:
        mouth = sel.get("targetMouthCorners") or sel["mouthCorners"]
        eyes = sel.get("targetEyeReferences") or [
            sel["eyes"]["imageLeft"]["outer"],
            sel["eyes"]["imageRight"]["outer"],
        ]
    if not all(same_point(a, b, tol) for a, b in zip(c["targetMouthCorners"], mouth)):
        raise ValueError("targetMouthCorners disagree with confirmed selection")
    if not all(same_point(a, b, tol) for a, b in zip(c["targetEyeReferences"], eyes)):
        raise ValueError("targetEyeReferences disagree with confirmed selection")
    if c.get("mouthClearPolygons") != (sel or {}).get("mouthClearPolygons", c.get("mouthClearPolygons")) and sel is not None:
        if c["mouthClearPolygons"] != sel["mouthClearPolygons"]:
            raise ValueError("mouthClearPolygons disagree with confirmed selection")
    if sel is not None and c.get("eyeClearPolygons") != sel["eyeClearPolygons"]:
        raise ValueError("eyeClearPolygons disagree with confirmed selection")
    return {"passed": True, "anchorPolicy": "selection-boundary-v1", "mouth": mouth, "eyes": eyes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection", type=Path, required=True)
    p.add_argument("--registration", type=Path, required=True)
    p.add_argument("--output", type=Path)
    p.add_argument("--scene-sha")
    p.add_argument("--require-only", action="store_true")
    args = p.parse_args()
    if args.require_only:
        print(json.dumps(require(args.registration, args.selection), ensure_ascii=False))
        return
    out = apply(args.selection, args.registration, scene_sha=args.scene_sha)
    dest = args.output or args.registration
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "output": str(dest),
        "targetMouthCorners": out["targetMouthCorners"],
        "targetEyeReferences": out["targetEyeReferences"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
