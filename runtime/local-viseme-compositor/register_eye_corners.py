"""Register ImageGen eye ink by inspected corners, not alpha-bbox centers.

Creates separate scene production plates and transparent eye layers. It never
draws eye geometry, mirrors a source, modifies a master or invents approval.
"""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from skin_surface_inpaint import erase_feature

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def eye_layer(source, box, corners, destination, size):
    art=Image.open(source).convert('RGBA').crop(tuple(box))
    pixels=np.asarray(art).copy()
    pixels[pixels[...,3]<24]=0
    art=Image.fromarray(pixels)
    s0,s1=np.asarray(corners,float)-np.asarray(box[:2],float)
    d0,d1=np.asarray(destination,float)
    sv,dv=s1-s0,d1-d0
    scale=np.linalg.norm(dv)/np.linalg.norm(sv)
    if not 0<scale<=1:raise ValueError('Invalid/upscaled source eye')
    angle=np.arctan2(dv[1],dv[0])-np.arctan2(sv[1],sv[0])
    co,si=np.cos(angle),np.sin(angle)
    inv=np.array([[co,si],[-si,co]])/scale
    offset=s0-inv@d0
    # Large downscales through AFFINE alone point-sample thin ink and can
    # produce dotted lashes. Render only this small eye's local ROI at 8x,
    # then integrate coverage with Lanczos in premultiplied alpha. This adds
    # no artwork/detail and does not redraw, squeeze or mirror the eye.
    forward=np.linalg.inv(inv)
    bounds=np.asarray([[0,0],[art.width,0],[art.width,art.height],[0,art.height]])
    mapped=(bounds-s0)@forward.T+d0
    left,top=np.floor(mapped.min(axis=0)-4).astype(int)
    right,bottom=np.ceil(mapped.max(axis=0)+4).astype(int)
    w,h=int(right-left),int(bottom-top)
    ss=8
    origin=inv@np.asarray([left,top])+offset
    coefficients=(inv[0,0]/ss,inv[0,1]/ss,origin[0],inv[1,0]/ss,inv[1,1]/ss,origin[1])
    tile=art.convert('RGBa').transform((w*ss,h*ss),Image.Transform.AFFINE,coefficients,Image.Resampling.BICUBIC)
    tile=tile.resize((w,h),Image.Resampling.LANCZOS).convert('RGBA')
    layer=Image.new('RGBA',size);layer.alpha_composite(tile,(int(left),int(top)))
    return layer,{'source':source,'sourceSha256':sha(source),'sourceBox':box,
                  'sourceCorners':corners,'sceneCorners':destination,'scale':float(scale),
                  'rotationDegrees':float(angle*180/np.pi),'mirrored':False,
                  'sampling':'8x local-ROI coverage integration; premultiplied alpha/Lanczos; not added source resolution'}

cfg=json.loads(Path(sys.argv[1]).read_text())
root=Path(cfg['output']);root.mkdir(parents=True,exist_ok=True)
report=[]
for case in cfg['cases']:
    original=Image.open(case['scene']).convert('RGBA')
    base=original.copy()
    if case.get('background'):
        mask=Image.new('L',base.size)
        ImageDraw.Draw(mask).polygon([tuple(p) for p in cfg['backgroundPolygon']],fill=255)
        replacement=Image.open(case['background']).convert('RGBA')
        assert replacement.size==base.size
        base=Image.composite(replacement,base,mask)
    for role in cfg['roles']:
        folder=root/case['id']/role['id'];folder.mkdir(parents=True,exist_ok=True)
        if case.get('bareInput'):
            clean=Image.open(case['bareInput']).convert('RGBA')
            assert clean.size==base.size,'Clean plate coordinate system changed'
        else:
            rgb=np.asarray(base.convert('RGB')).copy()
            for polygon in role['clearPolygons']:
                erase_feature(rgb,polygon,sample_pad=10,method=cfg.get('bareMethod','harmonic'))
            clean=Image.fromarray(rgb).convert('RGBA')
        # The production plate changes only explicit eye polygons, not brows,
        # crow's feet or skin beyond the registered clear region.
        eye_mask=Image.new('L',base.size)
        d=ImageDraw.Draw(eye_mask)
        for polygon in role['clearPolygons']:d.polygon([tuple(p) for p in polygon],fill=255)
        bare=Image.composite(clean,base,eye_mask)
        bare.save(folder/'bare-face.png')
        base.convert('RGB').save(folder/'OPEN-scene.png')
        frames=[base.crop(role['faceCrop']).convert('RGB')]
        states=[]
        for state in ['HALF','CLOSED']:
            layer=Image.new('RGBA',base.size)
            eyes=[]
            for eye in role['eyes']:
                src=eye['states'][state]
                artwork,record=eye_layer(cfg['atlases'][state],src['box'],src['corners'],eye['sceneCorners'],base.size)
                layer.alpha_composite(artwork);eyes.append(record)
            layer.save(folder/(state+'-layer.png'))
            frame=bare.copy();frame.alpha_composite(layer)
            frame.convert('RGB').save(folder/(state+'-scene.png'))
            frames.append(frame.crop(role['faceCrop']).convert('RGB'))
            states.append({'state':state,'eyes':eyes,'layerSha256':sha(folder/(state+'-layer.png'))})
        w,h=frames[0].size
        sheet=Image.new('RGB',(w*3,h+24),'#eee3d3');d=ImageDraw.Draw(sheet)
        for i,(label,frame) in enumerate(zip(['ORIGINAL','HALF','CLOSED'],frames)):
            sheet.paste(frame,(i*w,0));d.text((i*w+4,h+4),label,fill='#222222')
        sheet.save(folder/'comparison.png')
        data={'case':case['id'],'role':role['id'],'status':'candidate-static-and-dynamic-review-required',
              'scene':case['scene'],'sceneSha256':sha(case['scene']),
              'background':case.get('background'),'backgroundSha256':sha(case['background']) if case.get('background') else None,
              'cleanPlateSource':case.get('bareInput'),'cleanPlateSha256':sha(case['bareInput']) if case.get('bareInput') else None,
              'master':role['master'],'masterSha256':sha(role['master']),
              'bare':str(folder/'bare-face.png'),'bareSha256':sha(folder/'bare-face.png'),
              'clearPolygons':role['clearPolygons'],'faceCrop':role['faceCrop'],'states':states,
              'method':'ImageGen eye ink, manual anatomical corners, rigid similarity only; OPEN keeps original complete scene pixels'}
        (folder/'registration.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        report.append(data)
(root/'manifest.json').write_text(json.dumps({'status':'candidate-only','cases':report},ensure_ascii=False,indent=2)+'\n')
print(json.dumps([{'case':r['case'],'role':r['role'],'status':r['status']} for r in report]))
