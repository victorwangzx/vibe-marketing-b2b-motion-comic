"""Register shared transparent mouth/eye cels with one rigid similarity per rig.
Reads explicit source/target anatomical points; leaves original scene immutable.
No generation, per-state recentering, per-eye warping, or approval inference.
"""
from pathlib import Path
import argparse,json,hashlib,sys
import numpy as np
from PIL import Image,ImageDraw
from fit_mouth_from_rest import fit
from skin_surface_inpaint import erase_feature

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def similarity(source,target):
 l,r=np.array(source,float);tl,tr=np.array(target,float);v=r-l;tv=tr-tl;s=np.linalg.norm(tv)/np.linalg.norm(v)
 if s<=0 or s>1:raise ValueError('Invalid source upscale or degeneracy')
 a=np.arctan2(tv[1],tv[0])-np.arctan2(v[1],v[0]);m=s*np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]);result=np.eye(3);result[:2,:2]=m;result[:2,2]=tl-m@l;return result

def layer(file,matrix,size):
 art=Image.open(file).convert('RGBA'); corners=np.array([[0,0,1],[art.width,0,1],[art.width,art.height,1],[0,art.height,1]])@matrix.T
 left,top=np.floor(corners[:,:2].min(axis=0)-3).astype(int);right,bottom=np.ceil(corners[:,:2].max(axis=0)+3).astype(int);w,h=right-left,bottom-top
 inv=np.linalg.inv(matrix);ss=4;origin=inv@np.array([left,top,1]);coeff=(inv[0,0]/ss,inv[0,1]/ss,origin[0],inv[1,0]/ss,inv[1,1]/ss,origin[1])
 tile=art.convert('RGBa').transform((w*ss,h*ss),Image.Transform.AFFINE,coeff,Image.Resampling.BICUBIC).resize((w,h),Image.Resampling.LANCZOS).convert('RGBA');out=Image.new('RGBA',size);out.alpha_composite(tile,(int(left),int(top)));return out

def main(config):
 c=json.loads(Path(config).read_text());scene=Path(c['scene']);source_hash=sha(scene);original=Image.open(scene).convert('RGBA');pixels=np.array(original.convert('RGB')).copy();dest=Path(c['output']);dest.mkdir(parents=True,exist_ok=True);lib=Path(c['library']);scope=['mouth'];matrices={};contract={'id':c['id'],'role':c['role'],'view':c['view'],'scope':scope}
 for poly in c['mouthClearPolygons']:erase_feature(pixels,poly,sample_pad=12,method='harmonic')
 for poly in c.get('eyeClearPolygons',[]):erase_feature(pixels,poly,sample_pad=16,method=c.get('eyeBareMethod','surface'),feather_mode=c.get('eyeFeatherMode','hard-core'))
 bare=Image.fromarray(pixels).convert('RGBA');bare.save(dest/'bare-face.png')
 fitted=fit(lib/'mouth/geometry.json',*c['targetMouthCorners']);matrix=np.array(fitted['matrix3x3']);matrices['mouth']=matrix
 contract['mouth']={'geometry':str((lib/'mouth/geometry.json').resolve()),'geometrySha256':sha(lib/'mouth/geometry.json'),'targetCorners':{'left':c['targetMouthCorners'][0],'right':c['targetMouthCorners'][1]},'matrix3x3':matrix.tolist(),'bakedOffsetsAppliedAgain':False,'states':{}}
 for state in ['REST','MBP','AH','EE','O','U']:
  file=lib/'mouth'/f'{state}.png';layer(file,matrix,original.size).save(dest/f'mouth-{state}.png');contract['mouth']['states'][state]={'file':str(file.resolve()),'sha256':sha(file),'transformRef':'mouth.matrix3x3'}
 if c.get('sourceEyeReferences'):
  scope.append('eyes');em=similarity(c['sourceEyeReferences'],c['targetEyeReferences']);matrices['eyes']=em;contract['eyes']={'sourceReferences':{'left':c['sourceEyeReferences'][0],'right':c['sourceEyeReferences'][1]},'targetReferences':{'left':c['targetEyeReferences'][0],'right':c['targetEyeReferences'][1]},'matrix3x3':em.tolist(),'states':{}}
  for state in ['OPEN','HALF','CLOSED']:
   file=lib/'eyes'/f'{state}.png';layer(file,em,original.size).save(dest/f'eyes-{state}.png');contract['eyes']['states'][state]={'file':str(file.resolve()),'sha256':sha(file),'transformRef':'eyes.matrix3x3'}
 foreground=None
 if c.get('foregroundPolygons'):
  mask=Image.new('L',original.size);fd=ImageDraw.Draw(mask)
  for poly in c['foregroundPolygons']:fd.polygon([tuple(p) for p in poly],fill=255)
  if c.get('foregroundDarkMax') is not None:
   # An explicitly annotated dark fixed object (e.g. eyeglass rims) must
   # not restore surrounding skin over the replacement eye drawing.
   limit=int(c['foregroundDarkMax']);assert 0<=limit<=255
   keep=np.asarray(original.convert('RGB')).max(axis=2)<limit
   mask=Image.fromarray(np.where(keep,np.asarray(mask),0).astype('uint8'))
  foreground=original.copy();foreground.putalpha(mask);foreground.save(dest/'foreground.png')
 crop=c['faceCrop'];w,h=crop[2]-crop[0],crop[3]-crop[1];sheet=Image.new('RGB',(w*4,(h+24)*2),'#eee5d8');draw=ImageDraw.Draw(sheet)
 cases=[('ORIGINAL','OPEN'),('REST','OPEN'),('AH','OPEN'),('EE','OPEN'),('O','OPEN'),('U','OPEN'),('REST','HALF'),('REST','CLOSED')]
 for i,(mouth,eye) in enumerate(cases):
  frame=original.copy() if mouth=='ORIGINAL' else bare.copy()
  if mouth!='ORIGINAL':
   if 'eyes' in scope:frame.alpha_composite(Image.open(dest/f'eyes-{eye}.png').convert('RGBA'))
   frame.alpha_composite(Image.open(dest/f'mouth-{mouth}.png').convert('RGBA'))
   if foreground is not None:frame.alpha_composite(foreground)
  x,y=(i%4)*w,(i//4)*(h+24);sheet.paste(frame.crop(crop).convert('RGB'),(x,y));draw.text((x+2,y+h+3),mouth+'/'+eye,fill='#222')
  if mouth=='REST' and eye=='OPEN':frame.convert('RGB').save(dest/'composited-rest-open.png')
 sheet.save(dest/'face-contact.png');assert sha(scene)==source_hash
 record={**c,'sourceSceneSha256':source_hash,'bareSha256':sha(dest/'bare-face.png'),'mouthFit':fitted,'consumerContract':contract,'status':'candidate-static-review-required','method':'Single similarity matrix for full mouth+hair cels and single similarity for entire eye pair; harmonic erasure on copied scene only'}
 (dest/'registration.json').write_text(json.dumps(record,ensure_ascii=False,indent=2));print(json.dumps({'id':c['id'],'output':str(dest),'scale':fitted['scale'],'scope':scope}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('config');a=p.parse_args();main(a.config)
