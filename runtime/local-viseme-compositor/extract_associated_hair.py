"""Alpha-separate per-state moustache/sublabial hair without repainting anatomy.
Regions are traced on the preserved approved state source. Lips are immutable.
No hard-coded source-coordinate cutoffs. Actual source-background reconstruction
and coverage bounds are recorded, not a claim of identity/scene approval.
"""
from pathlib import Path
import json,hashlib,argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
p=argparse.ArgumentParser();p.add_argument('config',type=Path);a=p.parse_args();c=json.loads(a.config.read_text());out=Path(c['output']);out.mkdir(parents=True,exist_ok=True);records=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for item in c['states']:
 src=Path(item['source']);assert sha(src)==item['sourceSha256'];source=Image.open(src).convert('RGBA');rgb=np.array(source)[:,:,:3].astype(float);points=[p for r in item['regions'] for p in r['polygon']];x0=max(0,min(p[0] for p in points)-24);y0=max(0,min(p[1] for p in points)-24);x1=min(source.width,max(p[0] for p in points)+25);y1=min(source.height,max(p[1] for p in points)+25);bg=rgb.copy();bg[y0:y1,x0:x1]=np.array(source.convert('RGB').crop((x0,y0,x1,y1)).filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(2)))
 masks={};alpha=np.zeros(rgb.shape[:2],float)
 for region in item['regions']:
  mask=Image.new('L',source.size);ImageDraw.Draw(mask).polygon([tuple(x) for x in region['polygon']],fill=255);masks[region['name']]=np.array(mask)>0
  alpha=np.maximum(alpha,np.array(mask)/255)
 fg=np.array([35,29,23]);contrast=np.max((bg-rgb)/np.maximum(bg-fg,1),axis=2);selected=(rgb.max(axis=2)<210)&(contrast>.10)
 alpha *= np.clip(contrast,0,1)*selected
 # Mouth source and anchor are held immutable, prevent duplicate mouth ink.
 mouthfile=Path(item['mouth']);mouthhash=sha(mouthfile);mouth=Image.open(mouthfile).convert('RGBA');ma=np.array(mouth)[:,:,3]/255;alpha[ma>.03]=0
 foreground=(rgb-(1-alpha[:,:,None])*bg)/np.maximum(alpha[:,:,None],1e-6);arr=np.zeros((*alpha.shape,4),dtype='uint8');arr[:,:,:3]=np.uint8(np.clip(np.rint(foreground),0,255));arr[:,:,3]=np.uint8(np.rint(alpha*255));arr[arr[:,:,3]==0,:3]=0;hair=Image.fromarray(arr);internal=Path(c.get('intermediateDirectory',str(out/'source-controls')));internal.mkdir(parents=True,exist_ok=True);hairfile=internal/(item['state']+'-hair.png');hair.save(hairfile)
 combined=Image.alpha_composite(hair,mouth);combined.save(out/(item['state']+'.png'));mouth.save(internal/(item['state']+'-mouth.png'));assert sha(mouthfile)==mouthhash
 recon=np.array(hair)[:,:,:3]*alpha[:,:,None]+bg*(1-alpha[:,:,None]);regionrecords={}
 for name,mask in masks.items():
  selectedmask=mask&(arr[:,:,3]>0);assert selectedmask.any(),name;ys,xs=np.where(selectedmask);regionrecords[name]={'bounds':[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)],'visiblePixels':int(selectedmask.sum()),'reconstructionMeanAbsRGBError':float(np.abs(recon-rgb)[selectedmask].mean())}
 records.append({'state':item['state'],'source':str(src),'sourceSha256':sha(src),'mouthSource':str(mouthfile),'mouthSha256':mouthhash,'hairPath':hairfile.name,'hairSha256':sha(hairfile),'combinedPath':item['state']+'.png','combinedSha256':sha(out/(item['state']+'.png')),'regions':regionrecords,'nativeCanvas':source.size})
(out/'extraction.json').write_text(json.dumps({'status':'candidate-hair-correction-not-scene-approved','method':'Per-state source skin matte estimation and alpha extraction; explicit complete moustache and sublabial-tuft regions; lips unchanged','config':c,'states':records},ensure_ascii=False,indent=2))
print(json.dumps({'output':str(out),'states':len(records)}))
