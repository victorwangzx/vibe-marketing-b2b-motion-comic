"""Register whole eye pairs for background reactions on a scene production copy."""
import argparse, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from register_scene_features import similarity, layer
from skin_surface_inpaint import erase_feature

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main(path):
    cfg=json.loads(Path(path).read_text())
    original=Image.open(cfg['originalScene']).convert('RGBA')
    pixels=np.array(Image.open(cfg.get('baseScene',cfg['originalScene'])).convert('RGB'))
    out=Path(cfg['output']); out.mkdir(parents=True,exist_ok=True)
    contracts=[]; layers={}
    for rig in cfg['rigs']:
        for polygon in rig['clearPolygons']:
            erase_feature(pixels,polygon,sample_pad=8,method='surface')
        matrix=similarity(rig['sourceReferences'],rig['targetReferences'])
        library=Path(rig['library'])
        eye={'sourceReferences':dict(zip(['left','right'],rig['sourceReferences'])),
             'targetReferences':dict(zip(['left','right'],rig['targetReferences'])),
             'matrix3x3':matrix.tolist(),'states':{}}
        for state in ['OPEN','HALF','CLOSED']:
            file=library/f'{state}.png'
            rendered=layer(file,matrix,original.size)
            rendered.save(out/f"{rig['role']}-{state}.png")
            layers[(rig['role'],state)]=rendered
            eye['states'][state]={'file':str(file.resolve()),'sha256':sha(file),'transformRef':'eyes.matrix3x3'}
        contracts.append({'id':rig['id'],'role':rig['role'],'view':rig['view'],'scope':['eyes'],'eyes':eye})
    base=Image.fromarray(pixels).convert('RGBA');base.save(out/'bare-face.png')
    sheet=Image.new('RGB',(1000,len(cfg['rigs'])*270),'#eee5d8');draw=ImageDraw.Draw(sheet)
    for row,rig in enumerate(cfg['rigs']):
        for col,state in enumerate(['ORIGINAL','OPEN','HALF','CLOSED']):
            frame=original.copy() if state=='ORIGINAL' else base.copy()
            if state!='ORIGINAL':
                for other in cfg['rigs']:
                    frame.alpha_composite(layers[(other['role'],state if other['role']==rig['role'] else 'OPEN')])
            face=frame.crop(rig['faceCrop']);face.thumbnail((245,240))
            sheet.paste(face.convert('RGB'),(col*250,row*270));draw.text((col*250+2,row*270+244),rig['role']+' '+state,fill='#222')
    sheet.save(out/'eyes-contact.png')
    (out/'registration.json').write_text(json.dumps({'config':cfg,'sourceSha256':sha(cfg['originalScene']),'contracts':contracts,'status':'candidate-static-visual-review-required'},ensure_ascii=False,indent=2))
    print(str(out/'eyes-contact.png'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config');main(p.parse_args().config)
