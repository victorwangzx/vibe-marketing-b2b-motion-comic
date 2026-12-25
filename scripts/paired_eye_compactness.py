"""One approved intrinsic compactness for an entire paired-eye rig.

Both halves derive the SAME scale from one factor; outer canthi remain fixed.
No independent target points, per-eye fitting, state offsets or new feature cels.
The resulting pair still receives one common scene similarity matrix.
"""
from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image

def require_settings(settings,source_refs,files):
 q=float(settings['factor']);assert 0<q<=1,'Shared eye compactness must be in(0,1]'
 assert settings['mode']=='shared-uniform-about-outer-canthi'
 assert settings['sharedAcrossStates'] is True
 assert not any(k in settings for k in ['leftFactor','rightFactor','leftTarget','rightTarget','stateOverrides']),'Independent eye/state controls forbidden'
 rec=settings['userDecision'];f=Path(rec['file']);assert hashlib.sha256(f.read_bytes()).hexdigest()==rec['sha256'],'Compactness decision changed'
 decision=json.loads(f.read_text())
 explicit=decision.get('accepted') is True and decision.get('answer')=='采用共用比例校正'
 corrective=decision.get('authorization')=='user-requested-eye-size-correction' and bool(decision.get('userQuote')) and bool(decision.get('measurementBasis'))
 assert explicit or corrective,'Shared compactness needs actual user choice or explicit eye-size correction evidence'
 assert abs(float(decision['factor'])-q)<1e-12,'Approved shared factor changed'
 assert decision['sourceReferences']==source_refs,'Compactness source references drifted'
 split=(source_refs[0][0]+source_refs[1][0])/2
 size=None
 for file in files:
  im=Image.open(file).convert('RGBA');size=size or im.size;assert im.size==size,'State canvas differs'
  alpha=np.array(im.getchannel('A'));col=int(split)
  assert not alpha[:,max(0,col-2):min(im.width,col+3)].any(),'Eye artwork intersects split; cannot apply paired compactness'
 return q,split

def branch_matrices(source_refs,factor):
 matrices=[]
 for x,y in source_refs:
  m=np.eye(3);m[0,0]=m[1,1]=factor;m[0,2]=(1-factor)*x;m[1,2]=(1-factor)*y;matrices.append(m)
 return matrices

def render(file,scene_matrix,size,source_refs,factor,render_layer):
 im=Image.open(file).convert('RGBA');split=(source_refs[0][0]+source_refs[1][0])/2
 columns=np.arange(im.width)[None,:];alpha=np.array(im.getchannel('A'));out=Image.new('RGBA',size)
 for index,inside in enumerate([columns<split,columns>=split]):
  cel=im.copy();cel.putalpha(Image.fromarray(np.where(inside,alpha,0).astype('uint8')))
  out.alpha_composite(render_layer(cel,np.asarray(scene_matrix)@branch_matrices(source_refs,factor)[index],size))
 return out
