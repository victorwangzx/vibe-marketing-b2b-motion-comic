"""Explicit observed-anatomy calibration versus unchanged library rig controls.
Technical coordinate contract only; never authenticates visual point semantics.
"""
from pathlib import Path
import hashlib,json,math,struct
MODE='anatomical-calibration-with-frozen-rig'
LABELS=('leftOuter','rightOuter')
FIELDS={'mode','anatomicalSourceOuterCanthi','observedTargetOuterCanthi','rigSourceReferences','derivedRigTargetReferences','targetReferenceBasis','matrix3x3','transformChain'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bound(b,base=Path('.')):
 if not isinstance(b,dict) or not b.get('file') or not b.get('sha256'):raise ValueError('Coordinate convention requires exact evidence file/SHA')
 p=Path(b['file']);p=(p if p.is_absolute() else base/p).resolve()
 if not p.is_file() or sha(p)!=b['sha256']:raise ValueError('Coordinate convention evidence changed: '+str(p))
 return p
def points(value):
 if not isinstance(value,list) or len(value)!=2 or any(not isinstance(p,list) or len(p)!=2 or any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in p) for p in value):raise ValueError('Coordinate convention needs exactly two finite observed points')
 return value
def matrix(source,target):
 p,q=points(source);u,v=points(target);x,y=q[0]-p[0],q[1]-p[1];xx,yy=v[0]-u[0],v[1]-u[1];d=x*x+y*y
 if d<=0 or xx*xx+yy*yy<=0:raise ValueError('Degenerate anatomical calibration')
 a,b=(xx*x+yy*y)/d,(yy*x-xx*y)/d
 return [[a,-b,u[0]-a*p[0]+b*p[1]],[b,a,u[1]-b*p[0]-a*p[1]],[0.,0.,1.]]
def project(M,pair):return [[M[0][0]*x+M[0][1]*y+M[0][2],M[1][0]*x+M[1][1]*y+M[1][2]] for x,y in points(pair)]
def same(a,b):
 if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
 return isinstance(a,(int,float)) and isinstance(b,(int,float)) and math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-8
def point_enclosure(row,label,legacy_field):
 values=row.get('perLandmarkRadialEnclosurePixels')
 if values is None:return float(row[legacy_field])
 if not isinstance(values,dict) or label not in values:raise ValueError('Missing actual per-landmark enclosure: '+label)
 value=values[label]
 if not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:raise ValueError('Invalid actual per-landmark enclosure: '+label)
 return float(value)

def require(config,rig=None,actual_matrix=None,consumed=None):
 c=config.get('eyeCoordinateConvention')
 if c is None:return None
 if not isinstance(c,dict) or set(c)!=FIELDS or c.get('mode')!=MODE:raise ValueError('Unsupported/incomplete explicit eye coordinate convention')
 if c['targetReferenceBasis']!='derived-rig-controls-not-observed':raise ValueError('Projected rig targets must be declared derived, never observed anatomical corners')
 extra=[k for k in ['eyeSharedCompactness','eyeMatrix','eyesMatrix','eyeTransforms','eyeTransformChain'] if config.get(k) is not None]
 if 'eyeSharedCompactness' in extra:
  from paired_eye_compactness import require_settings as require_eye_compactness
  eye_dir=Path(config.get('eyeLibrary',str(Path(config['library'])/'eyes')))
  require_eye_compactness(config['eyeSharedCompactness'],config['sourceEyeReferences'],[eye_dir/f'{state}.png' for state in ['OPEN','HALF','CLOSED']])
  extra.remove('eyeSharedCompactness')
 if c['transformChain']!=['eyes.matrix3x3'] or extra:raise ValueError('Coordinate conversion supports one eye matrix only, no additional transform')
 if not config.get('originalReferenceGuideRequired'):raise ValueError('Anatomical calibration requires a locked original reference guide')
 gf=bound(config.get('originalReferenceGuide'));g=json.loads(gf.read_text());original=bound(g['originalImage'],gf.parent)
 if g.get('basis')!='original-unmodified-image' or original!=Path(config['scene']).resolve():raise ValueError('Anatomical targets must come from unchanged original scene')
 eye=g.get('components',{}).get('eyes',{})
 if eye.get('fitLabels')!=list(LABELS) or eye.get('placementPolicy')!='user-two-outer-corners' or not eye.get('userInstruction') or eye.get('observationBasis')!='visible-original-anatomical-canthi':raise ValueError('Two independent observed target anatomical canthi required')
 sf=bound({'file':eye.get('sourceGuide'),'sha256':eye.get('sourceGuideSha256')},gf.parent);s=json.loads(sf.read_text());source=bound(s['referenceImage'],sf.parent)
 directory=Path(config.get('eyeLibrary',str(Path(config['library'])/'eyes'))).resolve()
 if source!=directory/'OPEN.png' or s.get('observationBasis')!='visible-native-anatomical-canthi':raise ValueError('Anatomical source observations must bind the unchanged selected native OPEN')
 for value in [s.get('uncertaintyPixels'),eye.get('targetUncertaintyPixels')]:
  if not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:raise ValueError('Actual anatomical observation uncertainty required')
 for record,file in [(g['originalImage'],original),(s['referenceImage'],source)]:
  raw=file.read_bytes()
  if raw[:8]!=b'\x89PNG\r\n\x1a\n' or list(struct.unpack('>II',raw[16:24]))!=record.get('size'):raise ValueError('Coordinate observation native PNG canvas differs')
 As=[s['landmarks'][k] for k in LABELS];At=[eye['originalLandmarks'][k] for k in LABELS]
 if c['anatomicalSourceOuterCanthi']!=As or c['observedTargetOuterCanthi']!=At:raise ValueError('Anatomical coordinate values differ from independent source/original observations')
 if rig is None:
  from feature_source_lineage import existing_eye_rig
  rig=existing_eye_rig(directory)
 Rs=rig['sourceReferences'];M=matrix(As,At);Rt=project(M,Rs)
 if c['rigSourceReferences']!=Rs or config.get('sourceEyeReferences')!=Rs:raise ValueError('Coordinate conversion cannot alter existing library rig controls')
 if not same(c['matrix3x3'],M):raise ValueError('Eye coordinate calibration matrix drift/additional transform')
 if not same(c['derivedRigTargetReferences'],Rt) or not same(config.get('targetEyeReferences'),Rt):raise ValueError('Missing/wrong second relation: rig targets must equal the unique matrix projection')
 if actual_matrix is not None and not same(actual_matrix,M):raise ValueError('Actual consumer eye matrix differs from unique anatomical calibration')
 if consumed is not None:
  e=consumed.get('eyes',{});refs=e.get('sourceReferences',{});targets=e.get('targetReferences',{})
  if set(e)-{'sourceReferences','targetReferences','matrix3x3','states','coordinateConvention','transformChain','blink'}:raise ValueError('Additional eye consumer transforms/fields are unsupported in coordinate-conversion mode')
  if e.get('coordinateConvention')!=c or e.get('transformChain')!=['eyes.matrix3x3']:raise ValueError('Consumer dropped/changed explicit coordinate convention or single-matrix chain')
  if [refs.get('left'),refs.get('right')]!=Rs or not same([targets.get('left'),targets.get('right')],Rt) or not same(e.get('matrix3x3'),M):raise ValueError('Consumed rig relations/matrix differ from anatomical calibration')
  if set(e.get('states',{}))!={'OPEN','HALF','CLOSED'} or any(v.get('transformRef')!='eyes.matrix3x3' or any(k in v for k in ['matrix3x3','matrix','transformChain','offset']) for v in e['states'].values()):raise ValueError('All three native eye states must consume only the one eye matrix')
 return {'mode':MODE,'originalGuide':{'file':str(gf),'sha256':sha(gf)},'anatomicalSourceGuide':{'file':str(sf),'sha256':sha(sf)},'rigSourceReferences':Rs,'derivedRigTargetReferences':Rt,'targetReferenceBasis':c['targetReferenceBasis'],'matrix3x3':M,'scope':'Coordinate convention and exact consumer relations only; observed point semantics, shape, image QA and C0/C1 remain unapproved'}
