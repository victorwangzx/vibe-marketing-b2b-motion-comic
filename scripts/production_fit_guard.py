#!/usr/bin/env python3
# coding: utf-8
"""Pre-write production guard inside register_scene_features.py.

Blocks common motion-comic defects BEFORE mouth/eye layer PNGs are written:
1. Eye-vs-mouth tilt mismatch (catches tilted eyes or crooked mouth).
2. Eye clear polygon tilt vs outer canthus tilt + anchor coverage (catches eyebrow box / clipped corners).
3. Eye/mouth span ratio sanity (catches extreme oversized eyes or oversized mouth).
4. Nose-tip protection on bare-face pixels (catches erased noses).
5. Upper-lip + lower-lip residual hair on bare-face pixels for bearded roles (catches double mustache).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

DEFAULT_BEARDED_ROLES = {"victor"}
MAX_EYE_MOUTH_TILT_DIFF_DEG = 10.0
MAX_EYE_POLY_TILT_DIFF_DEG = 10.0
EYE_TO_MOUTH_SPAN_MIN = 1.15
EYE_TO_MOUTH_SPAN_MAX = 3.00
NOSE_CHANGED_RATIO_MAX = 0.15
UPPER_HAIR_DARK_RATIO_MAX = 0.16
LOWER_HAIR_DARK_RATIO_MAX = 0.14


def _poly_bbox(poly: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [float(p[0]) for p in poly]
    ys = [float(p[1]) for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _poly_center(poly: list[list[float]]) -> tuple[float, float]:
    xs = [float(p[0]) for p in poly]
    ys = [float(p[1]) for p in poly]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def _angle_deg(a: list[float], b: list[float]) -> float:
    return math.degrees(math.atan2(float(b[1]) - float(a[1]), float(b[0]) - float(a[0])))


def _angle_diff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _is_bearded(config: dict[str, Any]) -> bool:
    if config.get("beardedRole") is True or config.get("originalMouthHairClearanceRequired") is True:
        return True
    role = str(config.get("role", "")).strip().lower()
    return role in DEFAULT_BEARDED_ROLES


def require_fit(
    config: dict[str, Any],
    orig_rgb: np.ndarray,
    bare_rgb: np.ndarray,
) -> dict[str, Any]:
    """Validate placement geometry and bare-face pixels before emitting feature PNGs."""
    errors: list[str] = []
    metrics: dict[str, Any] = {}
    sid = config.get("id", "unknown")

    mouth_corners = config.get("targetMouthCorners") or []
    eye_refs = config.get("targetEyeReferences") or []
    eye_polys = config.get("eyeClearPolygons") or []
    mouth_polys = config.get("mouthClearPolygons") or []

    # 1. Eye vs mouth tilt + span ratio (when both exist)
    if len(mouth_corners) == 2 and len(eye_refs) == 2:
        m0, m1 = sorted(mouth_corners, key=lambda p: p[0])
        e0, e1 = sorted(eye_refs, key=lambda p: p[0])
        m_len = math.dist(m0, m1)
        e_len = math.dist(e0, e1)
        m_ang = _angle_deg(m0, m1)
        e_ang = _angle_deg(e0, e1)
        tilt_diff = _angle_diff(e_ang, m_ang)
        max_tilt = float(config.get("allowMouthEyeTiltDiffDeg", MAX_EYE_MOUTH_TILT_DIFF_DEG))
        metrics.update(
            {
                "mouthSpanPx": round(m_len, 2),
                "eyeSpanPx": round(e_len, 2),
                "mouthAngleDeg": round(m_ang, 2),
                "eyeAngleDeg": round(e_ang, 2),
                "eyeMouthTiltDiffDeg": round(tilt_diff, 2),
            }
        )
        if tilt_diff > max_tilt:
            errors.append(
                f"[{sid}] Eye/mouth tilt mismatch {tilt_diff:.1f}deg > {max_tilt:.1f}deg "
                f"(eye={e_ang:.1f}deg, mouth={m_ang:.1f}deg — crooked eyes or mouth anchors)"
            )
        if m_len > 1e-6:
            ratio = e_len / m_len
            metrics["eyeToMouthSpanRatio"] = round(ratio, 3)
            if not (EYE_TO_MOUTH_SPAN_MIN <= ratio <= EYE_TO_MOUTH_SPAN_MAX):
                errors.append(
                    f"[{sid}] Eye/mouth span ratio {ratio:.2f} outside [{EYE_TO_MOUTH_SPAN_MIN},{EYE_TO_MOUTH_SPAN_MAX}] "
                    f"(eye={e_len:.1f}px, mouth={m_len:.1f}px — oversized eyes or mouth)"
                )

    # 2. Eye clear polygons vs eye outer corners
    if len(eye_polys) == 2 and len(eye_refs) == 2:
        c0 = _poly_center(eye_polys[0])
        c1 = _poly_center(eye_polys[1])
        ordered_polys = eye_polys if c0[0] <= c1[0] else [eye_polys[1], eye_polys[0]]
        if c0[0] > c1[0]:
            c0, c1 = c1, c0
        r0, r1 = sorted(eye_refs, key=lambda p: p[0])
        eye_span = math.dist(r0, r1)
        ref_ang = _angle_deg(r0, r1)
        poly_ang = _angle_deg(list(c0), list(c1))
        poly_tilt_diff = _angle_diff(ref_ang, poly_ang)
        metrics["eyePolyTiltDiffDeg"] = round(poly_tilt_diff, 2)
        if poly_tilt_diff > MAX_EYE_POLY_TILT_DIFF_DEG:
            errors.append(
                f"[{sid}] Eye clear polygons misaligned with eye corners "
                f"(polyAngle={poly_ang:.1f}deg vs refAngle={ref_ang:.1f}deg — possible eyebrow mis-selection)"
            )
        margin = max(4.0, eye_span * 0.06)
        for idx, (poly, ref) in enumerate(zip(ordered_polys, [r0, r1])):
            x0, y0, x1, y1 = _poly_bbox(poly)
            if not (x0 - margin <= ref[0] <= x1 + margin and y0 - margin <= ref[1] <= y1 + margin):
                errors.append(
                    f"[{sid}] Eye outer corner #{idx} {ref} outside eyeClearPolygon bbox {[x0, y0, x1, y1]}"
                )

    # 3. Mouth corners inside mouth clear polygon
    if mouth_polys and len(mouth_corners) == 2:
        mx0, my0, mx1, my1 = _poly_bbox(mouth_polys[0])
        m_span = math.dist(mouth_corners[0], mouth_corners[1])
        m_margin = max(3.0, m_span * 0.05)
        for idx, mc in enumerate(mouth_corners):
            if not (mx0 - m_margin <= mc[0] <= mx1 + m_margin and my0 - m_margin <= mc[1] <= my1 + m_margin):
                errors.append(
                    f"[{sid}] Mouth corner #{idx} {mc} outside mouthClearPolygon bbox {[mx0, my0, mx1, my1]}"
                )

    # 4. Nose protection & bearded-role upper/lower lip hair residual on actual bare_rgb
    if len(eye_refs) == 2 and len(mouth_corners) == 2:
        orig = orig_rgb.astype(np.int16)
        bare = bare_rgb.astype(np.int16)
        h, w = bare.shape[:2]
        eye_y = (float(eye_refs[0][1]) + float(eye_refs[1][1])) / 2.0
        mouth_y = (float(mouth_corners[0][1]) + float(mouth_corners[1][1])) / 2.0
        em_dist = mouth_y - eye_y
        if em_dist > 15:
            nose_y0 = max(0, int(eye_y + em_dist * 0.45))
            nose_y1 = min(h, int(eye_y + em_dist * 0.72))
            mx_lo = max(0, int(min(mouth_corners[0][0], mouth_corners[1][0])))
            mx_hi = min(w, int(max(mouth_corners[0][0], mouth_corners[1][0])))
            if nose_y1 > nose_y0 and mx_hi > mx_lo:
                diff_nose = np.abs(orig[nose_y0:nose_y1, mx_lo:mx_hi] - bare[nose_y0:nose_y1, mx_lo:mx_hi]).sum(axis=2) > 25
                changed_ratio = float(diff_nose.mean())
                metrics["noseChangedRatio"] = round(changed_ratio, 4)
                if changed_ratio > NOSE_CHANGED_RATIO_MAX:
                    errors.append(
                        f"[{sid}] bare-face modified {changed_ratio*100:.1f}% of nose zone "
                        f"y=[{nose_y0}..{nose_y1}] (possible erased nose)"
                    )

        if _is_bearded(config) and "skinSample" in config and "rgb" in config["skinSample"]:
            skin = np.array(config["skinSample"]["rgb"], dtype=np.int16)
            skin_lum = float(skin.mean())
            mc_lo, mc_hi = sorted(mouth_corners, key=lambda p: p[0])
            m_width = max(10.0, float(mc_hi[0]) - float(mc_lo[0]))
            cx = int((float(mc_lo[0]) + float(mc_hi[0])) / 2.0)

            # Upper-lip mustache band (immediately above mouth line, stopping below nose)
            uy1 = max(0, int(mouth_y - 3))
            uy0 = max(0, int(mouth_y - max(12.0, min(em_dist * 0.24, m_width * 0.16))))
            ux0 = max(0, int(cx - m_width * 0.32))
            ux1 = min(w, int(cx + m_width * 0.32))
            if uy1 > uy0 and ux1 > ux0:
                upatch = bare[uy0:uy1, ux0:ux1]
                udark = (skin_lum - upatch.mean(axis=2)) > 40
                uratio = float(udark.mean())
                metrics["upperLipHairDarkRatio"] = round(uratio, 4)
                if uratio > UPPER_HAIR_DARK_RATIO_MAX:
                    errors.append(
                        f"[{sid}] Bearded role '{config.get('role')}' has {uratio*100:.1f}% dark pixels in upper-lip zone "
                        f"y=[{uy0}..{uy1}] on bare-face (uncleaned upper mustache — will cause double mustache)"
                    )

            # Lower-lip soul-patch band (center tuft immediately under lower lip)
            ly0 = min(h, int(mouth_y + 4))
            ly1 = min(h, int(mouth_y + max(16.0, m_width * 0.14)))
            lx0 = max(0, int(cx - m_width * 0.10))
            lx1 = min(w, int(cx + m_width * 0.10))
            if ly1 > ly0 and lx1 > lx0:
                lpatch = bare[ly0:ly1, lx0:lx1]
                ldark = (skin_lum - lpatch.mean(axis=2)) > 40
                lratio = float(ldark.mean())
                metrics["lowerLipHairDarkRatio"] = round(lratio, 4)
                if lratio > LOWER_HAIR_DARK_RATIO_MAX:
                    errors.append(
                        f"[{sid}] Bearded role '{config.get('role')}' has {lratio*100:.1f}% dark pixels in lower-lip zone "
                        f"y=[{ly0}..{ly1}] on bare-face (uncleaned soul patch — will cause double beard)"
                    )

    report = {
        "schemaVersion": 1,
        "passed": len(errors) == 0,
        "shotId": sid,
        "beardedRoleChecked": _is_bearded(config),
        "metrics": metrics,
        "errors": errors,
        "scope": "Pre-write production geometry and bare-face cleanup guard inside register_scene_features.",
    }
    if errors:
        raise ValueError("Production fit guard rejected registration:\n" + "\n".join(errors))
    return report
