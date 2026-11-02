"""Prepare registered shared-library shots; no new eye/mouth/skin painting.

Existing clean-plate pixels are composited through explicit registered feature
masks over the selected complete scene. All pixels outside masks stay exact.
Independent views continue after a failed dependency; failures remain visible.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path)
    p.add_argument('--only',help='Comma-separated actual view IDs')
    a=p.parse_args()
    m=json.loads(a.manifest.read_text())
    project=Path(m['projectRoot'])
    root=project/m['outputRoot']
    selected=set(a.only.split(',')) if a.only else None
    results=[]
    errors=[]
    for item in m['views']:
        if selected and item['id'] not in selected:
            continue
        try:
            scene=project/item['scene']
            old_plate=project/item['bareSource']
            mouth=json.loads((project/item['mouthConfig']).read_text())
            eyes=json.loads((project/item['eyesConfig']).read_text())
            mouth.update(item.get('mouthOverrides',{}))
            eyes.update(item.get('eyeOverrides',{}))
            original=Image.open(scene).convert('RGBA')
            plate=Image.open(old_plate).convert('RGBA')
            if original.size!=plate.size:
                raise ValueError('Complete-scene/clean-plate coordinate systems differ')
            source_hash=sha(scene)
            mask=Image.new('L',original.size)
            d=ImageDraw.Draw(mask)
            for polygon in [mouth['clearPolygon']]+eyes['clearPolygons']:
                d.polygon([tuple(v) for v in polygon],fill=255)
            bare=Image.composite(plate,original,mask)
            outside=np.array(mask)==0
            if not np.array_equal(np.array(bare)[outside],np.array(original)[outside]):
                raise ValueError('Unmasked scene pixels changed')
            bare_path=project/item['bareOutput']
            bare_path.parent.mkdir(parents=True,exist_ok=True)
            bare.save(bare_path)
            out=root/item['id']
            for kind,cfg in [('mouth',mouth),('eyes',eyes)]:
                cfg.update(scene=str(scene),bare=str(bare_path),output=str(out/kind))
                cfg_path=out/(kind+'-registration.json')
                write(cfg_path,cfg)
                script='proof_registered_mouth.py' if kind=='mouth' else 'proof_registered_eye_pair.py'
                subprocess.run([sys.executable,str(Path(__file__).parent/script),str(cfg_path)],check=True)
            cases=[('REST','OPEN'),('AH','OPEN'),('O','OPEN'),('U','OPEN'),('REST','HALF'),('REST','CLOSED')]
            crop=item['faceCrop']
            w,h=crop[2]-crop[0],crop[3]-crop[1]
            contact=Image.new('RGB',(w*3,(h+20)*2),'#eee3d3')
            draw=ImageDraw.Draw(contact)
            for i,(lip,eye) in enumerate(cases):
                frame=bare.copy()
                frame.alpha_composite(Image.open(out/'eyes'/(eye+'-layer.png')).convert('RGBA'))
                frame.alpha_composite(Image.open(out/'mouth'/(lip+'-layer.png')).convert('RGBA'))
                x,y=(i%3)*w,(i//3)*(h+20)
                contact.paste(frame.crop(crop).convert('RGB'),(x,y))
                draw.text((x+3,y+h+3),lip+'/'+eye,fill='#222')
                if i==0:
                    frame.convert('RGB').save(out/'composited-rest-open.png')
            contact.save(out/'combined-contact.png')
            if sha(scene)!=source_hash:
                raise ValueError('Complete scene changed')
            record={**item,'status':'candidate-generated-static-review-required',
                    'sourceSceneSha256':source_hash,'bareSourceSha256':sha(old_plate),
                    'bareOutputSha256':sha(bare_path),'unmaskedPixelsExact':True,
                    'mouthRegistration':str(out/'mouth-registration.json'),
                    'eyesRegistration':str(out/'eyes-registration.json'),
                    'mouthLayerRoot':str(out/'mouth'),'eyeLayerRoot':str(out/'eyes'),
                    'staticProof':str(out/'combined-contact.png')}
            write(out/'provenance.json',record)
            results.append(record)
        except Exception as error:
            errors.append({'id':item['id'],'error':str(error)})
    report={'status':'candidate-only; not C1 or final-film approval','views':results,'errors':errors}
    write(root/('preparation-'+('-'.join(sorted(selected)) if selected else 'all')+'.json'),report)
    print(json.dumps({'prepared':len(results),'errors':errors},ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    main()
