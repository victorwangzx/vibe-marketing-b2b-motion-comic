"""Check an explicitly fixed scene region survived feature compositing exactly.

This proves pixel preservation only, not correct anatomy or character identity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('config',type=Path)
    args=parser.parse_args()
    cfg=json.loads(args.config.read_text())
    rows=[]
    for case in cfg['cases']:
        source=Image.open(case['source']).convert('RGBA')
        result=Image.open(case['result']).convert('RGBA')
        assert source.size==result.size
        box=tuple(case['box'])
        same=np.array_equal(np.asarray(source.crop(box)),np.asarray(result.crop(box)))
        rows.append({**case,'pixelsUnchanged':same,'sourceSha256':hashlib.sha256(Path(case['source']).read_bytes()).hexdigest(),'resultSha256':hashlib.sha256(Path(case['result']).read_bytes()).hexdigest()})
    report={'passed':all(row['pixelsUnchanged'] for row in rows),'scope':'fixed-region pixel preservation only; not identity, anatomy or C1','cases':rows}
    output=Path(cfg['output'])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))
    if not report['passed']:
        raise SystemExit(1)

if __name__=='__main__':
    main()
