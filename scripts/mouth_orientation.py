"""Bind source yaw/perspective independently of image roll; reflect only at use.
The original full mouth+hair state PNGs and source geometry stay immutable.
"""
from pathlib import Path
import hashlib,json

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def resolve(config,geometry):
 geometry=Path(geometry).resolve();meta=next((p/'feature-orientation.json' for p in geometry.parents if (p/'feature-orientation.json').is_file()),None)
 if meta is None:return None
 d=read(meta);source=d['components']['mouth'];g=read(geometry);source_authority=None
 # Role-level metadata can name one specific existing view. Never apply that
 # view's yaw/state SHA contract to unrelated frozen component directories.
 if source.get('sourceView') and source['sourceView']!=g.get('view'):
  declared={(meta.parent/r['file']).resolve() for r in source.get('sourceStates',{}).values() if r.get('file')}
  actual={(geometry.parent/r['file']).resolve() for r in g['states'].values()}
  if not declared or declared & actual:raise ValueError('Orientation sourceView contradicts its exact source-state paths')
  binding=config.get('existingSourceHeadOrientation')
  if not binding:return None
  # Read an existing same-view head direction and its actual component ancestry.
  # Do not transfer front yaw or front PNG hashes to the quarter library.
  hf=Path(binding['file']).resolve()
  if sha(hf)!=binding.get('sha256'):raise ValueError('Existing source-head orientation evidence changed')
  head=read(hf);mf=geometry.parent.parent/'manifest.json';lib=read(mf)
  if head.get('role')!=g.get('role') or head.get('view')!=g.get('view') or head.get('direction') not in ['screen-left','screen-right']:raise ValueError('Existing source-head direction belongs to another role/view or is unknown')
  if lib.get('role')!=g.get('role') or lib.get('view')!=g.get('view') or not lib.get('master') or head.get('masterSha256')!=lib.get('masterSha256'):raise ValueError('Head/component mother or view differs')
  mother=(mf.parent/lib['master']).resolve()
  if sha(mother)!=lib['masterSha256'] or (hf.parent/head['master']).resolve()!=mother:raise ValueError('Existing source-head mother changed')
  states=lib['states']['mouth'];bound={}
  for name,row in g['states'].items():
   ancestry=states[name];head_file=Path(ancestry['sourceHead']).resolve()
   match=[r for r in head['states'] if r.get('mouth')==name and r.get('eyes')=='OPEN' and (hf.parent/r['path']).resolve()==head_file]
   if (len(match)!=1 or sha(head_file)!=ancestry['sourceHeadSha256'] or match[0]['sha256']!=ancestry['sourceHeadSha256']
       or ancestry['sha256']!=row['sha256'] or sha(geometry.parent/row['file'])!=row['sha256']):raise ValueError('Existing component does not derive from bound source-head direction: '+name)
   bound[name]={'file':str(geometry.parent/row['file']),'sha256':row['sha256']}
  # The existing user's all-mouth-components instruction authorizes deciding
  # runtime reflection; independent same-view evidence supplies the source yaw.
  if source.get('mirrorPolicy')!='horizontal-at-consumption-complete-bundle' or not source.get('userStatement') or source.get('basis')!='user-confirmed-existing-library-orientation-2026-11-19':raise ValueError('Existing whole-mouth runtime reflection authority missing')
  yaw='image-right' if head['direction']=='screen-right' else 'image-left';near='image-left' if yaw=='image-right' else 'image-right'
  source={**source,'sourceView':g['view'],'yaw':yaw,'nearSide':near,'farSide':yaw,'sourceStates':bound}
  source_authority={'headManifest':binding,'componentManifest':{'file':str(mf),'sha256':sha(mf)},'basis':'existing-same-view-head-direction-and-exact-component-ancestry;not-front-yaw-inheritance'}
 target=config.get('targetMouthPerspective')
 if not target:raise ValueError('Mouth library has orientation metadata; original target perspective observation required before fitting')
 if target.get('coordinateConvention')!='audience-image-left-right' or target.get('basis')!='original-unmodified-scene':raise ValueError('Target mouth perspective lacks original-image convention/basis')
 original=target['originalScene']
 if str(Path(original['file']).resolve())!=str(Path(config['scene']).resolve()) or sha(original['file'])!=original['sha256']:raise ValueError('Target yaw is not bound to actual unchanged source')
 proof=target['observation'];
 if sha(proof['file'])!=proof['sha256']:raise ValueError('Target perspective observation changed')
 observed=read(proof['file'])
 if observed.get('originalScene')!=original or observed.get('perspective')!={k:target[k] for k in ['yaw','nearSide','farSide']}:raise ValueError('Target perspective differs from independent observation')
 g=read(geometry)
 for name,r in g['states'].items():
  if source['sourceStates'].get(name,{}).get('sha256')!=r['sha256']:raise ValueError('Orientation metadata belongs to different frozen state: '+name)
 # A genuinely frontal source scene need not be assigned a fictional yaw.
 # Preserve the existing front cel orientation; this path never authorizes
 # reflection, an unknown target, or use of front cels on a quarter view.
 if target.get('yaw')=='frontal-neutral':
  if (g.get('view')!='front' or source.get('sourceView')!='front'
      or target.get('nearSide')!='balanced' or target.get('farSide')!='balanced'
      or observed.get('view')!='front' or observed.get('yawAssessment')!='no-resolvable-near-far-asymmetry'
      or not observed.get('basis') or not observed.get('inspectedEvidence')):
   raise ValueError('Neutral target needs independent frontal observation; cannot bypass yaw for quarter/unknown view')
  for evidence in observed['inspectedEvidence']:
   if sha(evidence['file'])!=evidence.get('sha256'):raise ValueError('Frontal perspective observation evidence changed')
  return {'metadata':{'file':str(meta),'sha256':sha(meta)},'target':target,'horizontalMirror':False,'sourceCornerMapping':{'left':'L','right':'R'},'coordinateConvention':'audience-image-left-right','scope':'Independently observed frontal-neutral original; preserve existing front complete mouth+hair orientation with one similarity. No inferred yaw or reflection.'}
 valid={'image-left','image-right'}
 if any(source.get(k) not in valid or target.get(k) not in valid for k in ['yaw','nearSide','farSide']):raise ValueError('Unknown yaw/near/far sides; cannot infer mirror from roll')
 same=all(source[k]==target[k] for k in ['yaw','nearSide','farSide']);opposite=all(source[k]!=target[k] for k in ['yaw','nearSide','farSide'])
 if not (same or opposite):raise ValueError('Inconsistent yaw and near/far observations')
 if opposite and source['mirrorPolicy']!='horizontal-at-consumption-complete-bundle':raise ValueError('Source library does not permit runtime reflection')
 result={'metadata':{'file':str(meta),'sha256':sha(meta)},'target':target,'horizontalMirror':opposite,'sourceCornerMapping':{'left':'R' if opposite else 'L','right':'L' if opposite else 'R'},'coordinateConvention':'audience-image-left-right','scope':'One shared signed similarity of entire mouth+hair cels; no source PNG edit, per-state reshaping, or eye reflection.'}
 if source_authority:result['sourceOrientationAuthority']=source_authority
 return result

def verify(binding,config,geometry):
 expected=resolve(config,geometry)
 if binding!=expected:raise ValueError('Consumed orientation/mirror decision differs from source library and observed scene')
 return expected
