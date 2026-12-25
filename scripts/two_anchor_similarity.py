#!/usr/bin/env python3
# coding: utf-8
"""Two homologous anchors → one similarity (length + tilt).

底图两个锚点给出线段长度与倾角。元件两个同名锚点变换后：
  - 跨距必须等于底图锚点间距
  - 连线倾角必须对齐底图该线段倾角
再由同名端点定平移。整对（嘴两角 / 眼对外眼角）只此一次相似变换。

Forbidden: per-eye scale/rotate/translate, sharedCompactness, bbox/alpha sizing.
"""
from __future__ import annotations

import math
import numpy as np


def segment(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    v = b - a
    length = float(np.linalg.norm(v))
    if not np.isfinite([*a, *b]).all() or length <= 0:
        raise ValueError("Degenerate two-anchor segment")
    angle = float(np.arctan2(v[1], v[0]))
    return {
        "a": a.tolist(),
        "b": b.tolist(),
        "vector": v.tolist(),
        "length": length,
        "angleRad": angle,
        "angleDeg": math.degrees(angle),
    }


def similarity_from_anchors(source_pair, target_pair):
    """Map source[L,R] → target[L,R] by uniform scale + rotate + translate."""
    src = segment(source_pair[0], source_pair[1])
    tgt = segment(target_pair[0], target_pair[1])
    scale = tgt["length"] / src["length"]
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Invalid non-finite scale or degeneracy")
    d_angle = tgt["angleRad"] - src["angleRad"]
    cs, sn = math.cos(d_angle), math.sin(d_angle)
    m2 = scale * np.array([[cs, -sn], [sn, cs]], float)
    left = np.asarray(source_pair[0], float)
    t_left = np.asarray(target_pair[0], float)
    matrix = np.eye(3)
    matrix[:2, :2] = m2
    matrix[:2, 2] = t_left - m2 @ left
    report = {
        "source": src,
        "target": tgt,
        "scale": scale,
        "rotationRad": d_angle,
        "rotationDeg": math.degrees(d_angle),
        "rule": "element-anchor-length==base-anchor-length; element-anchor-tilt==base-anchor-tilt",
        "matrix3x3": matrix.tolist(),
    }
    verify_mapped_anchors(source_pair, target_pair, matrix)
    return matrix, report


def apply_point(matrix, point):
    p = np.asarray([*point, 1.0], float)
    out = matrix @ p
    return out[:2]


def verify_mapped_anchors(source_pair, target_pair, matrix, tol=1e-6):
    """After transform, source anchors must land on target anchors (zero residual)."""
    m = np.asarray(matrix, float)
    for i, label in enumerate(("left", "right")):
        got = apply_point(m, source_pair[i])
        want = np.asarray(target_pair[i], float)
        err = float(np.linalg.norm(got - want))
        if err > tol:
            raise ValueError(f"Two-anchor similarity misses {label} target (err={err})")
    src_len = segment(source_pair[0], source_pair[1])["length"]
    tgt_len = segment(target_pair[0], target_pair[1])["length"]
    mapped_len = segment(apply_point(m, source_pair[0]), apply_point(m, source_pair[1]))["length"]
    if abs(mapped_len - tgt_len) > max(1e-6, 1e-9 * tgt_len):
        raise ValueError("Mapped element length does not equal base-image anchor length")
    src_ang = segment(source_pair[0], source_pair[1])["angleRad"]
    tgt_ang = segment(target_pair[0], target_pair[1])["angleRad"]
    mapped_ang = segment(apply_point(m, source_pair[0]), apply_point(m, source_pair[1]))["angleRad"]
    # wrap angle residual into [-pi, pi]
    resid = (mapped_ang - tgt_ang + math.pi) % (2 * math.pi) - math.pi
    if abs(resid) > 1e-6:
        raise ValueError("Mapped element tilt does not equal base-image anchor tilt")
    return {
        "lengthMatch": True,
        "tiltMatch": True,
        "sourceLength": src_len,
        "targetLength": tgt_len,
        "mappedLength": mapped_len,
        "sourceAngleDeg": math.degrees(src_ang),
        "targetAngleDeg": math.degrees(tgt_ang),
        "mappedAngleDeg": math.degrees(mapped_ang),
    }


def _self_test():
    source = [[10.0, 20.0], [50.0, 20.0]]  # length 40, angle 0
    target = [[100.0, 100.0], [100.0, 180.0]]  # length 80, angle 90°
    m, report = similarity_from_anchors(source, target)
    assert abs(report["scale"] - 2.0) < 1e-9
    assert abs(report["rotationDeg"] - 90.0) < 1e-6
    verify_mapped_anchors(source, target, m)
    return {"passed": True, "report": report}


if __name__ == "__main__":
    import json
    print(json.dumps(_self_test(), ensure_ascii=False))
