"""Classify actual encoded body pixels against every shot, not adjacent frames.

Consumes a scene-state manifest (views[shot].cleanPlate and frames[].shot).
ROI and error tolerance are project decisions, not universal quality gates.
This does not validate head registration, natural cuts or normal-speed playback.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image


def classify(actual, templates, expected, tolerance):
    scores = {key: float(np.abs(actual - image).mean())
              for key, image in templates.items()}
    best = min(scores, key=scores.get)
    return {"expectedShot": expected, "detectedShot": best,
            "expectedMAE": scores[expected], "bestMAE": scores[best],
            "passed": best == expected and scores[expected] <= tolerance}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg', required=True)
    parser.add_argument('--project-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--video', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--analysis-size', type=int, nargs=2, required=True)
    parser.add_argument('--body-roi', type=int, nargs=4, required=True)
    parser.add_argument('--maximum-mae', type=float, required=True)
    args = parser.parse_args()
    plan = json.loads(args.manifest.read_text())
    width, height = args.analysis_size
    x0, y0, x1, y1 = args.body_roi
    assert 0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height
    assert args.maximum_mae > 0
    assert len(plan['frames']) == plan['frameCount']
    templates = {
        shot: np.asarray(Image.open(args.project_root / view['cleanPlate'])
                         .convert('RGB').resize((width, height), Image.Resampling.BILINEAR)
                         .crop(tuple(args.body_roi)), dtype=np.float32)
        for shot, view in plan['views'].items()
    }
    assert len(templates) >= 2, 'Shot identity requires competing templates'
    # Positive and deliberately wrong expectations must yield opposite results.
    keys = list(templates)
    positive = classify(templates[keys[0]], templates, keys[0], args.maximum_mae)
    negative = classify(templates[keys[0]], templates, keys[1], args.maximum_mae)
    assert positive['passed'] and not negative['passed'], 'Classifier fixture failed'
    process = subprocess.Popen([
        args.ffmpeg, '-v', 'error', '-xerror', '-i', str(args.video),
        '-map', '0:v:0', '-vf', f'scale={width}:{height}:flags=bilinear',
        '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    rows, cuts, failures, negative_cuts = [], [], [], []
    previous = None
    for index, state in enumerate(plan['frames']):
        buf = process.stdout.read(width * height * 3)
        if len(buf) != width * height * 3:
            raise ValueError(f'Incomplete frame {index}')
        actual = np.frombuffer(buf, dtype=np.uint8).reshape(height, width, 3)
        crop = actual[y0:y1, x0:x1].astype(np.float32)
        row = {'reviewFrame': index, 'sourceFrame': state.get('sourceFrame'),
               **classify(crop, templates, state['shot'], args.maximum_mae)}
        rows.append(row)
        if not row['passed']:
            failures.append(row)
        if state['shot'] != previous:
            cuts.append(row)
            wrong = next(key for key in keys if key != state['shot'])
            negative_cuts.append({'reviewFrame': index, 'deliberateWrongShot': wrong,
                                  'rejected': not classify(crop, templates, wrong,
                                                          args.maximum_mae)['passed']})
        previous = state['shot']
    assert process.stdout.read(1) == b'', 'Export has extra frames'
    assert process.wait() == 0, 'Decode failed'
    assert all(item['rejected'] for item in negative_cuts), 'Negative cut fixture failed'
    report = {'video': str(args.video.resolve()),
              'sha256': hashlib.sha256(args.video.read_bytes()).hexdigest(),
              'manifestSha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
              'analysisSize': args.analysis_size, 'bodyROI': args.body_roi,
              'projectMaximumMAE': args.maximum_mae, 'decodedFrames': len(rows),
              'maximumExpectedMAE': max(row['expectedMAE'] for row in rows),
              'firstFrameOfEachShot': cuts, 'perFrame': rows, 'failures': failures,
              'negativeFixtures': negative_cuts, 'passed': not failures,
              'limits': 'Body shot identity in this ROI only. Not head/body geometry, '
                        'browser race reproduction, natural cuts, voice or C1 approval.'}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in (
        'passed', 'decodedFrames', 'maximumExpectedMAE', 'firstFrameOfEachShot', 'failures')},
        ensure_ascii=False))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
