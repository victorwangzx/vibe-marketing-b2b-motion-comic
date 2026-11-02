"""Extract registered eye ink from approved same-view substitution sources.
Explicit per-eye polygons exclude fixed glasses/brows; no new anatomy or RGB.
Output is candidate until visual and scene QA; does not recenter any state.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
p=argparse.ArgumentParser();p.add_argument('config',type=Path);a=p.parse_args();c=json.loads(a.config.read_text());out=Path(c['output']);out.mkdir(parents=True,exist_ok=True);records=[]
for state in ['OPEN','HALF','CLOSED']:
 src=Path(c['sources'][state]);im=Image.open(src).convert('RGBA');arr=np.array(im);rgb=arr[:,:,:3].astype(int);r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
 region=Image.new('L',im.size);d=ImageDraw.Draw(region)
 for poly in c['polygons']:d.polygon([tuple(x) for x in poly],fill=255)
 # Retain original iris/line pixels and neutral sclera, reject warm skin.
 keep=((rgb.max(2)<170)|((r>185)&(g>180)&(b>170)&(r-g<40)&(g-b<40)))&(np.array(region)>0)
 
 if state in c.get('interiorPolygons',{}):
  interior=Image.new('L',im.size);di=ImageDraw.Draw(interior)
  for poly in c['interiorPolygons'][state]:di.polygon([tuple(x) for x in poly],fill=255)
  keep |= np.array(interior)>0
 # Discard detached skin texture and eyelid crease fragments.
 from collections import deque
 labels=np.zeros(keep.shape,dtype=np.int32);sizes=[0];count=0
 for yy,xx in zip(*np.where(keep)):
  if labels[yy,xx]:continue
  count+=1;queue=deque([(yy,xx)]);labels[yy,xx]=count;n=0
  while queue:
   y,x=queue.popleft();n+=1
   for ny,nx in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
    if 0<=ny<keep.shape[0] and 0<=nx<keep.shape[1] and keep[ny,nx] and not labels[ny,nx]:labels[ny,nx]=count;queue.append((ny,nx))
  sizes.append(n)
 valid=np.argsort(sizes)[-2:];keep=np.isin(labels,valid)&keep
 arr[:,:,3]=np.where(keep,255,0);arr[~keep]=0;target=out/(state+'.png');Image.fromarray(arr).save(target)
 records.append({'state':state,'source':str(src),'sourceSha256':hashlib.sha256(src.read_bytes()).hexdigest(),'path':target.name,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'alphaBounds':Image.fromarray(arr[:,:,3]).getbbox(),'RGBUnchanged':True})
(out/'manifest.json').write_text(json.dumps({'role':c['role'],'view':c['view'],'status':'candidate-native-eye-extraction-visual-and-scene-QA-pending','canvas':im.size,'anchor':c['anchor'],'registration':'Original source coordinates; no per-state recentering or resizing','polygons':c['polygons'],'fixedLayersExcluded':['glasses','brows'],'states':records},ensure_ascii=False,indent=2))
print(out)
