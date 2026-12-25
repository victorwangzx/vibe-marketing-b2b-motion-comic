#!/usr/bin/env python3
# coding: utf-8
"""Standard one-shot flat-lasso feature cutout + two-anchor register.

Repeats the same production path for every speaking plate:

1. compare library facing with the unmodified plate (direction_match)
2. select_mouth_eyes on the unchanged scene (skin sample + face box)
3. bind that selection as mouth/eye clear polygons AND placement anchors
   (two mouth corners + two outer canthi)
4. place features by two-anchor similarity only:
   - base-image two anchors → segment length + tilt
   - element two anchors after transform → same length, same tilt
5. optionally run register_scene_features
6. write selection/facecomp QA overlays for visual confirm

Do not replace this with one-off chat scripts. Size wrong → re-measure the two
outer canthi (length). Tilt wrong → those same two points (angle). Never
per-eye transforms or compactness.

Examples:
  python shot_flat_lasso_register.py \\
    --registration notes/registration/S01T06.json \\
    --skin 330,430 --face 200,280,540,640 \\
    --qa-dir qa/S01T06-lasso --register

  python shot_flat_lasso_register.py \\
    --registration notes/registration/S01T04.json \\
    --skin 300,500 --face 220,360,520,620 \\
    --mouth-hair --qa-dir qa/S01T04-lasso --register
"""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from direction_match import require as require_direction_match
from select_mouth_eyes import expand_confirmed_mouth, select
from apply_selection_anchors import apply as apply_anchors, require as require_anchors
from two_anchor_similarity import segment, similarity_from_anchors


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_xy(text):
    x, y = text.split(",")
    return [int(x), int(y)]


def parse_box(text):
    a, b, c, d = text.split(",")
    return [int(a), int(b), int(c), int(d)]


def write_selection_overlay(scene, selection, dest):
    im = scene.convert("RGB").copy()
    draw = ImageDraw.Draw(im, "RGBA")
    for poly, color in zip(
        selection["eyeClearPolygons"] + selection["mouthClearPolygons"],
        [(255, 0, 0, 110), (0, 220, 0, 110), (0, 120, 255, 110)],
    ):
        draw.polygon([tuple(p) for p in poly], fill=color)
    for point, color in (
        (selection["targetEyeReferences"][0], (255, 255, 0)),
        (selection["targetEyeReferences"][1], (0, 255, 255)),
        (selection["targetMouthCorners"][0], (255, 160, 0)),
        (selection["targetMouthCorners"][1], (255, 160, 0)),
    ):
        x, y = point
        draw.ellipse([x - 4, y - 4, x + 4, y + 4], outline=color, width=3)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, quality=92)
    return dest


def write_facecomp(registration_dir, face_crop, dest):
    root = Path(registration_dir)
    bare = root / "bare-face.png"
    comp = root / "composited-rest-open.png"
    eyes = root / "eyes-OPEN.png"
    reg_file = root / "registration.json"
    if not (reg_file.exists() and comp.exists() and eyes.exists()):
        return None
    reg = json.loads(reg_file.read_text())
    scene_path = Path(reg["scene"])
    if not scene_path.exists():
        return None
    scene = Image.open(scene_path).convert("RGB")
    composited = Image.open(comp).convert("RGB")
    eye = np.array(Image.open(eyes))
    magenta = np.array(scene)
    alpha = eye[:, :, 3:4].astype(np.float32) / 255.0
    magenta = (magenta * (1 - alpha) + np.array([255, 0, 255]) * alpha).astype(np.uint8)
    box = tuple(face_crop or reg.get("faceCrop") or (0, 0, scene.width, scene.height))
    bare_tile = Image.open(bare).convert("RGB").crop(box).resize((220, 220)) if bare.exists() else scene.crop(box).resize((220, 220))
    tiles = [
        scene.crop(box).resize((220, 220)),
        bare_tile,
        Image.fromarray(magenta).crop(box).resize((220, 220)),
        composited.crop(box).resize((220, 220)),
    ]
    board = Image.new("RGB", (220 * 4 + 30, 220), (30, 30, 30))
    x = 0
    for tile in tiles:
        board.paste(tile, (x, 0))
        x += 230
    dest.parent.mkdir(parents=True, exist_ok=True)
    board.save(dest, quality=92)
    return dest


def _fit_expanded_mouth(args, reg, reg_path, direction, scene_path):
    """Keep the confirmed lip corners. Grow that mouth outward by this plate's pixel count."""
    polygon = reg.get("confirmedMouthPolygon")
    pixels = reg.get("mouthExpandPixels")
    corners = reg.get("targetMouthCorners")
    if not polygon or not corners or len(corners) != 2:
        raise SystemExit("mouthExpandPixels needs the confirmed mouth polygon and its two lip corners")
    scene = Image.open(scene_path)
    expanded = expand_confirmed_mouth(scene.size, polygon, int(pixels))
    reg["mouthClearPolygons"] = [expanded]
    reg["targetMouthCorners"] = corners
    qa = args.qa_dir.resolve() if args.qa_dir else reg_path.parent.parent.parent / "qa" / f"{reg['id']}-lasso"
    qa.mkdir(parents=True, exist_ok=True)
    overlay = scene.convert("RGB")
    draw = ImageDraw.Draw(overlay, "RGBA")
    draw.polygon([tuple(p) for p in expanded], fill=(255, 170, 0, 140))
    draw.polygon([tuple(p) for p in polygon], fill=(0, 120, 255, 140))
    for point in corners:
        x, y = point
        draw.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(255, 80, 0), width=3)
    overlay_path = qa / "mouth-expand-overlay.jpg"
    overlay.save(overlay_path, quality=92)
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n")
    result = {
        "id": reg.get("id"),
        "directionMatch": direction,
        "mouthExpandPixels": pixels,
        "targetMouthCorners": corners,
        "overlay": str(overlay_path),
        "registered": False,
    }
    if args.register:
        cmd = [sys.executable, str(HERE / "register_scene_features.py"), str(reg_path)]
        proc = subprocess.run(cmd, cwd=str(HERE), capture_output=True, text=True)
        if proc.returncode != 0:
            raise SystemExit(proc.stderr or proc.stdout or "register_scene_features failed")
        result["registerStdout"] = proc.stdout.strip()
        result["registered"] = True
        facecomp = write_facecomp(Path(reg["output"]), reg.get("faceCrop"), qa / "facecomp.jpg")
        if facecomp:
            result["facecomp"] = str(facecomp)
    print(json.dumps(result, ensure_ascii=False))
    return result


def run(args):
    reg_path = args.registration.resolve()
    reg = json.loads(reg_path.read_text())
    if args.register:
        # New registration attempts must supply an original-only authority.
        # Merely copying current placement into an observation is not measurement.
        reg['semanticAnchorObservationRequired'] = True
        from semantic_anchor_guard import require as require_semantic_anchors
        require_semantic_anchors(reg)
    scene_path = Path(reg["scene"])
    if not scene_path.exists():
        raise SystemExit(f"missing scene: {scene_path}")
    direction = require_direction_match(reg)
    if reg.get("mouthExpandPixels") is not None:
        return _fit_expanded_mouth(args, reg, reg_path, direction, scene_path)
    scene = Image.open(scene_path)
    skin = parse_xy(args.skin) if args.skin else reg.get("skinSample", {}).get("point")
    if not skin:
        raise SystemExit("Need --skin x,y or skinSample.point in registration")
    face = parse_box(args.face) if args.face else reg.get("featureSearchFaceBox") or reg.get("faceCrop")
    if reg.get('mouthSearchBox') is not None or reg.get('eyeSearchBoxes') is not None:
        proof = reg.get('nativeFeatureSearchObservation') or {}
        evidence_file = Path(proof.get('file', ''))
        if not evidence_file.is_file() or sha(evidence_file) != proof.get('sha256'):
            raise ValueError('Native search hints require bound independent original-image observation')
        observed = json.loads(evidence_file.read_text())
        if observed.get('basis') != 'original-native-search-regions' or observed.get('derivedFromRegistration') is not False or observed.get('originalScene') != {'file': str(scene_path.resolve()), 'sha256': sha(scene_path)} or observed.get('nativeCanvas') != list(scene.size):
            raise ValueError('Native search hints belong to another original source')
        if observed.get('faceBox') != face or observed.get('mouthSearchBox') != reg.get('mouthSearchBox') or observed.get('eyeSearchBoxes') != reg.get('eyeSearchBoxes') or not observed.get('reviewer') or not observed.get('findings'):
            raise ValueError('Actual search regions differ from independently inspected source regions')
        for item in observed.get('inspectedEvidence', []):
            if sha(item['file']) != item['sha256']:
                raise ValueError('Native search observation image changed')
        if not observed.get('inspectedEvidence'):
            raise ValueError('Native source inspection evidence missing')
    qa = args.qa_dir.resolve() if args.qa_dir else reg_path.parent.parent.parent / "qa" / f"{reg['id']}-lasso"
    qa.mkdir(parents=True, exist_ok=True)

    selection = select(
        scene,
        skin,
        face,
        expand=args.expand,
        feather_radius=args.feather,
        mouth_hair=args.mouth_hair,
        mouth_seed_box=reg.get('mouthSearchBox'),
        eye_search_boxes=reg.get('eyeSearchBoxes'),
    )
    if selection.get("anchorPolicy") != "selection-boundary-v1":
        raise SystemExit("select_mouth_eyes must export selection-boundary-v1 anchors")
    if "eyeSharedCompactness" in reg:
        raise SystemExit("Per-eye/shared compactness is not part of the standard two-anchor path; remove eyeSharedCompactness")

    sel_path = qa / "selection.json"
    sel_path.write_text(json.dumps(selection, ensure_ascii=False, indent=2) + "\n")
    overlay = write_selection_overlay(scene, selection, qa / "selection-overlay.jpg")

    updated = apply_anchors(selection, reg, scene_sha=sha(scene_path))
    # Keep library/source eye references; only scene targets come from selection.
    if "sourceEyeReferences" not in updated and args.source_eyes:
        updated["sourceEyeReferences"] = [parse_xy(p) for p in args.source_eyes]
    updated["featureSelection"]["file"] = str(sel_path)
    updated["featureSelection"]["sha256"] = sha(sel_path)
    out_reg = args.output_registration.resolve() if args.output_registration else reg_path
    out_reg.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    require_anchors(updated, selection)

    mouth_seg = segment(*updated["targetMouthCorners"])
    eye_seg = segment(*updated["targetEyeReferences"])
    result = {
        "id": updated.get("id"),
        "directionMatch": direction,
        "selection": str(sel_path),
        "selectionOverlay": str(overlay),
        "registration": str(out_reg),
        "targetMouthCorners": updated["targetMouthCorners"],
        "targetEyeReferences": updated["targetEyeReferences"],
        "baseMouthSegment": {"length": mouth_seg["length"], "angleDeg": mouth_seg["angleDeg"]},
        "baseEyeSegment": {"length": eye_seg["length"], "angleDeg": eye_seg["angleDeg"]},
        "placementRule": "element-anchor-length==base-anchor-length; element-anchor-tilt==base-anchor-tilt",
        "eyeShapeAudit": selection.get("eyeShapeAudit"),
        "registered": False,
    }
    if updated.get("sourceEyeReferences"):
        _, eye_fit = similarity_from_anchors(updated["sourceEyeReferences"], updated["targetEyeReferences"])
        result["plannedEyeFit"] = {
            "scale": eye_fit["scale"],
            "rotationDeg": eye_fit["rotationDeg"],
            "sourceLength": eye_fit["source"]["length"],
            "targetLength": eye_fit["target"]["length"],
            "sourceAngleDeg": eye_fit["source"]["angleDeg"],
            "targetAngleDeg": eye_fit["target"]["angleDeg"],
        }

    if args.register:
        cmd = [sys.executable, str(HERE / "register_scene_features.py"), str(out_reg)]
        proc = subprocess.run(cmd, cwd=str(HERE), capture_output=True, text=True)
        if proc.returncode != 0:
            raise SystemExit(proc.stderr or proc.stdout or "register_scene_features failed")
        result["registerStdout"] = proc.stdout.strip()
        result["registered"] = True
        facecomp = write_facecomp(Path(updated["output"]), updated.get("faceCrop"), qa / "facecomp.jpg")
        if facecomp:
            result["facecomp"] = str(facecomp)

    summary = qa / "run.json"
    summary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registration", type=Path, help="existing shot registration JSON template")
    p.add_argument("--output-registration", type=Path, help="defaults to overwriting --registration")
    p.add_argument("--skin", help="x,y healthy skin sample on this face")
    p.add_argument("--face", help="x0,y0,x1,y1 search box")
    p.add_argument("--expand", type=int, default=3)
    p.add_argument("--feather", type=int, default=2)
    p.add_argument("--mouth-hair", action="store_true", help="include replaceable mustache/lip hair in mouth clear")
    p.add_argument("--source-eyes", nargs=2, help="optional source outer canthi x,y x,y if missing in template")
    p.add_argument("--qa-dir", type=Path)
    p.add_argument("--register", action="store_true", help="run register_scene_features after binding anchors")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        from select_mouth_eyes import _self_test
        from two_anchor_similarity import _self_test as two_anchor_self_test
        print(json.dumps({
            "select": _self_test(),
            "twoAnchor": two_anchor_self_test(),
            "orchestrator": "shot_flat_lasso_register",
        }, ensure_ascii=False))
        return
    if not args.registration:
        raise SystemExit("Need --registration, or --self-test")
    run(args)


if __name__ == "__main__":
    main()
