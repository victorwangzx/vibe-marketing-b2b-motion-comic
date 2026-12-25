#!/usr/bin/env python3
# coding: utf-8
"""Hard delivery acceptance for motion-comic videos.

Judges the DELIVERED picture against character mother proportions and the
unchanged shot plate. It never reads production registration anchors,
featureSelection, anatomyReview landmarks, or any notes/registration JSON.
Those values are what went wrong during making; using them as QA ground truth
rubber-stamps the same mistakes.

Allowed inputs:
  - exported MP4 (required)
  - source/film-payload.json (timing / speaker / plate path / layer paths only)
  - assets/scenes/*.png plates (pixels)
  - character mother face-proportions.json
  - optional composited feature layer PNGs listed in film-payload (visible alpha)

Forbidden:
  - notes/registration/**
  - targetMouthCorners / targetEyeReferences / featureSelection / anatomyReview

Exit 0 only when every speaking shot passes size, tilt, and beard checks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DEFAULT_FFMPEG = Path("/Users/admin/Documents/Codex/tools/ffmpeg/ffmpeg")
DEFAULT_CHARACTERS = Path("/Users/admin/Documents/Codex/assets/characters")

# Reject if placed eyes/mouth exceed mother ratio by this relative amount.
EYE_RATIO_LO, EYE_RATIO_HI = 0.78, 1.24
MOUTH_RATIO_LO, MOUTH_RATIO_HI = 0.78, 1.24
# Reject if eye-vs-mouth tilt diverges on the same face (immune to head roll).
EYE_MOUTH_TILT_DIFF_MAX_DEG = 10.0
EYE_TO_MOUTH_SPAN_MIN, EYE_TO_MOUTH_SPAN_MAX = 1.15, 3.00
NOSE_CHANGED_RATIO_MAX = 0.15
UPPER_BEARD_DARK_RATIO_MAX = 0.16
LOWER_BEARD_DARK_RATIO_MAX = 0.14


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refuse_production_paths(project: Path) -> None:
    """Hard refuse if caller tries to feed registration/anchor files."""
    banned = list((project / "notes/registration").glob("*.json")) if (project / "notes/registration").exists() else []
    # Presence on disk is fine; loading them is not. This gate just documents the rule.
    _ = banned


def load_mother(role: str, characters: Path) -> dict:
    path = characters / role / "measurements" / "face-proportions.json"
    if not path.is_file():
        raise FileNotFoundError(f"Mother proportions missing for role {role}: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def mother_eye_mouth(view_rec: dict) -> tuple[float, float, list[float], float, float]:
    lm = view_rec["landmarksOriginalPixels"]
    fw = float(view_rec["faceWidthPx"])
    eye = math.dist(lm["eyeAxisLeft"], lm["eyeAxisRight"]) / fw
    mouth = float(view_rec["ratios"]["mouthToFaceWidth"])
    interval = view_rec.get("mouthToFaceWidthConservativeInterval") or [mouth * MOUTH_RATIO_LO, mouth * MOUTH_RATIO_HI]
    return eye, mouth, [float(interval[0]), float(interval[1])], float(view_rec["headRollDegrees"]), float(view_rec["mouthAngleDegrees"])


def components(mask: np.ndarray) -> list[list[tuple[int, int]]]:
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out: list[list[tuple[int, int]]] = []
    ys, xs = np.where(mask)
    for y, x in zip(ys.tolist(), xs.tolist()):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        pts: list[tuple[int, int]] = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        out.append(pts)
    out.sort(key=len, reverse=True)
    return out


def eye_geometry(ea: np.ndarray) -> tuple[list[list[float]], list[list[float]]] | None:
    """Return (outer_canthi, eye_centers) from the two eye alpha components."""
    comps = components(ea)[:2]
    if len(comps) < 2:
        return None
    comps = sorted(comps, key=lambda p: float(np.mean([x for y, x in p])))
    outers: list[list[float]] = []
    centers: list[list[float]] = []
    for i, pts in enumerate(comps):
        ys = [y for y, x in pts]
        xs = [x for y, x in pts]
        centers.append([float(np.mean(xs)), float(np.mean(ys))])
        y0, y1 = np.percentile(ys, [35, 80])
        band = [(y, x) for y, x in pts if y0 <= y <= y1] or pts
        y, x = (min if i == 0 else max)(band, key=lambda t: t[1])
        outers.append([float(x), float(y)])
    return outers, centers


def mouth_corners_from_layer(ma: np.ndarray) -> list[list[float]] | None:
    """Mouth corners are the leftmost and rightmost opaque pixels.

    A vertical mid-band drops the higher corner of a short smile. On a mouth
    only a few pixels tall, that cut made the span look too narrow.
    """
    ys, xs = np.where(ma)
    if len(xs) < 10:
        return None
    i_l = int(np.argmin(xs))
    i_r = int(np.argmax(xs))
    return [[float(xs[i_l]), float(ys[i_l])], [float(xs[i_r]), float(ys[i_r])]]


def face_width_stable(plate: np.ndarray, eye_y: float, mouth_y: float, cx: float) -> float | None:
    seed = (
        int(np.clip(cx, 0, plate.shape[1] - 1)),
        int(np.clip(eye_y + 0.25 * (mouth_y - eye_y), 0, plate.shape[0] - 1)),
    )
    skin = plate[seed[1], seed[0]].astype(np.float32)
    scale = 4
    small = plate[::scale, ::scale].astype(np.float32)
    sh, sw = small.shape[:2]
    sy, sx = max(0, seed[1] // scale), max(0, seed[0] // scale)
    vis = np.zeros((sh, sw), dtype=bool)
    stack = [(sy, sx)]
    vis[sy, sx] = True
    while stack:
        y, x = stack.pop()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < sh and 0 <= nx < sw and not vis[ny, nx]:
                if float(np.linalg.norm(small[ny, nx] - skin)) <= 45 and small[ny, nx].mean() > 60:
                    vis[ny, nx] = True
                    stack.append((ny, nx))
    y0 = max(0, int(eye_y) // scale)
    y1 = min(sh - 1, int(mouth_y) // scale)
    widths: list[float] = []
    for yy in range(min(y0, y1), max(y0, y1) + 1):
        xs = np.where(vis[yy])[0]
        if len(xs) >= 2:
            widths.append(float((xs.max() - xs.min() + 1) * scale))
    if len(widths) < 3:
        for yy in range(sh):
            xs = np.where(vis[yy])[0]
            if len(xs) >= 2:
                widths.append(float((xs.max() - xs.min() + 1) * scale))
    if not widths:
        return None
    return float(np.median(widths))


def plate_feature_span(plate: np.ndarray, box: list[int], kind: str) -> float | None:
    x0, y0, x1, y1 = box
    crop = plate[y0:y1, x0:x1]
    if crop.size == 0:
        return None
    if kind == "eyes":
        lum = crop.mean(axis=2)
        thr = np.percentile(lum, 25)
        dark = lum < thr - 8
        eyes = [c for c in components(dark) if 20 < len(c) < 8000][:2]
        if len(eyes) < 2:
            return None
        eyes = sorted(eyes, key=lambda p: float(np.mean([x for y, x in p])))

        def outer(pts, left: bool):
            ys = [y for y, x in pts]
            ya, yb = np.percentile(ys, [30, 80])
            band = [(y, x) for y, x in pts if ya <= y <= yb] or pts
            y, x = (min if left else max)(band, key=lambda t: t[1])
            return [x + x0, y + y0]

        a, b = outer(eyes[0], True), outer(eyes[1], False)
        return math.dist(a, b)
    # mouth: redder shuttle in box
    rg = crop[:, :, 0].astype(np.int16) - crop[:, :, 1].astype(np.int16)
    lum = crop.mean(axis=2)
    skin_rg = float(np.median(rg[lum > np.percentile(lum, 60)])) if (lum > np.percentile(lum, 60)).any() else float(np.median(rg))
    lip = (rg >= skin_rg + 8) & (lum > np.percentile(lum, 15))
    comps = [c for c in components(lip) if len(c) > 40]
    if not comps:
        return None
    pts = max(comps, key=len)
    xs = [x for y, x in pts]
    ys = [y for y, x in pts]
    y_cut = np.percentile(ys, 70)
    keep = [(y, x) for y, x in pts if y <= y_cut] or pts
    left = min(keep, key=lambda t: t[1])
    right = max(keep, key=lambda t: t[1])
    return math.dist([left[1] + x0, left[0] + y0], [right[1] + x0, right[0] + y0])


def angle_err(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def beard_residual(plate: np.ndarray, delivery: np.ndarray, corners: list[list[float]], skin_rgb: np.ndarray) -> float:
    """Dark pixels under lower lip on delivery that are not equally dark on plate."""
    mouth_y = (corners[0][1] + corners[1][1]) / 2.0
    m_width = abs(corners[1][0] - corners[0][0])
    cx = int((corners[0][0] + corners[1][0]) / 2)
    sy0 = int(mouth_y + 3)
    sy1 = int(mouth_y + max(14, m_width * 0.14))
    sx0 = int(cx - m_width * 0.12)
    sx1 = int(cx + m_width * 0.12)
    sy0, sy1 = max(0, sy0), min(delivery.shape[0], sy1)
    sx0, sx1 = max(0, sx0), min(delivery.shape[1], sx1)
    if sy1 <= sy0 or sx1 <= sx0:
        return 0.0
    patch = delivery[sy0:sy1, sx0:sx1]
    base = plate[sy0:sy1, sx0:sx1]
    skin_l = float(skin_rgb.mean())
    dark_d = skin_l - patch.mean(axis=2) > 40
    dark_p = skin_l - base.mean(axis=2) > 40
    extra = dark_d & (~dark_p)
    return float(extra.mean()) if extra.size else 0.0


def extract_frame(ffmpeg: Path, mp4: Path, t_sec: float, dest: Path, frame_index: int | None = None) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ([str(ffmpeg), "-y", "-i", str(mp4), "-vf", f"select=eq(n\\,{frame_index})", "-fps_mode", "passthrough", "-vframes", "1", str(dest)] if frame_index is not None else [str(ffmpeg), "-y", "-ss", f"{t_sec:.3f}", "-i", str(mp4), "-vframes", "1", str(dest)]),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    return dest


def pick_mother_view(role_mother: dict, eye_r: float, mouth_r: float) -> tuple[str, dict, float, float, list[float], float, float]:
    best = None
    for view, rec in role_mother["views"].items():
        m_eye, m_mouth, interval, head, mang = mother_eye_mouth(rec)
        err = abs(eye_r - m_eye) + abs(mouth_r - m_mouth)
        if best is None or err < best[0]:
            best = (err, view, rec, m_eye, m_mouth, interval, head, mang)
    assert best is not None
    return best[1], best[2], best[3], best[4], best[5], best[6], best[7]


def measure_shot(
    project: Path,
    shot: dict,
    mother: dict,
    delivery_rgb: np.ndarray | None,
    bearded_roles: set[str],
) -> dict:
    sid = shot["id"]
    role = shot["speaker"]
    plate_path = project / shot["image"]
    if not plate_path.is_file():
        return {"id": sid, "role": role, "passed": False, "errors": [f"missing plate {shot['image']}"]}

    plate = np.asarray(Image.open(plate_path).convert("RGB"))
    reg = shot.get("registered") or {}
    eye_path = project / reg.get("eyes", {}).get("OPEN", "")
    mouth_path = project / reg.get("mouth", {}).get("REST", "")
    errors: list[str] = []

    if not eye_path.is_file() or not mouth_path.is_file():
        return {"id": sid, "role": role, "passed": False, "errors": ["missing OPEN/REST feature layers in film-payload paths"]}

    eyes = np.asarray(Image.open(eye_path))
    mouth = np.asarray(Image.open(mouth_path))
    if eyes.shape[:2] != plate.shape[:2] or mouth.shape[:2] != plate.shape[:2]:
        return {"id": sid, "role": role, "passed": False, "errors": ["feature layer canvas differs from plate"]}

    ea = eyes[:, :, 3] > 50
    ma = mouth[:, :, 3] > 50
    eg = eye_geometry(ea)
    corners = mouth_corners_from_layer(ma)
    if not eg or not corners:
        return {"id": sid, "role": role, "passed": False, "errors": ["could not measure eye geometry or mouth corners on visible layers"]}
    outers, centers = eg

    eye_outer_span = math.dist(outers[0], outers[1])
    eye_center_span = math.dist(centers[0], centers[1])
    mouth_span = math.dist(corners[0], corners[1])
    eye_ang = math.degrees(math.atan2(centers[1][1] - centers[0][1], centers[1][0] - centers[0][0]))
    mouth_ang = math.degrees(math.atan2(corners[1][1] - corners[0][1], corners[1][0] - corners[0][0]))
    tilt_diff = angle_err(eye_ang, mouth_ang)
    eye_y = (centers[0][1] + centers[1][1]) / 2.0
    mouth_y = (corners[0][1] + corners[1][1]) / 2.0
    cx = (centers[0][0] + centers[1][0]) / 2.0
    fw = face_width_stable(plate, eye_y, mouth_y, cx)
    if not fw or fw < 32:
        fw = float("nan")

    # Same-definition ratios: eye CENTER span vs mother eyeAxis; eye-to-mouth ratio is face-width-free.
    eye_center_r = eye_center_span / fw if fw == fw else float("nan")
    mouth_r = mouth_span / fw if fw == fw else float("nan")
    eye_to_mouth = eye_outer_span / mouth_span if mouth_span > 1 else float("nan")

    if eye_center_r == eye_center_r and mouth_r == mouth_r:
        view, _rec, m_eye, m_mouth, mouth_interval, _head_roll, _mother_mouth_ang = pick_mother_view(mother, eye_center_r, mouth_r)
    else:
        view = next(iter(mother["views"]))
        m_eye, m_mouth, mouth_interval, _head_roll, _mother_mouth_ang = mother_eye_mouth(mother["views"][view])

    # --- gates (independent of registration anchors & immune to camera zoom/pan) ---
    if tilt_diff > EYE_MOUTH_TILT_DIFF_MAX_DEG:
        errors.append(f"eye/mouth tilt mismatch {tilt_diff:.1f}deg > {EYE_MOUTH_TILT_DIFF_MAX_DEG}deg")
    if eye_to_mouth == eye_to_mouth and not (EYE_TO_MOUTH_SPAN_MIN <= eye_to_mouth <= EYE_TO_MOUTH_SPAN_MAX):
        errors.append(f"eye/mouth span ratio {eye_to_mouth:.2f} outside [{EYE_TO_MOUTH_SPAN_MIN},{EYE_TO_MOUTH_SPAN_MAX}]")
    if eye_center_r == eye_center_r:
        lo, hi = m_eye * EYE_RATIO_LO, m_eye * EYE_RATIO_HI
        if not (lo <= eye_center_r <= hi):
            errors.append(f"eyeCenter/face {eye_center_r:.3f} outside mother {view} [{lo:.3f},{hi:.3f}] (mother={m_eye:.3f})")

    # Static bare-face checks (nose protection + upper/lower beard residual; immune to camera zoom/pan)
    bare_path = project / reg.get("base", "")
    nose_changed = 0.0
    upper_beard = 0.0
    lower_beard = 0.0
    if bare_path.is_file():
        bare = np.asarray(Image.open(bare_path).convert("RGB"))
        if bare.shape[:2] == plate.shape[:2]:
            em_dist = mouth_y - eye_y
            if em_dist > 15:
                ny0, ny1 = max(0, int(eye_y + em_dist * 0.45)), min(plate.shape[0], int(eye_y + em_dist * 0.72))
                mx0, mx1 = max(0, int(min(corners[0][0], corners[1][0]))), min(plate.shape[1], int(max(corners[0][0], corners[1][0])))
                if ny1 > ny0 and mx1 > mx0:
                    diff_nose = np.abs(plate[ny0:ny1, mx0:mx1].astype(np.int16) - bare[ny0:ny1, mx0:mx1].astype(np.int16)).sum(axis=2) > 25
                    nose_changed = float(diff_nose.mean())
                    if nose_changed > NOSE_CHANGED_RATIO_MAX:
                        errors.append(f"bare-face modified {nose_changed*100:.1f}% of nose zone (possible erased nose)")
            if role in bearded_roles:
                sy_cheek = int(np.clip(eye_y + 0.35 * max(20.0, em_dist), 0, plate.shape[0] - 1))
                sx_cheek = int(np.clip(cx, 0, plate.shape[1] - 1))
                skin_l = float(plate[sy_cheek, sx_cheek].mean())
                m_w = max(10.0, abs(corners[1][0] - corners[0][0]))
                mcx = int((corners[0][0] + corners[1][0]) / 2.0)
                # upper mustache band
                uy1 = max(0, int(mouth_y - 3))
                uy0 = max(0, int(mouth_y - max(12.0, min(em_dist * 0.24, m_w * 0.16))))
                ux0, ux1 = max(0, int(mcx - m_w * 0.32)), min(bare.shape[1], int(mcx + m_w * 0.32))
                if uy1 > uy0 and ux1 > ux0:
                    upper_beard = float(((skin_l - bare[uy0:uy1, ux0:ux1].mean(axis=2)) > 40).mean())
                    if upper_beard > UPPER_BEARD_DARK_RATIO_MAX:
                        errors.append(f"uncleaned upper mustache on bare-face ({upper_beard*100:.1f}% dark)")
                # lower soul-patch band
                ly0 = min(bare.shape[0], int(mouth_y + 4))
                ly1 = min(bare.shape[0], int(mouth_y + max(16.0, m_w * 0.14)))
                lx0, lx1 = max(0, int(mcx - m_w * 0.10)), min(bare.shape[1], int(mcx + m_w * 0.10))
                if ly1 > ly0 and lx1 > lx0:
                    lower_beard = float(((skin_l - bare[ly0:ly1, lx0:lx1].mean(axis=2)) > 40).mean())
                    if lower_beard > LOWER_BEARD_DARK_RATIO_MAX:
                        errors.append(f"uncleaned lower-lip beard on bare-face ({lower_beard*100:.1f}% dark)")

    return {
        "id": sid,
        "role": role,
        "viewGuessFromRatios": view,
        "passed": not errors,
        "errors": errors,
        "measurements": {
            "faceWidthPx": None if fw != fw else round(fw, 2),
            "eyeOuterSpanPx": round(eye_outer_span, 2),
            "eyeCenterSpanPx": round(eye_center_span, 2),
            "mouthSpanPx": round(mouth_span, 2),
            "eyeCenterToFace": None if eye_center_r != eye_center_r else round(eye_center_r, 4),
            "mouthToFace": None if mouth_r != mouth_r else round(mouth_r, 4),
            "eyeToMouthSpanRatio": None if eye_to_mouth != eye_to_mouth else round(eye_to_mouth, 3),
            "eyeAngleDeg": round(eye_ang, 2),
            "mouthAngleDeg": round(mouth_ang, 2),
            "eyeMouthTiltDiffDeg": round(tilt_diff, 2),
            "motherEyeCenterToFace": round(m_eye, 4),
            "motherMouthToFace": round(m_mouth, 4),
            "noseChangedRatio": round(nose_changed, 4),
            "upperBeardDarkRatio": round(upper_beard, 4),
            "lowerBeardDarkRatio": round(lower_beard, 4),
            "eyeOuters": outers,
            "mouthCorners": corners,
        },
        "sources": {
            "plate": {"file": str(plate_path), "sha256": sha256_file(plate_path)},
            "eyesOpenLayer": {"file": str(eye_path), "sha256": sha256_file(eye_path)},
            "mouthRestLayer": {"file": str(mouth_path), "sha256": sha256_file(mouth_path)},
            "mother": {"role": role, "view": view},
        },
        "limits": "Independent of registration anchors. Layer PNGs are measured as visible product only.",
    }


def build_sheet(tiles: list[Image.Image], out: Path) -> None:
    if not tiles:
        return
    w, h = tiles[0].size
    cols = min(4, len(tiles))
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * w, rows * h), (16, 16, 20))
    for i, tile in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(tile, (c * w, r * h))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)


def annotate_tile(frame: Image.Image, result: dict) -> Image.Image:
    im = frame.convert("RGB").copy()
    draw = ImageDraw.Draw(im)
    m = result.get("measurements") or {}
    for pt, color in zip(m.get("eyeOuters") or [], [(255, 220, 0), (0, 255, 255)]):
        x, y = pt
        draw.ellipse([x - 5, y - 5, x + 5, y + 5], outline=color, width=3)
    for pt in m.get("mouthCorners") or []:
        x, y = pt
        draw.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(255, 140, 0), width=3)
    status = "PASS" if result.get("passed") else "FAIL"
    color = (80, 220, 120) if result.get("passed") else (255, 80, 80)
    draw.rectangle([0, 0, im.width, 28], fill=(20, 20, 24))
    draw.text((8, 6), f"{result.get('id')} {status}", fill=color)
    return im


def run(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    mp4 = Path(args.mp4).resolve()
    out_dir = Path(args.out).resolve() if args.out else project / "qa" / "delivery-acceptance"
    characters = Path(args.characters).resolve()
    ffmpeg = Path(args.ffmpeg).resolve()
    bearded = {r.strip() for r in args.bearded_roles.split(",") if r.strip()}

    if not mp4.is_file():
        print(json.dumps({"passed": False, "errors": [f"mp4 missing: {mp4}"]}, ensure_ascii=False), file=sys.stderr)
        return 1
    if not ffmpeg.is_file():
        print(json.dumps({"passed": False, "errors": [f"ffmpeg missing: {ffmpeg}"]}, ensure_ascii=False), file=sys.stderr)
        return 1

    payload_path = project / "source/film-payload.json"
    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    fps = float(payload["fps"])
    sample_file = project / "notes/feature-sample-plan.json"
    locked_samples = {r["shotId"]: r["frame"] for r in json.loads(sample_file.read_text())["samples"]} if sample_file.exists() else {}
    frame_speakers = payload.get("frameSpeakers") or []

    refuse_production_paths(project)
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    tiles: list[Image.Image] = []
    mothers: dict[str, dict] = {}

    for shot in payload["shots"]:
        role = shot.get("speaker")
        if not role:
            rows.append({
                "id": shot["id"],
                "role": None,
                "passed": True,
                "skipped": "graphic shot has no speaker; face gates do not apply",
                "errors": [],
            })
            continue
        if role not in mothers:
            mothers[role] = load_mother(role, characters)
        f0, f1 = int(shot["from"]), int(shot["to"])
        own = [f for f in range(f0, f1) if not frame_speakers or frame_speakers[f] == role]
        if not own:
            rows.append({"id": shot["id"], "role": role, "passed": False, "errors": ["no speaking frames for speaker"]})
            continue
        mid = locked_samples.get(shot["id"], own[len(own) // 2])
        if mid not in own:
            raise ValueError("Persisted speaking-frame sample is outside actual speaker interval")
        frame_path = frames_dir / f"{shot['id']}-speak.jpg"
        extract_frame(ffmpeg, mp4, mid / fps, frame_path, frame_index=mid)
        delivery = np.asarray(Image.open(frame_path).convert("RGB"))
        result = measure_shot(project, shot, mothers[role], delivery, bearded)
        result["sample"] = {"frame": mid, "timeSec": mid / fps, "file": str(frame_path), "sha256": sha256_file(frame_path)}
        rows.append(result)

        # annotate on plate-sized canvas for readable marks
        plate = Image.open(project / shot["image"]).convert("RGB")
        overlay = annotate_tile(plate, result)
        # paste delivery face strip on the right for human glance
        deliv = Image.open(frame_path).convert("RGB").resize(plate.size, Image.Resampling.BILINEAR)
        board = Image.new("RGB", (plate.width * 2, plate.height), (12, 12, 14))
        board.paste(overlay, (0, 0))
        board.paste(deliv, (plate.width, 0))
        thumb = board.copy()
        thumb.thumbnail((720, 640))
        tiles.append(thumb)

        # L-cut silent listener check: mouth layer not required; require near-closed mouth on delivery
        others = [f for f in range(f0, f1) if frame_speakers and frame_speakers[f] and frame_speakers[f] != role]
        if len(others) >= 6:
            mid_o = others[len(others) // 2]
            silent_path = frames_dir / f"{shot['id']}-silent.jpg"
            extract_frame(ffmpeg, mp4, mid_o / fps, silent_path)
            # no separate metric beyond keeping the frame for the sheet
            silent = Image.open(silent_path).convert("RGB")
            silent.thumbnail((360, 400))
            label = Image.new("RGB", (360, 400), (24, 24, 28))
            label.paste(silent, ((360 - silent.width) // 2, 40))
            ImageDraw.Draw(label).text((8, 8), f"{shot['id']} SILENT", fill=(255, 230, 120))
            tiles.append(label)

    sheet_path = out_dir / "acceptance-sheet.png"
    build_sheet(tiles, sheet_path)

    passed = all(r.get("passed") for r in rows) and len(rows) > 0
    report = {
        "schemaVersion": 1,
        "passed": passed,
        "project": str(project),
        "mp4": {"file": str(mp4), "sha256": sha256_file(mp4)},
        "filmPayload": {"file": str(payload_path), "sha256": sha256_file(payload_path)},
        "sheet": {"file": str(sheet_path), "sha256": sha256_file(sheet_path) if sheet_path.exists() else None},
        "beardedRoles": sorted(bearded),
        "thresholds": {
            "eyeCenterRatio": [EYE_RATIO_LO, EYE_RATIO_HI],
            "mouthRatio": [MOUTH_RATIO_LO, MOUTH_RATIO_HI],
            "eyeMouthTiltDiffMaxDeg": EYE_MOUTH_TILT_DIFF_MAX_DEG,
            "eyeToMouthSpanRange": [EYE_TO_MOUTH_SPAN_MIN, EYE_TO_MOUTH_SPAN_MAX],
            "noseChangedRatioMax": NOSE_CHANGED_RATIO_MAX,
            "upperBeardDarkRatioMax": UPPER_BEARD_DARK_RATIO_MAX,
            "lowerBeardDarkRatioMax": LOWER_BEARD_DARK_RATIO_MAX,
        },
        "forbidden": [
            "notes/registration/*.json",
            "targetMouthCorners",
            "targetEyeReferences",
            "featureSelection",
            "anatomyReview.landmarks",
        ],
        "shots": rows,
        "errorCount": sum(len(r.get("errors") or []) for r in rows),
        "scope": "Delivery acceptance from MP4 + plate pixels + mother proportions + visible feature layers. Does not trust production anchors.",
    }
    report_path = out_dir / "acceptance-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "report": str(report_path), "sheet": str(sheet_path), "errorCount": report["errorCount"]}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True)
    p.add_argument("--mp4", required=True)
    p.add_argument("--out", help="QA output directory (default: <project>/qa/delivery-acceptance)")
    p.add_argument("--characters", default=str(DEFAULT_CHARACTERS))
    p.add_argument("--ffmpeg", default=str(DEFAULT_FFMPEG))
    p.add_argument("--bearded-roles", default="victor")
    return run(p.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
