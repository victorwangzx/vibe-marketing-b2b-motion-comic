"""Trace an existing approved reflected-view baseline; never creates observations."""
from pathlib import Path
import copy,hashlib,json,math,struct

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def bound(row,base):
 if not isinstance(row,dict) or not row.get('file') or not row.get('sha256'):raise ValueError('Mirrored baseline evidence binding missing')
 p=Path(row['file']);p=(p if p.is_absolute() else base/p).resolve()
 if not p.is_file() or sha(p)!=row['sha256']:raise ValueError('Mirrored baseline evidence missing/stale: '+str(p))
 return p

def resolve(shot,review,geometry_file,mother_file):
 geometry_file=Path(geometry_file).resolve();mother_file=Path(mother_file).resolve();data=read(mother_file);view=shot['view']
 if view in data['views']:
  return data['views'][view],{'basis':'direct-existing-view','sourceView':view,'orientationVariant':view,'signedReflectionApplied':False}
 d=review.get('motherViewDerivation',{});source_key=review.get('motherViewSourceKey')
 if not source_key or source_key not in data['views'] or review.get('motherViewOrientationVariant')!=view or review.get('signedReflectionApplied') is not True:raise ValueError('Missing explicit traced reflected-view declaration; view aliases are not interchangeable')
 gm=read(geometry_file);usage_file=bound(d.get('usageEvidence'),geometry_file.parent);usage=read(usage_file);derived=bound(d.get('actualDerivedGeometry'),geometry_file.parent);source=bound(gm.get('derivation',{}).get('sourceGeometry'),geometry_file.parent)
 if derived!=geometry_file or bound(d.get('actualSourceGeometry'),geometry_file.parent)!=source or usage.get('sourceGeometrySha256')!=sha(source) or usage.get('derivedGeometrySha256')!=sha(derived):raise ValueError('Mirrored source/derived geometry differs from established usage')
 leftdir=geometry_file.parent.parent;rightdir=source.parent.parent;manifest_file=bound(d.get('currentLeftManifest'),geometry_file.parent);manifest=read(manifest_file)
 if manifest_file!=leftdir/'manifest.json' or manifest.get('role')!=shot['role'] or manifest.get('view')!=view:raise ValueError('Derived view/role/manifest mismatch')
 home=next((p for p in geometry_file.parents if p.name=='facial-features'),None)
 if home is None:raise ValueError('No existing role feature home')
 rolehome=home.parent
 if (rolehome/usage.get('sourceView','')).resolve()!=rightdir or (rolehome/usage.get('derivedView','')).resolve()!=leftdir:raise ValueError('Usage source/derived view path differs')
 sm=read(source)
 if gm.get('role')!=shot['role'] or sm.get('role')!=shot['role'] or sm.get('view')!=source_key:raise ValueError('Source geometry view/role differs from explicit mother baseline')
 decision=bound(gm.get('derivation',{}).get('decision'),geometry_file.parent);declared=bound(manifest.get('derivation',{}).get('decision'),manifest_file.parent);dec=read(decision)
 quote=dec.get('userEvidence','')
 if decision!=declared or not quote or not any(w in quote.lower() for w in ['翻转','镜像','mirror']) or any(w in quote for w in ['不要','禁止','不得','除非']) or usage.get('userMirroringEvidence')!=quote or d.get('userEvidence')!=quote:raise ValueError('Actual user-approved mirror decision missing/inconsistent')
 if Path(dec.get('sourceView','')).resolve()!=rightdir or Path(dec.get('outputView','')).resolve()!=leftdir or 'mirror' not in dec.get('scope','').lower():raise ValueError('User mirror decision does not cover these actual views')
 source_manifest=bound(manifest.get('derivation',{}).get('sourceManifest'),manifest_file.parent)
 if source_manifest!=rightdir/'manifest.json' or read(source_manifest).get('view')!=source_key or read(source_manifest).get('role')!=shot['role']:raise ValueError('Source manifest role/view/SHA mismatch')
 for geo,file in [(gm,geometry_file),(sm,source)]:
  mp=Path(geo.get('sourceFaceProportions',geo.get('masterProportions','')));mp=(mp if mp.is_absolute() else file.parent/mp).resolve()
  if mp!=mother_file or geo.get('faceProportionsSha256')!=sha(mother_file):raise ValueError('Source/derived geometry uses different original proportions')
 proportions=manifest.get('masterProportions',{});pp=Path(proportions.get('path',''));pp=(pp if pp.is_absolute() else manifest_file.parent/pp).resolve()
 if pp!=mother_file or proportions.get('sha256')!=sha(mother_file):raise ValueError('Derived manifest proportions SHA mismatch')
 original=data['views'][source_key];mother=Path(original['source']).resolve()
 if sha(mother)!=original['sourceSha256'] or manifest.get('approvedMotherSha256')!=sha(mother) or Path(manifest.get('approvedMother','')).resolve()!=mother:raise ValueError('Original mother identity/SHA mismatch')
 raw=mother.read_bytes();size=list(struct.unpack('>II',raw[16:24]))
 if raw[:8]!=b'\x89PNG\r\n\x1a\n' or size!=original['sourceCanvas']:raise ValueError('Original mother canvas differs')
 if 'reflection' not in gm.get('derivation',{}).get('operation','').lower():raise ValueError('Geometry is not the recorded existing horizontal reflection')
 for field in ['restCornerWidthPx']:
  if not math.isclose(gm[field],sm[field],abs_tol=1e-4):raise ValueError('Reflected geometry changed unsigned width')
 if not math.isclose(gm['restAngleDegrees'],-sm['restAngleDegrees'],abs_tol=1e-4):raise ValueError('Reflected geometry angle is not sign reversed')
 result=copy.deepcopy(original);W=size[0]
 def reflect(p):return [W-1-p[0],p[1]]
 marks=result['landmarksOriginalPixels'];old=original['landmarksOriginalPixels']
 for left,right in [('mouthLeft','mouthRight'),('eyeAxisLeft','eyeAxisRight')]:marks[left],marks[right]=reflect(old[right]),reflect(old[left])
 for key in ['noseBase','chinTip']:marks[key]=reflect(old[key])
 if 'faceWidthXExtents'in old:marks['faceWidthXExtents']=[W-1-old['faceWidthXExtents'][1],W-1-old['faceWidthXExtents'][0]]
 # Crop rectangles are edge coordinates, unlike landmark pixel centers.
 if 'crop'in old:
  x0,y0,x1,y1=old['crop'];marks['crop']=[W-x1,y0,W-x0,y1]
 result['faceWidthLeft'],result['faceWidthRight']=reflect(original['faceWidthRight']),reflect(original['faceWidthLeft'])
 result['localHorizontal']=[original['localHorizontal'][0],-original['localHorizontal'][1]];result['localDown']=[-original['localDown'][0],original['localDown'][1]]
 for key in ['mouthAngleDegrees','headRollDegrees','mouthLateralOffsetFromNosePx']:result[key]=-original[key]
 result['baselineBasis']='traced-existing-approved-mirror;not-new-observation-or-same-pose-approval'
 return result,{'basis':result['baselineBasis'],'sourceView':source_key,'orientationVariant':view,'signedReflectionApplied':True,'motherFile':str(mother_file),'motherSha256':sha(mother_file),'usageEvidence':{'file':str(usage_file),'sha256':sha(usage_file)},'sourceGeometry':{'file':str(source),'sha256':sha(source)},'derivedGeometry':{'file':str(derived),'sha256':sha(derived)},'decision':{'file':str(decision),'sha256':sha(decision)},'coordinateRule':'landmarks x\u2032=(W-1)-x; swap image-left/right; crop edges reflect with W; unsigned lengths unchanged, signed angles/lateral offset reversed','interpretedSourceRecord':result}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--contract',required=True,type=Path);p.add_argument('--shot',required=True);a=p.parse_args()
 try:
  contract=a.contract.resolve();data=read(contract);rows=[s for s in data['shots'] if s.get('id')==a.shot]
  if len(rows)!=1:raise ValueError('Exact single contract shot required')
  shot=rows[0];g=bound({'file':shot['mouth']['geometry'],'sha256':shot['mouth']['geometrySha256']},contract.parent);m=bound(shot.get('anatomyReview',{}).get('motherProportions'),contract.parent);mv,trace=resolve(shot,shot['anatomyReview'],g,m)
  print(json.dumps({'passed':True,'role':shot['role'],'geometrySha256':sha(g),'sourceView':trace['sourceView'],'orientationVariant':trace['orientationVariant'],'basis':trace['basis'],'signedReflectionApplied':trace['signedReflectionApplied']}))
 except (OSError,KeyError,ValueError,TypeError) as e:print(json.dumps({'passed':False,'error':str(e)}));raise SystemExit(1)
