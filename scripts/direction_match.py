"""First step before selection or fitting: library facing versus this plate.

A view whose head manifest declares screen-left or screen-right is directional.
Read that declaration, then the plateFacing observation of the unmodified scene.
Same direction keeps both mirror flags false. Opposite direction requires both
eyePairHorizontalMirror and mouthPairHorizontalMirror before any similarity.
A missing comparison stops here. Do not infer yaw from mouth-corner tilt.
"""
from pathlib import Path
import hashlib, json

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def _yaw_of(direction):
    if direction == "screen-right":
        return "image-right", "image-left"
    if direction == "screen-left":
        return "image-left", "image-right"
    raise ValueError("Library direction must be screen-left or screen-right")

def library_facing(library):
    library = Path(library).resolve()
    view = library.name
    head = library.parent.parent / "head" / view / "manifest.json"
    if not head.is_file():
        return None
    data = json.loads(head.read_text())
    direction = data.get("direction")
    if direction not in ("screen-left", "screen-right"):
        return None
    yaw, near = _yaw_of(direction)
    return {
        "file": str(head),
        "sha256": sha(head),
        "view": view,
        "direction": direction,
        "yaw": yaw,
        "nearSide": near,
        "farSide": yaw,
    }

def decide(library_yaw, library_near, plate_yaw, plate_near, eye_mirror, mouth_mirror):
    same = plate_yaw == library_yaw and plate_near == library_near
    opposite = plate_yaw != library_yaw and plate_near != library_near
    if plate_yaw not in ("image-left", "image-right") or plate_near not in ("image-left", "image-right"):
        raise ValueError("Plate facing yaw and near side must be image-left or image-right")
    if not (same or opposite):
        raise ValueError("Plate yaw and near side disagree with each other")
    if eye_mirror != mouth_mirror:
        raise ValueError("Eye pair and mouth must flip together or not at all")
    if opposite and not eye_mirror:
        raise ValueError("Direction is opposite. Flip the whole eye pair and the whole mouth once, then fit")
    if same and eye_mirror:
        raise ValueError("Direction already matches. Do not flip")
    return "opposite" if opposite else "same"

def require(config):
    library = config.get("library")
    if not library:
        raise ValueError("Registration has no library; direction cannot be compared")
    declared = library_facing(library)
    if declared is None:
        return {"checked": True, "match": "not-directional", "library": None}
    eye_library = str(config.get("eyeLibrary") or "")
    if eye_library.endswith("eyes-facing-left"):
        raise ValueError("Use the default eye folder plus one whole-pair flip. A pre-flipped eye folder plus another flip reverses the direction again")
    plate = config.get("plateFacing")
    if not isinstance(plate, dict):
        raise ValueError(
            "方向还没比。元件库 "
            + declared["view"] + " 声明为 " + declared["direction"]
            + "（近侧 " + declared["nearSide"] + "）。先看未改原图，写下 plateFacing，再选区、再贴合。"
        )
    if plate.get("coordinateConvention") != "audience-image-left-right" or plate.get("basis") != "original-unmodified-scene":
        raise ValueError("plateFacing must use audience-image-left-right and the unmodified scene")
    original = plate.get("originalScene") or {}
    scene = config.get("scene")
    if not scene or str(Path(original.get("file", "")).resolve()) != str(Path(scene).resolve()) or sha(scene) != original.get("sha256"):
        raise ValueError("plateFacing is not bound to this unmodified scene")
    proof = plate.get("observation") or {}
    if not proof.get("file") or sha(proof["file"]) != proof.get("sha256"):
        raise ValueError("Plate facing observation changed")
    observed = json.loads(Path(proof["file"]).read_text())
    perspective = {"yaw": plate.get("yaw"), "nearSide": plate.get("nearSide"), "farSide": plate.get("farSide")}
    if observed.get("originalScene") != original or observed.get("perspective") != perspective:
        raise ValueError("Plate facing observation does not match plateFacing")
    eye_mirror = bool(config.get("eyePairHorizontalMirror"))
    mouth_mirror = bool(config.get("mouthPairHorizontalMirror")) if "mouthPairHorizontalMirror" in config else eye_mirror
    match = decide(declared["yaw"], declared["nearSide"], plate.get("yaw"), plate.get("nearSide"), eye_mirror, mouth_mirror)
    return {"checked": True, "match": match, "library": declared, "plateYaw": plate.get("yaw"), "plateNearSide": plate.get("nearSide")}

def _self_test():
    assert decide("image-right", "image-left", "image-right", "image-left", False, False) == "same"
    assert decide("image-right", "image-left", "image-left", "image-right", True, True) == "opposite"
    refused = []
    for args in (
        ("image-right", "image-left", "image-left", "image-right", False, False),
        ("image-right", "image-left", "image-right", "image-left", True, True),
        ("image-right", "image-left", "image-left", "image-right", True, False),
    ):
        try:
            decide(*args)
        except ValueError:
            refused.append(True)
    assert len(refused) == 3
    return {"passed": True, "checks": ["same stays unflipped", "opposite flips both", "mismatch and split flip refused"]}

if __name__ == "__main__":
    print(json.dumps(_self_test(), ensure_ascii=False))
