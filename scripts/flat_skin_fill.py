#!/usr/bin/env python3
# coding: utf-8
"""Native freehand selections + one sampled flat skin RGB, never inpainting.
Requires existing Pillow/numpy. Does not synthesize or alter facial libraries.
CLI: python flat_skin_fill.py --config job.json --output bare.png --report audit.json
job: image, sourceSha256, skinSample:{point:[x,y],rgb:[r,g,b]},
     regions:[{name,polygon:[[nativeX,nativeY],...]}], anchorRecord:{file,sha256}, optional protectionMask:{file,sha256}.
"""
from pathlib import Path
import argparse,hashlib,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
POLICY='flat-lasso-v1'
def sha(file):return hashlib.sha256(Path(file).read_bytes()).hexdigest()
def polygon_mask(size,points):
 if not isinstance(points,list) or len(points)<3:raise ValueError('Explicit native freehand polygon required')
 w,h=size
 if any(not isinstance(p,list) or len(p)!=2 or any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in p) or not (0<=p[0]<w and 0<=p[1]<h) for p in points):raise ValueError('Freehand points outside unchanged native canvas')
 if len(points)==4 and len({p[0] for p in points})==2 and len({p[1] for p in points})==2:raise ValueError('An axis-aligned bounding rectangle is not the observed feature selection')
 mask=Image.new('L',size);ImageDraw.Draw(mask).polygon([tuple(p) for p in points],fill=255)
 if mask.getbbox() is None:raise ValueError('Empty freehand selection')
 return np.asarray(mask)>0

def _disk(mask,pixels,grow):
 """Grow or shrink by a disk. Walks only the selected pixels, not the whole canvas."""
 if pixels<=0:return mask
 h,w=mask.shape;r2=pixels*pixels
 ys,xs=np.where(mask)
 if grow:
  out=mask.copy()
  for y,x in zip(ys.tolist(),xs.tolist()):
   y0,y1=max(0,y-pixels),min(h,y+pixels+1);x0,x1=max(0,x-pixels),min(w,x+pixels+1)
   yy,xx=np.ogrid[y0:y1,x0:x1]
   out[y0:y1,x0:x1]|=(yy-y)**2+(xx-x)**2<=r2
  return out
 out=mask.copy()
 for y,x in zip(ys.tolist(),xs.tolist()):
  y0,y1=max(0,y-pixels),min(h,y+pixels+1);x0,x1=max(0,x-pixels),min(w,x+pixels+1)
  yy,xx=np.ogrid[y0:y1,x0:x1]
  if not mask[y0:y1,x0:x1][(yy-y)**2+(xx-x)**2<=r2].all():out[y,x]=False
 return out

def fill(image,regions,skin_sample,protection=None,edge_feather=0):
 original=image.convert('RGBA');src=np.array(original);w,h=original.size
 point=skin_sample.get('point');rgb=skin_sample.get('rgb')
 if not isinstance(point,list) or len(point)!=2 or any(not isinstance(v,int) for v in point) or not 0<=point[0]<w or not 0<=point[1]<h:raise ValueError('Native healthy-skin sample point required')
 if not isinstance(rgb,list) or len(rgb)!=3 or any(not isinstance(v,int) or not 0<=v<=255 for v in rgb):raise ValueError('Exact integer RGB sample required')
 if src[point[1],point[0],:3].tolist()!=rgb or src[point[1],point[0],3]!=255:raise ValueError('Skin RGB differs from the actual unchanged source pixel')
 protected=np.zeros((h,w),dtype=bool)
 if protection is not None:
  a=np.array(protection)
  if protection.mode!='L' or protection.size!=original.size or not np.isin(a,[0,255]).all():raise ValueError('Original protection must be a native binary mask')
  protected=a>0
 if not regions:raise ValueError('Observed mouth/eye freehand selections required')
 if not isinstance(edge_feather,int) or not 0<=edge_feather<=8:raise ValueError('Edge feather is a few pixels on the selection rim')
 result=src.copy();union=np.zeros((h,w),bool);cores=np.zeros((h,w),bool);rows=[];names=set();pieces=[]
 for r in regions:
  if not r.get('name') or r['name'] in names:raise ValueError('Unique named freehand selection required')
  names.add(r['name']);selection=polygon_mask(original.size,r['polygon'])&~protected
  if not selection.any():raise ValueError('Selection fully protected: '+r['name'])
  if np.any(src[selection,3]!=255):raise ValueError('A scene skin selection must already be opaque')
  core=_disk(selection,edge_feather,False) if edge_feather else selection
  if not core.any():core=selection
  pieces.append((r,selection,core));cores|=core;union|=selection
 result[cores,:3]=rgb;result[cores,3]=255
 ring=union&~cores
 if edge_feather and ring.any():
  alpha=np.array(Image.fromarray(np.where(cores,255,0).astype(np.uint8)).filter(ImageFilter.GaussianBlur(edge_feather)))
  alpha[~union]=0;alpha[cores]=255;wgt=alpha.astype(np.float32)/255.0
  for c in range(3):
   mixed=np.rint(wgt*rgb[c]+(1.0-wgt)*src[:,:,c]).astype(np.uint8)
   result[:,:,c]=np.where(ring,mixed,result[:,:,c])
  result[ring,3]=255
 for r,selection,core in pieces:
  rows.append({'name':r['name'],'polygon':r['polygon'],'selectedPixels':int(selection.sum()),'distinctFillRGBCount':int(len(np.unique(result[core,:3],axis=0))),'rimPixels':int((selection&~cores).sum()),'fillRGB':rgb,'samplePoint':point})
 assert np.array_equal(src[~union],result[~union]),'Outside-selection pixels changed'
 assert np.array_equal(src[protected],result[protected]),'Protected original changed'
 assert np.all(result[cores,:3]==np.array(rgb)) and np.all(result[cores,3]==255)
 if edge_feather:
  rim=union&~cores
  if rim.any():
   for c in range(3):
    src_c=src[rim,c].astype(np.int16);sample=np.int16(rgb[c])
    lo=np.minimum(src_c,sample)-1;hi=np.maximum(src_c,sample)+1
    assert np.all((result[rim,c].astype(np.int16)>=lo)&(result[rim,c].astype(np.int16)<=hi)),'Rim left the one skin color'
   assert np.all(result[rim,3]==255)
 else:
  assert np.all(result[union,:3]==np.array(rgb)) and np.all(result[union,3]==255)
 audit={'passed':True,'policy':POLICY,'nativeCanvas':[w,h],'skinSample':skin_sample,'regions':rows,'outsideSelectionPixelsUnchanged':True,'protectedOriginalPixelsUnchanged':True,'feather':False,'blur':False,'diffusion':False,'gradient':False,'colorAveraging':False,'dilation':False,'edgeFeatherPixels':edge_feather,'scope':'Opaque flat fill in the selection interior; only the rim blends that one skin color into the original pixel.'}
 return Image.fromarray(result,'RGBA'),audit

def require_registration_policy(config):
 root=config.get('sceneLayoutRoot');comic=False
 if root:
  state=Path(root)/'notes/execution-state.json'
  if state.is_file():comic=json.loads(state.read_text()).get('skill')=='vibe-marketing-b2b-motion-comic'
 required=comic or config.get('skinFillPolicy')==POLICY
 if required:
  if config.get('skinFillPolicy')!=POLICY:raise ValueError('Motion Comic base plates require flat-lasso-v1; gradient/harmonic legacy input rejected before writing')
  if any(config.get(k)!=POLICY for k in ['mouthBareMethod','eyeBareMethod']) or any(config.get(k)!='none' for k in ['mouthFeatherMode','eyeFeatherMode']):raise ValueError('Flat lasso base plates forbid harmonic, skin planes and full-region blur')
  edge=config.get('edgeFeatherPixels',0)
  if not isinstance(edge,int) or not 0<=edge<=8:raise ValueError('Edge feather is only a few pixels on the selection rim')
  if not config.get('skinSample'):raise ValueError('Explicit unchanged-source healthy-skin sample missing')
 return required

def require_anchor_record(binding,source_file):
 if not isinstance(binding,dict) or not binding.get('file') or not binding.get('sha256'):raise ValueError('Save the original mouth/eye anchors before flat filling')
 f=Path(binding['file']).resolve()
 if sha(f)!=binding['sha256']:raise ValueError('Original anchor record changed')
 d=json.loads(f.read_text());original=d.get('originalImage',{})
 if Path(original.get('file','')).resolve()!=Path(source_file).resolve() or original.get('sha256')!=sha(source_file) or original.get('size')!=list(Image.open(source_file).size):raise ValueError('Original anchors belong to another source/canvas')
 if d.get('derivedFromRegistration') is not False or len(d.get('mouthCorners',[]))!=2 or not all(k in d.get('eyes',{}) for k in ['leftOuter','leftInner','rightInner','rightOuter']):raise ValueError('Independent original mouth/eye anchors required before erasure')
 return {'file':str(f),'sha256':sha(f),'scope':'Native anchor preservation only; actual anatomical-point semantics require original-image inspection'}

def from_registration(image,config,protection):
 gb=config['originalReferenceGuide'];gf=Path(gb['file']);
 if sha(gf)!=gb['sha256']:raise ValueError('Original anchor guide changed before skin fill')
 anchor=require_anchor_record(json.loads(gf.read_text())['targetObservation'],config['scene'])
 regions=[{'name':'mouth-'+str(i+1),'polygon':p} for i,p in enumerate(config['mouthClearPolygons'])]+[{'name':'eye-'+str(i+1),'polygon':p} for i,p in enumerate(config.get('eyeClearPolygons',[]))]
 plate,audit=fill(image,regions,config['skinSample'],protection,int(config.get('edgeFeatherPixels') or 0));audit['preservedOriginalAnchors']=anchor
 return plate,audit

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--config',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();c=json.loads(a.config.read_text());base=a.config.resolve().parent
 def path(s):return (base/s).resolve()
 src=path(c['image'])
 if sha(src)!=c.get('sourceSha256'):raise ValueError('Unchanged source hash mismatch')
 if a.output.resolve()==src:raise ValueError('Do not overwrite the original scene')
 protection=None
 if c.get('protectionMask'):
  b=c['protectionMask'];f=path(b['file'])
  if sha(f)!=b['sha256']:raise ValueError('Protection changed')
  protection=Image.open(f)
 anchor=c.get('anchorRecord')
 if anchor:anchor={**anchor,'file':str(path(anchor['file']))}
 anchor=require_anchor_record(anchor,src)
 out,report=fill(Image.open(src),c['regions'],c['skinSample'],protection,int(c.get('edgeFeatherPixels') or 0));a.output.parent.mkdir(parents=True,exist_ok=True);out.save(a.output);report.update(preservedOriginalAnchors=anchor,source={'file':str(src),'sha256':sha(src)},output={'file':str(a.output.resolve()),'sha256':sha(a.output)});a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':True,'regions':len(report['regions']),'output':str(a.output)}))
if __name__=='__main__':main()

def verify_registration(file,force=False):
 """Check the ACTUAL bare PNG; no new face, state collage or image upload."""
 f=Path(file).resolve();c=json.loads(f.read_text())
 if force and c.get('skinFillPolicy')!=POLICY:raise ValueError('Motion Comic render cannot consume a legacy gradient base plate')
 if not require_registration_policy(c) and not force:return {'required':False,'registration':str(f)}
 source=Path(c['scene']);bare=f.parent/'bare-face.png';src=np.array(Image.open(source).convert('RGBA'));actual=np.array(Image.open(bare).convert('RGBA'))
 if sha(source)!=c['sourceSceneSha256'] or sha(bare)!=c['bareSha256'] or src.shape!=actual.shape:raise ValueError('Flat skin source/bare changed')
 protected=np.zeros(src.shape[:2],bool)
 if c.get('fixedOriginalMask'):
  b=c['fixedOriginalMask'];m=Path(b['file'])
  if sha(m)!=b['sha256']:raise ValueError('Flat skin protection changed')
  protected=np.array(Image.open(m).convert('L'))>0
 union=np.zeros(src.shape[:2],bool);rows=[];rgb=c['skinSample']['rgb'];point=c['skinSample']['point']
 feather=int(c.get('edgeFeatherPixels') or 0)
 if feather<0 or feather>8:raise ValueError('Edge feather is a few pixels on the selection rim')
 if src[point[1],point[0],:3].tolist()!=rgb:raise ValueError('Flat skin source swatch changed')
 for kind,polys in [('mouth',c['mouthClearPolygons']),('eye',c.get('eyeClearPolygons',[]))]:
  for i,poly in enumerate(polys):
   sel=polygon_mask((src.shape[1],src.shape[0]),poly)&~protected
   core=_disk(sel,feather,False) if feather else sel
   if not core.any():core=sel
   count=int(core.sum());colours=np.unique(actual[core,:3],axis=0)
   if not count or len(colours)!=1 or colours[0].tolist()!=rgb or not np.all(actual[core,3]==255):raise ValueError('Actual base PNG has gradient/dirty or transparent fill: '+kind+str(i))
   ring=sel&~core
   if ring.any():
    if not np.all(actual[ring,3]==255):raise ValueError('Feather rim is transparent: '+kind+str(i))
    for ch in range(3):
     src_c=src[ring,ch].astype(np.int16);sample=np.int16(rgb[ch])
     lo=np.minimum(src_c,sample)-1;hi=np.maximum(src_c,sample)+1
     got=actual[ring,ch].astype(np.int16)
     if not np.all((got>=lo)&(got<=hi)):raise ValueError('Rim is not a short blend of the one skin color: '+kind+str(i))
   union|=sel;rows.append({'kind':kind,'selection':i,'selectedPixels':int(sel.sum()),'distinctRGBCount':len(colours),'rimPixels':int(ring.sum()),'fillRGB':rgb})
 if not np.array_equal(src[~union],actual[~union]):raise ValueError('Flat fill changed outside/protected original pixels')
 binding=c.get('consumerContract',{}).get('flatSkinFillAudit',{})
 if not binding or sha(binding['file'])!=binding.get('sha256'):raise ValueError('Actual flat-fill production receipt missing/changed')
 return {'required':True,'passed':True,'registration':str(f),'bareSha256':sha(bare),'sourceSha256':sha(source),'rows':rows,'outsideAndProtectedOriginalUnchanged':True,'scope':'Actual one-colour fill and original-pixel protection; not polygon/swatch correctness or facial performance.'}

def require_contract(file,project_root=None):
 file=Path(file).resolve();d=json.loads(file.read_text());force=False
 if project_root:
  sf=Path(project_root)/'notes/execution-state.json'
  if sf.is_file():force=json.loads(sf.read_text()).get('skill')=='vibe-marketing-b2b-motion-comic'
 rows=[]
 for shot in d['shots']:
  b=shot.get('registration')
  if not b:
   if force:raise ValueError('Motion Comic flat skin needs actual registered source')
   continue
  f=(file.parent/b['file']).resolve()
  if sha(f)!=b['sha256']:raise ValueError('Registered flat-skin source changed')
  if project_root:
   from rejected_artifacts import require_allowed
   registered=json.loads(f.read_text());inputs=[f,registered['scene']]
   if registered.get('originalReferenceGuide'):inputs.append(registered['originalReferenceGuide']['file'])
   require_allowed(inputs,project_root)
  rows.append({'shotId':shot['id'],**verify_registration(f,force)})
 return {'passed':True,'rows':rows,'scope':'Flat-lasso input and actual bare PNG consumption before rendering.'}
