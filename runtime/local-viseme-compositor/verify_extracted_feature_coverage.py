"""Verify original RGB and explicit inspected feature landmarks, not identity.

Samples must cover the intended artwork's different components; a passing set
does not prove that every edge of the feature is complete. Inspect the full
source/alpha comparison and actual scene separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument('config', type=Path)
p.add_argument('--cel', type=Path)
p.add_argument('--report', type=Path)
a = p.parse_args()
c = json.loads(a.config.read_text())
if a.cel and not a.report:
    p.error('--cel override requires a separate --report')
source = Path(c['source'])
cel = a.cel or Path(c['cel'])
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert digest(source) == c['sourceSha256'], 'Approved source changed'
src = Image.open(source).convert('RGBA').crop(tuple(c['box']))
art = Image.open(cel).convert('RGBA')
assert src.size == art.size, 'Native crop size changed'
rgb_exact = np.array_equal(np.asarray(src)[..., :3], np.asarray(art)[..., :3])
rows = []
for point in c['requiredPoints']:
    x, y = point['sourcePoint']
    local = (x-c['box'][0], y-c['box'][1])
    rgba = art.getpixel(local)
    rows.append({**point, 'actualRGBA': list(rgba),
                 'passed': rgba[3] >= point['minAlpha']})
report = {'source': str(source), 'sourceSha256': digest(source),
          'cel': str(cel), 'celSha256': digest(cel),
          'nativeSize': list(art.size), 'rgbExactToSource': rgb_exact,
          'coveragePoints': rows,
          'passed': rgb_exact and all(r['passed'] for r in rows),
          'limits': 'Original RGB and named inspected sample coverage only. Not full-edge coverage, scene identity, natural performance, audio or C1.'}
out = a.report or Path(c['report'])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
print(json.dumps(report, ensure_ascii=False))
raise SystemExit(0 if report['passed'] else 1)
