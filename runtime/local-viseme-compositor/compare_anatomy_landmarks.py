"""Diagnostic only: align existing face pixels by nose/chin, never redraw them.

Coordinates are explicitly hand-inspected landmarks, not an automatic detector.
The output is an enlarged QA comparison, not a production image/feature asset.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def main():
    p = argparse.ArgumentParser()
    p.add_argument('config', type=Path)
    cfg = json.loads(p.parse_args().config.read_text())
    w, h = 260, 360
    target_nose = np.array([130., 85.])
    target_chin = np.array([130., 305.])
    contact = Image.new('RGB', (w * len(cfg['cases']), h + 28), '#eee3d3')
    results = []
    for index, case in enumerate(cfg['cases']):
        nose, chin = np.array(case['nose'], float), np.array(case['chin'], float)
        vector = chin - nose
        distance = float(np.linalg.norm(vector))
        down = vector / distance
        right = np.array([down[1], -down[0]])
        scale = distance / float(np.linalg.norm(target_chin - target_nose))
        matrix = np.column_stack((right, down)) * scale
        offset = nose - matrix @ target_nose
        coefficients = (matrix[0, 0], matrix[0, 1], offset[0], matrix[1, 0], matrix[1, 1], offset[1])
        original = Image.open(case['image']).convert('RGB')
        aligned = original.transform((w, h), Image.Transform.AFFINE, coefficients, Image.Resampling.BICUBIC)
        draw = ImageDraw.Draw(aligned)
        for y in (85, 305):
            draw.line((0, y, w, y), fill='#23a7ae', width=1)
        draw.line((130, 0, 130, h), fill='#23a7ae', width=1)
        contact.paste(aligned, (index*w, 0))
        ImageDraw.Draw(contact).text((index*w+5, h+7), case['label'], fill='#222222')
        results.append({'label':case['label'], 'image':case['image'], 'nose':case['nose'], 'chin':case['chin'], 'sourceNoseChinPixels':distance, 'method':'manual nose/chin; rigid similarity only; approximate QA guides, not automatic anatomy measurement'})
    output = Path(cfg['output'])
    output.parent.mkdir(parents=True, exist_ok=True)
    contact.save(output)
    output.with_suffix('.json').write_text(json.dumps({'diagnosticOnly':True, 'cases':results}, ensure_ascii=False, indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
