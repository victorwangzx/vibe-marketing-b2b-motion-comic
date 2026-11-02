"""Fit all mouth states with one similarity transform from REST corner pairs.
Coordinates are image pixels (x right, y down). No per-state resizing/centering.
Does not assert anatomical/scene quality; optional face-ratio diagnostics are read-only.
"""
from pathlib import Path
import argparse,json,hashlib,math
import numpy as np

def fit(geometry_path:Path,left,right):
 geometry_path=geometry_path.resolve();g=json.loads(geometry_path.read_text());rest=g['states'][g['restState']];l=np.array(rest['mouthLeft'],float);r=np.array(rest['mouthRight'],float);tl=np.array(left,float);tr=np.array(right,float)
 if tr[0]<=tl[0]:raise ValueError('Target points must be image-left then image-right; mirroring is not authorized')
 v=r-l;tv=tr-tl
 if np.linalg.norm(v)<1 or np.linalg.norm(tv)<1:raise ValueError('Degenerate mouth corner pair')
 scale=np.linalg.norm(tv)/np.linalg.norm(v);angle=math.atan2(tv[1],tv[0])-math.atan2(v[1],v[0]);c,s=math.cos(angle),math.sin(angle);a=scale*np.array([[c,-s],[s,c]]);translation=tl-a@l;matrix=np.eye(3);matrix[:2,:2]=a;matrix[:2,2]=translation;inverse=np.linalg.inv(matrix);mapping=lambda p:(a@np.array(p,float)+translation).tolist();states={}
 for name,rec in g['states'].items():
  f=geometry_path.parent/rec['file']
  if hashlib.sha256(f.read_bytes()).hexdigest()!=rec['sha256']:raise ValueError('Source PNG hash mismatch: '+str(f))
  states[name]={'source':str(f),'sourceSha256':rec['sha256'],'transformRef':'#/matrix3x3','predictedMouthCornerWidthPx':scale*rec['mouthCornerWidthPx'],'predictedApertureHeightPx':scale*rec['apertureHeightPx'],'mouthLeft':mapping(rec['mouthLeft']),'mouthRight':mapping(rec['mouthRight']),'fixedRigAnchor':mapping(g['fixedRigAnchor'])}
 residual=max(np.linalg.norm(np.array(mapping(l))-tl),np.linalg.norm(np.array(mapping(r))-tr))
 return {'schemaVersion':1,'geometry':str(geometry_path),'geometrySha256':hashlib.sha256(geometry_path.read_bytes()).hexdigest(),'role':g['role'],'view':g['view'],'sourceUnits':'native pixels','targetUnits':'scene pixels','scale':float(scale),'rotationDegreesImageCoordinates':math.degrees(angle),'matrix3x3':matrix.tolist(),'inverseAffineForPillow':inverse[:2,:].reshape(-1).tolist(),'targetRESTLeft':left,'targetRESTRight':right,'cornerFitResidualPx':float(residual),'states':states,'contract':'One identical transform for all complete mouth+hair PNGs; source coordinates and state offsets are already baked. Never apply observed offsets twice.','limits':'Two fitted points prove transform arithmetic only. Original face proportions, pose, bare-face cleanup and actual scene appearance require separate review.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--geometry',type=Path,required=True);p.add_argument('--left',required=True);p.add_argument('--right',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();point=lambda x:[float(v) for v in x.split(',')];result=fit(args.geometry,point(args.left),point(args.right));args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'scale':result['scale'],'rotationDegrees':result['rotationDegreesImageCoordinates'],'residual':result['cornerFitResidualPx']}))
if __name__=='__main__':main()
