"""Enforce an explicitly frozen project caption profile before raster/render.

Does not authorize moving captions around scene subjects or changing defaults.
"""
import argparse
import hashlib
import json
from pathlib import Path


def require(actual, lock_path):
    lock = json.loads(Path(lock_path).read_text())
    if lock.get('schemaVersion') != 1 or not lock.get('evidence'):
        raise ValueError('Caption placement lock needs schemaVersion1 and actual approval evidence')
    for key, expected in lock['fixed'].items():
        value = actual.get(key)
        equal = (abs(value-expected) < 1e-6 if isinstance(value, (int, float)) and isinstance(expected, (int, float)) else value == expected)
        if not equal:
            raise ValueError(f'Frozen caption placement/profile changed: {key} actual={value!r}, locked={expected!r}. Scene overlap is not permission to move subtitles.')
    fixed = lock['fixed']
    for row in actual.get('rows', []):
        bounds = row['panelBounds']
        if (abs((bounds[1]+bounds[3])/2-fixed['panelCenterY']) > 1e-6
                or abs(bounds[3]-bounds[1]-fixed['panelHeight']) > 1e-6
                or abs(row['baselineY']-fixed['textBaselineY']) > 1e-6):
            raise ValueError('Frozen caption cue placement changed: '+row['id'])
        for key in ['fontFile', 'fontSha256', 'fontSizePx']:
            if row.get(key) != fixed[key]:
                raise ValueError('Frozen caption cue font changed: '+row['id']+'/'+key)
        if row.get('offsetY', 0) != 0 or row.get('translateY', 0) != 0:
            raise ValueError('Per-cue caption offset forbidden: '+row['id'])
    return {'passed': True, 'lockSha256': hashlib.sha256(Path(lock_path).read_bytes()).hexdigest(),
            'fixed': lock['fixed'], 'scope': 'Exact frozen profile only; actual rendered pixels still require inspection'}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--lock', type=Path, required=True)
    p.add_argument('--layout', type=Path, required=True)
    p.add_argument('--report', type=Path)
    a = p.parse_args()
    try:
        result = require(json.loads(a.layout.read_text()), a.lock)
    except (ValueError, KeyError, OSError) as ex:
        result = {'passed': False, 'errors': [str(ex)]}
    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result['passed'] else 1)
