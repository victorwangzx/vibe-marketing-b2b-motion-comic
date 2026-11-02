"""Package master-referenced generated art into registered transparent cels.

Config specifies per-state atlas regions and ink widths. This only crops,
normalizes and packages existing art; it never invents character drawings.
Library remains candidate pending actual scene and frozen-audio proof.
"""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image, ImageDraw
import numpy as np


def primary_components(alpha, count):
    active = alpha > 32
    seen = np.zeros(active.shape, dtype=bool)
    groups = []
    h, w = active.shape
    for y, x in zip(*np.where(active)):
        if seen[y, x]:
            continue
        todo = [(int(y), int(x))]
        seen[y, x] = True
        group = []
        while todo:
            yy, xx = todo.pop()
            group.append((yy, xx))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yn, xn = yy+dy, xx+dx
                    if 0 <= yn < h and 0 <= xn < w and active[yn, xn] and not seen[yn, xn]:
                        seen[yn, xn] = True
                        todo.append((yn, xn))
        groups.append(group)
    keep = np.zeros_like(alpha)
    for group in sorted(groups, key=len, reverse=True)[:count]:
        for y, x in group:
            keep[max(0,y-1):min(h,y+2),max(0,x-1):min(w,x+2)] = 255
    return np.minimum(alpha, keep)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def package(config):
    master = Path(config['master'])
    target = Path(config['target'])
    target.mkdir(parents=True, exist_ok=True)
    sources = target / 'source-controls'
    sources.mkdir(exist_ok=True)
    atlas_source = Path(config['atlas'])
    atlas_path = sources / 'master-referenced-atlas.png'
    if atlas_source.resolve() != atlas_path.resolve():
        atlas_path.write_bytes(atlas_source.read_bytes())
    atlas = Image.open(atlas_path).convert('RGBA')
    records = {'mouth': {}, 'eyes': {}}
    for kind, states in config['states'].items():
        canvas = (512, 256) if kind == 'mouth' else (768, 256)
        (target / kind).mkdir(exist_ok=True)
        for state, spec in states.items():
            state_atlas = atlas
            state_atlas_path = atlas_path
            if spec.get('sourceImage'):
                external = Path(spec['sourceImage'])
                state_atlas_path = sources / external.name
                if external.resolve() != state_atlas_path.resolve():
                    state_atlas_path.write_bytes(external.read_bytes())
                state_atlas = Image.open(state_atlas_path).convert('RGBA')
            box = tuple(round(v * (state_atlas.width if i % 2 == 0 else state_atlas.height))
                        for i, v in enumerate(spec['region']))
            art = state_atlas.crop(box)
            a = np.array(art)
            a[:, :, 3][a[:, :, 3] < 24] = 0
            if kind == 'eyes':
                r, g, blue = (a[:, :, i].astype(float) for i in range(3))
                # Remove warm pale eyelid fill; preserve dark lash/iris ink
                # and near-neutral sclera. Source-specific review is required.
                skin = (r > 155) & (r-g > 24) & (g-blue > 18) & (blue < 165)
                a[:, :, 3][skin] = 0
            a[:, :, 3] = primary_components(a[:, :, 3], 1 if kind == 'mouth' else 2)
            a[a[:, :, 3] == 0] = 0
            art = Image.fromarray(a)
            bounds = art.getchannel('A').getbbox()
            if bounds is None:
                raise ValueError((kind, state, box))
            art = art.crop(bounds)
            control = sources / f'{kind}-{state}.png'
            art.save(control)
            width = spec['width']
            height = round(art.height * width / art.width * spec.get('heightScale', 1))
            if height > canvas[1] - 24:
                raise ValueError(f'{kind}/{state} too tall: {height}')
            art = art.resize((width, height), Image.Resampling.LANCZOS)
            cel = Image.new('RGBA', canvas)
            cel.alpha_composite(art, ((canvas[0]-width)//2, (canvas[1]-height)//2))
            arr = np.array(cel)
            arr[:, :, 3][arr[:, :, 3] < 8] = 0
            arr[arr[:, :, 3] == 0] = 0
            cel = Image.fromarray(arr)
            path = target / kind / f'{state}.png'
            cel.save(path)
            records[kind][state] = {
                'path': str(path), 'sha256': sha(path), 'source': str(control),
                'sourceSha256': sha(control), 'atlasRegionPixels': box,
                'sourceAtlas': str(state_atlas_path), 'sourceAtlasSha256': sha(state_atlas_path),
                'heightScale': spec.get('heightScale', 1),
                'characterMaster': str(master), 'characterMasterSha256': sha(master),
                'operation': 'master-referenced ImageGen constrained feature drawing; crop, alpha residue cleanup, uniform scale, center registration',
                'canvas': list(canvas), 'centerAnchor': [canvas[0]/2, canvas[1]/2],
                'contentBBox': list(cel.getchannel('A').getbbox()),
                'status': 'candidate-static-master-comparison-required',
            }
    sheet = Image.new('RGB', (1536, 960), '#dfdad1')
    draw = ImageDraw.Draw(sheet)
    for i, name in enumerate(('OPEN', 'HALF', 'CLOSED')):
        art = Image.open(target / 'eyes' / f'{name}.png')
        art.thumbnail((480, 210))
        sheet.paste(art, (i*512+(512-art.width)//2, 15), art)
        draw.text((i*512+18, 240), f'eyes/{name}', fill='#29231f')
    for i, name in enumerate(('REST', 'MBP', 'AH', 'EE', 'O', 'U')):
        art = Image.open(target / 'mouth' / f'{name}.png')
        x, y = i%3*512, 300+i//3*320
        sheet.paste(art, (x, y), art)
        draw.text((x+18, y+270), f'mouth/{name}', fill='#29231f')
    sheet.save(target / 'contact.png')
    manifest = {
        'schemaVersion': '1.0', 'role': config['role'], 'version': 'v1.0',
        'angle': config['angle'], 'canonicalOrientation': config['orientation'],
        'author': 'Victor使用Codex制作', 'createdDate': '2026-10-20',
        'status': 'candidate-static-review-and-shot-proof-required',
        'characterMaster': str(master), 'characterMasterSha256': sha(master),
        'masterApproval': config.get('masterApproval', 'existing-master'),
        'sourceAtlas': str(atlas_path), 'sourceAtlasSha256': sha(atlas_path),
        'mouthCanvas': [512,256], 'eyesCanvas': [768,256],
        'coordinateSystem': 'cel top-left pixels; center anchor, no automatic mirroring',
        'transparentFeatureOnly': True, 'states': records,
        'releaseGate': 'Actual scene bare-face registration, composite states and 5-10 second frozen-audio proof required before production use.',
        'sourceScript': str(Path(__file__).resolve()),
    }
    (target / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    print(target)


if __name__ == '__main__':
    for config in json.loads(Path(sys.argv[1]).read_text()):
        package(config)
