"""Alpha-separate an explicitly traced feature; never paint or upscale RGB.

Polygon coordinates are measured on the approved raster, not invented anatomy.
The result is a candidate until edge and actual scene inspection pass.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('config', type=Path)
c = json.loads(p.parse_args().config.read_text())
source = Path(c['source'])
digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert digest == c['sourceSha256'], 'Approved source changed'
im = Image.open(source).convert('RGBA')
box = tuple(c['box'])
crop = im.crop(box)
aa = int(c.get('alphaSupersampling', 1))
assert 1 <= aa <= 8
mask = Image.new('L', (crop.width*aa, crop.height*aa))
ImageDraw.Draw(mask).polygon([((x-box[0])*aa, (y-box[1])*aa) for x,y in c['polygon']], fill=255)
if aa > 1:
    mask = mask.resize(crop.size, Image.Resampling.LANCZOS)
pixels = np.asarray(crop).copy()
pixels[...,3] = np.minimum(pixels[...,3], np.asarray(mask))
result = Image.fromarray(pixels)
out = Path(c['output'])
out.parent.mkdir(parents=True, exist_ok=True)
result.save(out)
assert np.array_equal(np.asarray(result)[...,:3], np.asarray(crop)[...,:3])
report = {**c, 'status':'candidate-native-pixel-alpha-extraction',
          'method':'Original RGB unchanged; explicit polygon alpha mask only; no resize, color change or painting',
          'nativeSize':list(result.size), 'rgbExactToApprovedSource':True,
          'outputSha256':hashlib.sha256(out.read_bytes()).hexdigest()}
out.with_suffix('.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
print(json.dumps(report, ensure_ascii=False))
