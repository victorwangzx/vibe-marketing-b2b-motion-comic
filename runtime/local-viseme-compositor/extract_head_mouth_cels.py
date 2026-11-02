"""Extract native mouth/lip/hair drawings from approved head substitution art.

No drawing, RGB recoloring or head generation. Explicit anatomical regions are
required and the result remains candidate until scene/edge QA. Scene-specific
registration is deliberately separate from this reusable extraction.
"""
import argparse
import hashlib
import json
from pathlib import Path
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('config',type=Path)
    args=parser.parse_args()
    config=json.loads(args.config.read_text())
    output=Path(config['output']);output.mkdir(parents=True,exist_ok=True)
    records=[]
    contact=Image.new('RGB',(3*420,2*260),'#d7e2e5')
    for index,item in enumerate(config['states']):
        source=Path(item['source'])
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        assert digest==item['sha256'],'Source head changed'
        image=Image.open(source).convert('RGBA');pixels=np.asarray(image).copy()
        rgb=pixels[...,:3].astype(float);r,g,b=rgb[...,0],rgb[...,1],rgb[...,2]
        # Draw alpha selection boundaries only, never anatomical RGB strokes.
        hair_region=Image.new('L',image.size)
        ImageDraw.Draw(hair_region).polygon([tuple(p) for p in config['hairPolygon']],fill=255)
        skin=np.asarray(config.get('sourceSkinRGB',[255,199,144]),float)
        hair=np.clip(np.max((skin-rgb)/skin,axis=2),0,1)*(np.asarray(hair_region)/255)
        hair[hair<.08]=0
        hair[:config.get('hairMinY',828)]=0
        if config.get('hairRejectLightSkin',False):hair[rgb.max(axis=2)>190]=0
        lip_region=Image.new('L',image.size)
        ImageDraw.Draw(lip_region).polygon([tuple(p) for p in item['lipPolygon']],fill=255)
        lip_polygon=np.asarray(lip_region.filter(ImageFilter.GaussianBlur(.65)))/255
        lip=((r-g)>62)&((g-b)<66)&(r>140)&(b>55)
        # Keep genuine white teeth and dark oral cavity inside the traced lip
        # perimeter. Skin pixels outside the lips are never a rectangular patch.
        oral=((rgb.max(axis=2)<180)|((r>180)&(g>172)&(b>160)&(r-g<28)))
        keep=(lip_polygon>.03)&(lip|oral)
        # Exclude disconnected chin patch / shadow fragments. They are fixed
        # in the scene, not lip art; never truncate a lower lip to remove them.
        visited=np.zeros(keep.shape,bool);components=[]
        for y,x in zip(*np.where(keep)):
            if visited[y,x]:continue
            queue=deque([(y,x)]);visited[y,x]=True;component=[]
            while queue:
                cy,cx=queue.popleft();component.append((cy,cx))
                for ny,nx in [(cy-1,cx),(cy+1,cx),(cy,cx-1),(cy,cx+1)]:
                    if 0<=ny<keep.shape[0] and 0<=nx<keep.shape[1] and keep[ny,nx] and not visited[ny,nx]:
                        visited[ny,nx]=True;queue.append((ny,nx))
            components.append(component)
        largest=max(components,key=len);connected=np.zeros(keep.shape,bool)
        yy,xx=zip(*largest);connected[yy,xx]=True
        # Fill only enclosed alpha holes (highlights inside the retained lip).
        if config.get('fillEnclosedMouthHoles',False):
            exterior=np.zeros(connected.shape,bool);q=deque([(0,0)]);exterior[0,0]=True
            while q:
                cy,cx=q.popleft()
                for ny,nx in [(cy-1,cx),(cy+1,cx),(cy,cx-1),(cy,cx+1)]:
                    if 0<=ny<connected.shape[0] and 0<=nx<connected.shape[1] and not connected[ny,nx] and not exterior[ny,nx]:exterior[ny,nx]=True;q.append((ny,nx))
            connected |= ~exterior
        mouth_alpha=lip_polygon*connected
        parts={}
        for suffix,part_alpha in [('mouth',mouth_alpha),('hair',hair)]:
            part=np.asarray(image).copy()
            if suffix=='hair':
                # Standard matte decontamination: unmix only the estimated
                # skin background already baked into antialiased hair pixels.
                foreground=(rgb-(1-part_alpha[...,None])*skin)/np.maximum(part_alpha[...,None],1e-6)
                part[...,:3]=np.uint8(np.clip(np.rint(foreground),0,255))
            part[...,3]=np.uint8(np.rint(part_alpha*255));part[part_alpha==0,:3]=0
            parts[suffix]=Image.fromarray(part);parts[suffix].save(output/(item['state']+'-'+suffix+'.png'))
        result=Image.alpha_composite(parts['hair'],parts['mouth'])
        file=output/(item['state']+'.png');result.save(file)
        alpha=np.asarray(result.getchannel('A'))/255
        retained=mouth_alpha>0
        assert np.array_equal(np.asarray(parts['mouth'])[...,:3][retained],rgb.astype('uint8')[retained])
        hair_pixels=np.asarray(parts['hair']).astype(float);ha=hair_pixels[...,3:4]/255
        reconstructed=hair_pixels[...,:3]*ha+skin*(1-ha)
        error=float(np.abs(reconstructed-rgb)[hair>.08].max())
        box=result.getchannel('A').getbbox();assert box
        patch=result.crop((590,800,950,1010));cell=Image.new('RGBA',(420,260),'#d7e2e5');cell.alpha_composite(patch,(20,25))
        ImageDraw.Draw(cell).text((5,5),item['state'],fill='black')
        contact.paste(cell.convert('RGB'),(index%3*420,index//3*260))
        records.append({'state':item['state'],'source':str(source),'sourceSha256':digest,
            'path':str(file),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
            'nativeCanvas':list(image.size),'alphaBounds':box,'mouthRGBExactSource':True,
            'hairRGBUnmixedOnly':True,'maximumHairReconstructionRGBError':error,
            'mouthPath':str(output/(item['state']+'-mouth.png')),'hairPath':str(output/(item['state']+'-hair.png'))})
    contact.save(output/'contact.png')
    manifest={'status':'candidate-native-extraction-not-scene-approved',
        'role':config['role'],'view':config['view'],'sharedSourcePreserved':True,
        'method':'Native mouth RGB alpha separation; hair matte skin decontamination with reconstruction error recorded. No face/head/neck/clothes and no drawn anatomy.',
        'states':records,'registration':'Project scene must provide its own fixed anatomical transform.'}
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'states':len(records),'output':str(output)},ensure_ascii=False))


if __name__=='__main__':main()
