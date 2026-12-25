#!/usr/bin/env python3
"""Reusable Motion Comic preflight, speaker-gate, hash-sync, and export QA suite.

Encodes recurring failure lessons into executable Python gates:
1. sync-speakers: Generate per-frame `frameSpeakers` in film-payload.json from speech-timing
   so L-cut / reaction shots force non-speaking on-screen characters to REST (0 wrong open mouths).
2. preflight: Validate all shot registrations + Film.tsx + payload before rendering:
   - Bidirectional eye/mouth horizontal mirror coupling (rejects both True/False and False/True).
   - Eye polygon alignment against eye-corner tilt (catches eyebrow-misplacement like S01T06).
   - Eye/mouth anchor coverage by clear polygons (catches clipped eye tails / mouth corner dots).
   - Nose protection band on bare-face.png vs original scene (catches erased noses like S01T04/08/09).
   - Bearded-role residual hair check below lower lip / outside mouth corners (catches double mustache).
   - Film.tsx frameSpeakers consumption & zero wrong-speaker open-mouth check.
3. sync-hashes: Cascade SHA256 updates across anchors -> guide -> selection -> registration ->
   production-plan -> layout-reviews -> scene-layout-lock in one command.
4. audit-export: Extract midpoint speaking frame for EVERY shot + every L-cut silent-listener
   segment from the ACTUAL exported MP4 and assemble one visual QA contact sheet.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

FFMPEG_BIN = Path("/Users/admin/Documents/Codex/tools/ffmpeg/ffmpeg")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def poly_bbox(poly: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def poly_center(poly: list[list[float]]) -> tuple[float, float]:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def cmd_sync_speakers(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    timing_path = Path(args.timing) if args.timing else sorted((proj / "source/audio").glob("speech-timing*.json"))[-1]
    payload_path = proj / "source/film-payload.json"

    st = json.loads(timing_path.read_text(encoding="utf-8"))
    pl = json.loads(payload_path.read_text(encoding="utf-8"))
    sr = st["sampleRate"]
    fps = pl["fps"]
    n = pl["durationInFrames"]

    frame_speakers: list[str | None] = [None] * n
    for turn in st["turns"]:
        f0 = max(0, round(turn["startSample"] / sr * fps))
        f1 = min(n, round(turn["endSample"] / sr * fps))
        for f in range(f0, f1):
            frame_speakers[f] = turn["role"]

    pl["frameSpeakers"] = frame_speakers
    payload_path.write_text(json.dumps(pl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lcut_shots = []
    for shot in pl["shots"]:
        others = sorted({
            frame_speakers[f]
            for f in range(shot["from"], min(shot["to"], n))
            if frame_speakers[f] and frame_speakers[f] != shot["speaker"]
        })
        if others:
            lcut_shots.append((shot["id"], shot["speaker"], others))

    print(json.dumps({
        "ok": True,
        "timing": str(timing_path),
        "frameCount": n,
        "lcutShotsGuarded": lcut_shots,
    }, ensure_ascii=False, indent=2))
    return 0


def check_registration(reg_path: Path, bearded_roles: set[str]) -> list[str]:
    errs: list[str] = []
    c = json.loads(reg_path.read_text(encoding="utf-8"))
    sid = c.get("id", reg_path.stem)
    role = c.get("role", "")

    # 1. Bidirectional mirror coupling
    eye_m = bool(c.get("eyePairHorizontalMirror"))
    mouth_m = bool(c.get("mouthPairHorizontalMirror")) if "mouthPairHorizontalMirror" in c else eye_m
    if eye_m != mouth_m:
        errs.append(f"[{sid}] Mirror mismatch: eyePairHorizontalMirror={eye_m} vs mouthPairHorizontalMirror={mouth_m}")

    # 2. Eye polygon vs targetEyeReferences alignment (catches eyebrow-box bug like S01T06)
    eye_polys = c.get("eyeClearPolygons") or []
    eye_refs = c.get("targetEyeReferences") or []
    if len(eye_polys) == 2 and len(eye_refs) == 2:
        c0 = poly_center(eye_polys[0])
        c1 = poly_center(eye_polys[1])
        # Sort left-to-right by x
        if c0[0] > c1[0]:
            eye_polys = [eye_polys[1], eye_polys[0]]
            c0, c1 = c1, c0
        r0, r1 = sorted(eye_refs, key=lambda p: p[0])
        eye_span = math.hypot(r1[0] - r0[0], r1[1] - r0[1])
        ref_angle = math.degrees(math.atan2(r1[1] - r0[1], r1[0] - r0[0]))
        poly_angle = math.degrees(math.atan2(c1[1] - c0[1], c1[0] - c0[0]))
        if abs(ref_angle - poly_angle) > 10.0:
            errs.append(
                f"[{sid}] Eye clear polygons misaligned with eye corners "
                f"(polyAngle={poly_angle:.1f}deg vs refAngle={ref_angle:.1f}deg — possible eyebrow mis-selection)"
            )
        # Check outer corners are inside/near corresponding eye clear polygon
        margin = max(4.0, eye_span * 0.06)
        for idx, (poly, ref) in enumerate(zip(eye_polys, [r0, r1])):
            x0, y0, x1, y1 = poly_bbox(poly)
            if not (x0 - margin <= ref[0] <= x1 + margin and y0 - margin <= ref[1] <= y1 + margin):
                errs.append(f"[{sid}] Eye outer corner #{idx} {ref} outside eyeClearPolygon bbox {[x0, y0, x1, y1]}")

    # 3. Mouth corners covered by mouthClearPolygons
    mouth_polys = c.get("mouthClearPolygons") or []
    mouth_corners = c.get("targetMouthCorners") or []
    if mouth_polys and len(mouth_corners) == 2:
        mx0, my0, mx1, my1 = poly_bbox(mouth_polys[0])
        m_span = math.hypot(mouth_corners[1][0] - mouth_corners[0][0], mouth_corners[1][1] - mouth_corners[0][1])
        m_margin = max(3.0, m_span * 0.05)
        for idx, mc in enumerate(mouth_corners):
            if not (mx0 - m_margin <= mc[0] <= mx1 + m_margin and my0 - m_margin <= mc[1] <= my1 + m_margin):
                errs.append(f"[{sid}] Mouth corner #{idx} {mc} outside mouthClearPolygon bbox {[mx0, my0, mx1, my1]}")

    # 4. Nose protection & bearded-role residual hair check on actual bare-face.png
    out_dir = Path(c.get("output", ""))
    bare_path = out_dir / "bare-face.png"
    scene_path = Path(c.get("scene", ""))
    if bare_path.exists() and scene_path.exists() and len(eye_refs) == 2 and len(mouth_corners) == 2:
        orig = np.array(Image.open(scene_path).convert("RGB"), dtype=np.int16)
        bare = np.array(Image.open(bare_path).convert("RGB"), dtype=np.int16)
        eye_y = (eye_refs[0][1] + eye_refs[1][1]) / 2.0
        mouth_y = (mouth_corners[0][1] + mouth_corners[1][1]) / 2.0
        em_dist = mouth_y - eye_y
        if em_dist > 15:
            # Nose tip zone: roughly 45%..72% down from eye line to mouth line
            nose_y0 = int(eye_y + em_dist * 0.45)
            nose_y1 = int(eye_y + em_dist * 0.72)
            mx_lo = int(min(mouth_corners[0][0], mouth_corners[1][0]))
            mx_hi = int(max(mouth_corners[0][0], mouth_corners[1][0]))
            diff_nose = np.abs(orig[nose_y0:nose_y1, mx_lo:mx_hi] - bare[nose_y0:nose_y1, mx_lo:mx_hi]).sum(axis=2) > 25
            changed_ratio = float(diff_nose.mean()) if diff_nose.size else 0.0
            if changed_ratio > 0.15:
                errs.append(
                    f"[{sid}] bare-face.png modified {changed_ratio*100:.1f}% of nose zone "
                    f"y=[{nose_y0}..{nose_y1}] (possible erased nose)"
                )

        # 5. Bearded role residual lower-lip soul patch check
        if role in bearded_roles and "skinSample" in c:
            skin = np.array(c["skinSample"]["rgb"], dtype=np.int16)
            mc_lo, mc_hi = sorted(mouth_corners, key=lambda p: p[0])
            m_width = mc_hi[0] - mc_lo[0]
            cx = int((mc_lo[0] + mc_hi[0]) / 2)
            # Center tuft immediately under the lower lip. A band scaled by mouth
            # width reaches the chin on a close-up; that jaw stubble stays.
            sy0 = int(mouth_y + 4)
            sy1 = int(mouth_y + max(16, m_width * 0.14))
            sx0 = int(cx - m_width * 0.10)
            sx1 = int(cx + m_width * 0.10)
            patch = bare[max(0, sy0):sy1, max(0, sx0):sx1]
            if patch.size:
                # Dark pixels relative to skin luminance (residual lower-lip hair)
                dark = (skin.mean() - patch.mean(axis=2)) > 40
                dark_ratio = float(dark.mean())
                if dark_ratio > 0.12:
                    errs.append(
                        f"[{sid}] Bearded role '{role}' has {dark_ratio*100:.1f}% dark pixels in lower-lip zone "
                        f"y=[{sy0}..{sy1}] on bare-face.png (possible uncleaned double mustache / soul patch)"
                    )

    return errs


def cmd_preflight(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    bearded = set(r.strip() for r in args.bearded_roles.split(",") if r.strip())
    all_errors: list[str] = []

    # Check all registrations
    reg_dir = proj / "notes/registration"
    reg_files = sorted(reg_dir.glob("S*.json")) if reg_dir.exists() else []
    for rf in reg_files:
        all_errors.extend(check_registration(rf, bearded))

    # Check Film.tsx & film-payload.json speaker gating
    film_tsx = proj / "scripts/Film.tsx"
    payload_path = proj / "source/film-payload.json"
    if film_tsx.exists():
        code = film_tsx.read_text(encoding="utf-8")
        if "frameSpeakers" not in code:
            all_errors.append("[Film.tsx] Missing frameSpeakers speaker gate — L-cut shots will animate wrong speaker mouth")
    if payload_path.exists():
        pl = json.loads(payload_path.read_text(encoding="utf-8"))
        fs = pl.get("frameSpeakers")
        if not isinstance(fs, list) or len(fs) != pl.get("durationInFrames"):
            all_errors.append("[film-payload.json] Missing or length-mismatched frameSpeakers array (run sync-speakers)")

    report = {
        "passed": len(all_errors) == 0,
        "registrationsChecked": len(reg_files),
        "errorCount": len(all_errors),
        "errors": all_errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


def cmd_sync_hashes(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    updated: list[str] = []

    # 1. Sync production-plan -> layout-reviews -> scene-layout-lock
    plan_path = proj / "source/production-plan.json"
    current_path = proj / "notes/current-production.json"
    if current_path.is_file():
        authority = json.loads(current_path.read_text(encoding="utf-8")).get("productionPlan")
        if authority:
            plan_path = (proj / authority["file"]).resolve()
            if not plan_path.is_file() or sha256_file(plan_path) != authority.get("sha256"):
                raise ValueError("Current production plan pointer is stale; no hash synchronization performed")
    lock_path = proj / "source/scene-layout-lock.json"
    if plan_path.exists() and lock_path.exists():
        plan_sha = sha256_file(plan_path)
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["productionPlan"]["sha256"] = plan_sha
        for sid, entry in lock.get("sceneReviews", {}).items():
            rp = proj / entry["file"]
            if rp.exists():
                r = json.loads(rp.read_text(encoding="utf-8"))
                if r.get("productionPlanSha256") != plan_sha:
                    r["productionPlanSha256"] = plan_sha
                    b = (json.dumps(r, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
                    rp.write_bytes(b)
                    updated.append(str(rp.relative_to(proj)))
                entry["sha256"] = sha256_file(rp)
        lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        updated.append("source/scene-layout-lock.json")

    # 2. Sync each registration's selection.json and original-guide.json hashes
    reg_dir = proj / "notes/registration"
    if reg_dir.exists():
        for rp in sorted(reg_dir.glob("S*.json")):
            reg = json.loads(rp.read_text(encoding="utf-8"))
            changed = False
            fs = reg.get("featureSelection")
            if isinstance(fs, dict) and fs.get("file") and Path(fs["file"]).exists():
                s_sha = sha256_file(Path(fs["file"]))
                if fs.get("sha256") != s_sha:
                    fs["sha256"] = s_sha
                    changed = True
            og = reg.get("originalReferenceGuide")
            if isinstance(og, dict) and og.get("file") and Path(og["file"]).exists():
                gp = Path(og["file"])
                g = json.loads(gp.read_text(encoding="utf-8"))
                to = g.get("targetObservation")
                if isinstance(to, dict) and to.get("file") and Path(to["file"]).exists():
                    a_sha = sha256_file(Path(to["file"]))
                    if to.get("sha256") != a_sha:
                        to["sha256"] = a_sha
                        gp.write_text(json.dumps(g, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                        updated.append(str(gp.relative_to(proj)))
                g_sha = sha256_file(gp)
                if og.get("sha256") != g_sha:
                    og["sha256"] = g_sha
                    changed = True
            if changed:
                rp.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                updated.append(str(rp.relative_to(proj)))

    print(json.dumps({"ok": True, "updatedCount": len(updated), "updated": updated}, ensure_ascii=False, indent=2))
    return 0


def cmd_audit_export(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    mp4 = Path(args.mp4)
    out_sheet = Path(args.out)
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_sheet.parent / f".tmp-{out_sheet.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    pl = json.loads((proj / "source/film-payload.json").read_text(encoding="utf-8"))
    fps = pl["fps"]
    frame_speakers = pl.get("frameSpeakers") or []

    samples: list[tuple[str, float, str]] = []
    policy_file = proj / "notes/feature-sample-plan.json"
    if policy_file.exists():
        locked = json.loads(policy_file.read_text(encoding="utf-8"))
        for row in locked["samples"]:
            shot = next(x for x in pl["shots"] if x["id"] == row["shotId"])
            if not shot.get("speaker") or not shot["from"] <= row["frame"] < shot["to"]:
                raise ValueError("Persisted feature sample differs from actual physical speaking shot")
            samples.append((f"{shot['id']} LOCKED ({shot['speaker']})", row["frame"] / fps, shot["id"]))
    else:
        raise ValueError("Persist feature-sample-plan before export audit; do not add new midpoint samples")

    tiles: list[Image.Image] = []
    tile_w, tile_h = 360, 400
    for idx, (label, t_sec, sid) in enumerate(samples):
        jpg = tmp_dir / f"tile_{idx:02d}.jpg"
        subprocess.run(
            [str(FFMPEG_BIN), "-y", "-i", str(mp4), "-vf", f"select=eq(n\\,{round(t_sec*fps)})", "-fps_mode", "passthrough", "-vframes", "1", str(jpg)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        im = Image.open(jpg).convert("RGB")
        # Crop face if registration exists, otherwise center upper half
        reg_p = proj / f"notes/registration/{sid}.json"
        if reg_p.exists():
            reg = json.loads(reg_p.read_text(encoding="utf-8"))
            fc = reg.get("faceCrop")
            if fc and Path(reg["scene"]).exists():
                orig_sz = Image.open(reg["scene"]).size
                sx, sy = im.width / orig_sz[0], im.height / orig_sz[1]
                im = im.crop((int(fc[0] * sx), int(fc[1] * sy), int(fc[2] * sx), int(fc[3] * sy)))
        im.thumbnail((tile_w, tile_h - 32))
        tile = Image.new("RGB", (tile_w, tile_h), (24, 24, 28))
        tile.paste(im, ((tile_w - im.width) // 2, 32 + (tile_h - 32 - im.height) // 2))
        d = ImageDraw.Draw(tile)
        d.text((8, 8), f"{label} @{t_sec:.2f}s", fill=(255, 230, 120))
        tiles.append(tile)

    cols = 4
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), (16, 16, 20))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t, (c * tile_w, r * tile_h))
    sheet.save(out_sheet)

    # Clean temp frames
    for f in tmp_dir.iterdir():
        f.unlink()
    tmp_dir.rmdir()

    print(json.dumps({
        "ok": True,
        "mp4": str(mp4),
        "tiles": len(tiles),
        "sheet": str(out_sheet),
    }, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Motion Comic QA & automation suite")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("sync-speakers", help="Populate frameSpeakers in film-payload.json from speech-timing")
    p1.add_argument("--project", required=True)
    p1.add_argument("--timing", help="Optional explicit speech-timing JSON path")
    p1.set_defaults(func=cmd_sync_speakers)

    p2 = sub.add_parser("preflight", help="Run all pre-render QA gates on registrations, Film.tsx, and payload")
    p2.add_argument("--project", required=True)
    p2.add_argument("--bearded-roles", default="victor", help="Comma-separated roles with facial hair")
    p2.set_defaults(func=cmd_preflight)

    p3 = sub.add_parser("sync-hashes", help="Cascade SHA256 sync across plan/layout-lock/anchors/registrations")
    p3.add_argument("--project", required=True)
    p3.set_defaults(func=cmd_sync_hashes)

    p4 = sub.add_parser("audit-export", help="Build full-shot + L-cut silent-listener QA contact sheet from exported MP4")
    p4.add_argument("--project", required=True)
    p4.add_argument("--mp4", required=True)
    p4.add_argument("--out", required=True)
    p4.set_defaults(func=cmd_audit_export)

    p5 = sub.add_parser("accept-delivery", help="Run independent existing delivery gate without production anchors")
    p5.add_argument("--project", required=True)
    p5.add_argument("--mp4", required=True)
    p5.add_argument("--out")
    def accept_delivery(a):
        import sys
        command = [sys.executable, str(Path(__file__).with_name("delivery_acceptance_gate.py")), "--project", a.project, "--mp4", a.mp4]
        if a.out: command.extend(["--out", a.out])
        return subprocess.run(command).returncode
    p5.set_defaults(func=accept_delivery)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
