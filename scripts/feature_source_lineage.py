"""Verify the actual selected cels' mother/role/view and per-file ancestry.
Source integrity only: never visual C0, sound, performance C1 or final approval.
"""
from pathlib import Path
import hashlib,json
BASE_MOUTH=('REST','MBP','AH','EE','O','U')
EYES=('OPEN','HALF','CLOSED')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def resolve_file(value,base):
 p=Path(value);return (p if p.is_absolute() else base/p).resolve()
def mother_binding(data,key,hkey,base):
 value=data[key]
 if isinstance(value,dict):
  if data.get(hkey) and data[hkey]!=value.get('sha256'):raise ValueError('Conflicting mother SHA declarations')
  return resolve_file(value['file'],base),value.get('sha256')
 return resolve_file(value,base),data.get(hkey)

def existing_counterpart_rig(directory,mf,m):
 """Validate an already-declared whole-pair counterpart, never create one.
 All source pixels, native anchors, identity evidence and ancestor authority
 are verified. This interface grants no arbitrary runtime eye reflection.
 """
 from PIL import Image,ImageOps
 directory=Path(directory).resolve()
 if mf.parent!=directory or m.get('status')!='source-pair-static-reviewed;per-shot-and-C1-required':raise ValueError('Counterpart lacks existing source review')
 if m.get('orientation')!='facing-image-left' or not m.get('operation','').startswith('Whole1254canvas horizontal counterpart'):raise ValueError('Unsupported existing counterpart operation')
 guide=m['sourceGuide'];gf=resolve_file(guide['file'],mf.parent)
 if sha(gf)!=guide.get('sha256') or gf.parent==directory:raise ValueError('Counterpart source guide changed/self-references')
 source_rig=existing_eye_rig(gf.parent)
 if Path(source_rig['file'])!=gf:raise ValueError('Counterpart does not use its source existing rig')
 source=read(gf);anchor=directory/'reference-anchors.json';data=read(anchor)
 master,msha,_=mother_for(directory);parent,parent_sha,_=mother_for(gf.parent)
 if master!=parent or msha!=parent_sha:raise ValueError('Counterpart mother differs from source')
 check_kind(gf.parent,'eyes',list(EYES),master,msha,m['role'],m['view'])
 for key in ('masterPrompt',):
  bound=m[key];file=resolve_file(bound['file'],mf.parent)
  if sha(file)!=bound.get('sha256'):raise ValueError('Counterpart identity record changed: '+key)
 review=m['sourceIdentityReview']
 if review.get('status')!='reviewed' or not review.get('basis') or not review.get('promptRecheck') or sha(resolve_file(review['evidence'],mf.parent))!=review.get('evidenceSha256'):raise ValueError('Counterpart identity review missing/changed')
 if data.get('role')!=m['role'] or data.get('view')!=m['view']:raise ValueError('Counterpart anchor identity differs')
 if set(m['states'])!=set(EYES):raise ValueError('Counterpart states incomplete')
 for name in EYES:
  row=m['states'][name];file=resolve_file(row['file'],mf.parent);src=resolve_file(row['sourceFile'],mf.parent)
  if file!=directory/(name+'.png') or src!=gf.parent/(name+'.png') or sha(file)!=row.get('sha256') or sha(src)!=row.get('sourceSha256'):raise ValueError('Counterpart source/state binding changed: '+name)
  with Image.open(file) as im,Image.open(src) as original:
   if im.mode!='RGBA' or original.mode!='RGBA' or im.size!=(1254,1254) or original.size!=im.size or im.tobytes()!=ImageOps.mirror(original).tobytes():raise ValueError('Counterpart is not the declared entire native reflection: '+name)
 image=data.get('referenceImage',{})
 if resolve_file(image.get('file',''),anchor.parent)!=directory/'OPEN.png' or image.get('sha256')!=sha(directory/'OPEN.png') or image.get('size')!=[1254,1254]:raise ValueError('Counterpart native OPEN binding changed')
 if set(data['landmarks'])!=set(source['landmarks']):raise ValueError('Counterpart source landmark set differs')
 for name,point in data['landmarks'].items():
  opposite=('right'+name[4:]) if name.startswith('left') else ('left'+name[5:])
  p=source['landmarks'][opposite]
  if point!=[1253-p[0],p[1]]:raise ValueError('Counterpart anchor differs from whole-pair reflection: '+name)
 return {'file':str(anchor),'sha256':sha(anchor),'sourceReferences':[data['landmarks'][k] for k in ['leftOuter','rightOuter']], 'interface':'existing-reviewed-whole-pair-counterpart','manifest':str(mf),'manifestSha256':sha(mf),'sourceRig':source_rig}
def project_feature_freeze(config,role,raw,library):
 """Existing source-only projects are opt-in by a real scene ancestor lock.
 Frozen projects cannot substitute same-hash project shadows or silently add
 library files. The lock grants no visual or performance qualification.
 """
 if not config.get('scene'):return None
 scene=Path(config['scene']).resolve()
 freeze=next((p/'notes/feature-library-lock.json' for p in [scene.parent,*scene.parent.parents] if (p/'notes/feature-library-lock.json').is_file()),None)
 if freeze is None:return None
 d=read(freeze)
 if d.get('schemaVersion')!=1 or d.get('basis')!='user-locked-existing-feature-library' or d.get('policy',{}).get('useExistingOnly') is not True or d.get('policy',{}).get('requiresExplicitUserFeatureChange') is not True:
  raise ValueError('Project feature freeze policy missing/unsupported')
 row=d.get('roles',{}).get(role)
 if not row or not row.get('directory') or not isinstance(row.get('files'),list) or not row['files']:raise ValueError('Project feature freeze does not cover role: '+str(role))
 home=resolve_file(row['directory'],freeze.parent);expected={}
 for item in row['files']:
  file=resolve_file(item['file'],freeze.parent);digest=item.get('sha256')
  if not file.is_relative_to(home) or file in expected or not isinstance(digest,str) or len(digest)!=64:raise ValueError('Invalid/duplicate frozen feature file: '+str(file))
  expected[file]=digest
 actual={p.resolve() for p in home.rglob('*') if p.is_file() and p.suffix.lower() in ('.png','.json','.md')}
 if actual!=set(expected):raise ValueError('Frozen feature file set changed (added/deleted/relocated source or metadata)')
 for file,digest in expected.items():
  if sha(file)!=digest:raise ValueError('Frozen feature file changed: '+str(file))
 for selected in [raw,library,*([Path(config['eyeLibrary']).resolve()] if config.get('eyeLibrary') else [])]:
  selected=Path(selected).resolve()
  if not selected.is_relative_to(home):raise ValueError('Selected feature library is a new/project shadow outside frozen role directory: '+str(selected))
 return {'file':str(freeze),'sha256':sha(freeze),'roleDirectory':str(home),'files':expected}

def require_frozen_states(freeze,rows):
 if freeze is None:return None
 for group in rows:
  for row in group['states']:
   if freeze['files'].get(Path(row['file']).resolve())!=row['sha256']:raise ValueError('Selected source PNG is not the exact frozen existing path/SHA: '+row['file'])
 return {k:v for k,v in freeze.items() if k!='files'}

def existing_eye_rig(directory):
 """Read the selected library's existing interface, never a project guide.
 Older views without anchor files declare their pair in library.json instead.
 """
 directory=Path(directory).resolve();mf=locate_manifest(directory);m=read(mf)
 if mf.parent==directory and m.get('sourceGuide') and m.get('orientation'):
  return existing_counterpart_rig(directory,mf,m)
 declared=m.get('eyeUsage',{}).get('sourceAnchors');anchor=None
 if declared:
  value=declared.get('file') if isinstance(declared,dict) else declared
  anchor=resolve_file(value,mf.parent)
  if anchor.parent!=directory:raise ValueError('Library eye rig points outside selected eye directory')
  if isinstance(declared,dict) and sha(anchor)!=declared.get('sha256'):raise ValueError('Declared eye rig SHA changed')
 elif (directory/'source-anchors.json').is_file():anchor=directory/'source-anchors.json'
 if anchor:
  data=read(anchor);pair=[data['landmarks'][k] for k in ['leftOuter','rightOuter']]
  image=data.get('referenceImage')
  if image and (resolve_file(image['file'],anchor.parent)!=directory/'OPEN.png' or image.get('sha256')!=sha(directory/'OPEN.png')):
   raise ValueError('Existing eye rig is not bound to selected native OPEN')
  return {'file':str(anchor),'sha256':sha(anchor),'sourceReferences':pair,'interface':'source-anchors','manifest':str(mf),'manifestSha256':sha(mf)}
 home=next((p for p in [directory,*directory.parents] if p.name=='facial-features'),None)
 index=home/'library.json' if home else None;candidates=[]
 if index and index.is_file():
  for row in read(index).get('views',{}).values():
   eyes=row.get('eyes',{})
   if eyes.get('directory') and resolve_file(eyes['directory'],home)==directory and eyes.get('sourceReferences'):
    candidates.append(eyes['sourceReferences'])
 if not candidates and index and index.is_file():
  # Older verified native variants already carry their rig in the immutable
  # extraction manifest/reference file, rather than the primary view index.
  # Read that existing interface; never substitute project annotations.
  variants=[]
  for row in read(index).get('verifiedVariants',[]):
   states=row.get('states',{})
   if row.get('status')=='verified-source-assets' and set(states)==set(EYES) and all(resolve_file(states[k]['file'],home)==directory/(k+'.png') for k in EYES):
    variants.append(row)
  if len(variants)==1 and (directory/'reference-anchors.json').is_file():
   from verify_feature_asset_record import require as require_asset_record
   validated={f.resolve() for f in require_asset_record(variants[0]['validation'],base=home)}
   for k in EYES:
    if directory/(k+'.png') not in validated:raise ValueError('Verified eye variant lacks per-file validation')
    if sha(directory/(k+'.png'))!=variants[0]['states'][k]['sha256']:raise ValueError('Verified eye variant state changed')
   anchor=directory/'reference-anchors.json';data=read(anchor);image=data.get('referenceImage',{})
   if resolve_file(image.get('file',''),anchor.parent)!=directory/'OPEN.png' or image.get('sha256')!=sha(directory/'OPEN.png'):
    raise ValueError('Verified variant rig does not bind its native OPEN')
   crop,place=m.get('crop'),m.get('place');native=m.get('landmarks',{})
   if not crop or not place or not native or set(native)!=set(data.get('landmarks',{})):
    raise ValueError('Verified variant lacks its existing extraction-to-rig mapping')
   for label,point in native.items():
    expected=[point[0]-crop[0]+place[0],point[1]-crop[1]+place[1]]
    if data['landmarks'][label]!=expected:raise ValueError('Verified variant rig differs from its original extraction: '+label)
   return {'file':str(anchor),'sha256':sha(anchor),'sourceReferences':[data['landmarks'][k] for k in ['leftOuter','rightOuter']],
    'interface':'verified-existing-native-variant','manifest':str(mf),'manifestSha256':sha(mf),'variantId':variants[0]['id'],
    'index':str(index),'indexSha256':sha(index)}
 if len(candidates)!=1:raise ValueError('Selected eye library has no unique existing rig interface: '+str(directory))
 return {'file':str(index),'sha256':sha(index),'sourceReferences':candidates[0],'interface':'library-index','manifest':str(mf),'manifestSha256':sha(mf)}

def require_existing_eye_rig(config,raw,consumed=None):
 if not config.get('sourceEyeReferences'):return None
 directory=Path(config.get('eyeLibrary',str(Path(raw)/'eyes'))).resolve();rig=existing_eye_rig(directory)
 if config['sourceEyeReferences']!=rig['sourceReferences']:
  raise ValueError('Source eye references differ from existing library rig; project-reannotated source points cannot override it')
 if config.get('eyeCoordinateConvention') is not None:
  from eye_coordinate_convention import require as require_coordinate_convention
  rig['coordinateConventionAudit']=require_coordinate_convention(config,rig=rig,consumed=consumed)
 elif consumed is not None and consumed.get('eyes',{}).get('coordinateConvention') is not None:
  raise ValueError('Consumer cannot opt into a coordinate convention absent from registration')
 if consumed is not None:
  refs=consumed.get('eyes',{}).get('sourceReferences',{})
  if [refs.get('left'),refs.get('right')]!=rig['sourceReferences']:
   raise ValueError('Consumed eye references differ from existing library rig')
 return rig
def manifests(directory):
 directory=Path(directory).resolve()
 for p in [directory,*directory.parents]:
  f=p/'manifest.json'
  if f.is_file():yield f,read(f)
  if p.name=='facial-features':break

def locate_manifest(directory):
 try:return next(manifests(directory))[0]
 except StopIteration:raise ValueError('Feature source manifest missing: '+str(directory))
def not_retired(d,label):
 if any(w in str(d.get('status','')).lower() for w in ['rejected','retired','withdrawn']):raise ValueError('Feature source is rejected: '+str(label))
def identity(directory,role,view):
 """Use actual ancestor declarations, including old children with no identity."""
 roles=[];views=[]
 for f,d in manifests(directory):
  not_retired(d,f)
  if d.get('role'):roles.append((f,d['role']))
  v=d.get('view',d.get('angle'))
  if v:views.append((f,v))
 if not roles or any(r!=role for _,r in roles):raise ValueError('Feature role differs/missing for '+role+': '+str(directory))
 if not views or any(v!=view for _,v in views):raise ValueError('Feature view differs/missing for '+view+': '+str(directory))
def mother_for(library):
 found=[]
 for f,d in manifests(library):
  for key,hkey in [('approvedMother','approvedMotherSha256'),('characterMaster','characterMasterSha256'),('master','masterSha256')]:
   if d.get(key):
    m,digest=mother_binding(d,key,hkey,f.parent)
    if not digest or sha(m)!=digest:raise ValueError('Approved mother missing/changed: '+str(m))
    found.append((m,digest,f))
 if not found:raise ValueError('Actual role mother binding missing: '+str(library))
 if any(m!=found[-1][0] or s!=found[-1][1] for m,s,_ in found):raise ValueError('Child mother differs from ancestor authority')
 return found[-1]
def selected_library(raw):
 """Follow the same declared selection used by resolve_verified_library.
 The renderer separately retains its acceptance/asset-validation checks.
 """
 raw=Path(raw).resolve();mf=raw/'manifest.json'
 if mf.is_file():
  d=read(mf);name=d.get('recommendedNewSpeechProfile')
  if name:
   entry=d['speechProfiles'][name];f=resolve_file(entry['file'],raw)
   if sha(f)!=entry['sha256']:raise ValueError('Current speech profile index is stale')
   profile=read(f)
   if profile.get('status')!='static-C0-reviewed;C1-user-accepted-at-tested-shot':raise ValueError('Current speech profile lacks actual acceptance')
   evidence=profile['acceptance'];acceptance=resolve_file(evidence['file'],f.parent)
   if sha(acceptance)!=evidence['sha256']:raise ValueError('Speech profile acceptance record changed')
   accepted=read(acceptance)
   if accepted.get('status')!='user-normal-speed-review-accepted' or not accepted.get('userEvidence'):raise ValueError('Speech profile has no normal-speed acceptance')
   proof=accepted['proof']
   if sha(resolve_file(proof['file'],acceptance.parent))!=proof['sha256']:raise ValueError('Accepted speech proof changed or is missing')
   geometry=read(f.parent/'mouth/geometry.json')
   if not set(BASE_MOUTH).issubset(geometry['states']):raise ValueError('Current speech profile lacks required base states')
   for state,bound in geometry['states'].items():
    if sha(f.parent/'mouth'/(state+'.png'))!=bound.get('sha256'):raise ValueError('Current speech source changed: '+state)
   if sha(f.parent/'mouth/EE.png')!=accepted['mouthEEsha256']:raise ValueError('Reviewed EE differs from current EE')
   return f.parent,{'file':str(f),'sha256':sha(f),'acceptance':str(acceptance),'acceptanceSha256':sha(acceptance),'proof':str(resolve_file(proof['file'],acceptance.parent)),'proofSha256':proof['sha256']}
 if raw.parent.name=='profiles':
  selected,binding=selected_library(raw.parent.parent)
  if selected!=raw:raise ValueError('Direct profile is not the verified current profile')
  return selected,binding
 return raw,None

def validated_state_hash(file,mf,d):
 """Old filename-only manifests need real current per-file validation evidence."""
 refs=[]
 if d.get('sourceAssetValidation'):refs.append(d['sourceAssetValidation'])
 if d.get('assetValidation'):refs.append(d['assetValidation'])
 home=next((p for p in [mf.parent,*mf.parent.parents] if p.name=='facial-features'),None)
 if home and (home/'library.json').is_file():
  index=read(home/'library.json')
  if index.get('assetValidation'):refs.append(index['assetValidation'])
  refs.extend(v['validation'] for v in index.get('verifiedVariants',[]) if v.get('validation'))
 for ref in refs:
  rf=resolve_file(ref['file'],mf.parent)
  if not rf.is_file() or sha(rf)!=ref.get('sha256'):continue
  record=read(rf)
  if record.get('status')!='verified-source-assets' or not record.get('scope') or not record.get('evidence'):continue
  bound=next((v for v in record.get('sourceStateBindings',[]) if resolve_file(v['file'],rf.parent)==file),None)
  if bound:
   if any(sha(resolve_file(e['file'],rf.parent))!=e.get('sha256') for e in record['evidence']):raise ValueError('Feature validation evidence changed')
   if sha(file)!=bound.get('sha256'):raise ValueError('Validated feature pixels changed: '+str(file))
   return
 raise ValueError('Filename-only state lacks actual hash validation: '+str(file))

def state_entries(data, kind):
 entries=data.get('states',{})
 if isinstance(entries,dict):
  entries=entries.get(kind,entries)
 if isinstance(entries,list):
  normalized={}
  for row in entries:
   if not isinstance(row,dict) or not isinstance(row.get('state'),str) or not row['state'] or row['state'] in normalized:
    raise ValueError('Invalid/duplicate legacy named feature state')
   entry=dict(row)
   if entry.get('path'):
    if entry.get('file') and entry['file']!=entry['path']:raise ValueError('Conflicting legacy feature file/path')
    entry['file']=entry['path']
   if not entry.get('file') or not entry.get('sha256'):raise ValueError('Legacy named state requires exact file and SHA')
   normalized[row['state']]=entry
  entries=normalized
 if not isinstance(entries,dict):raise ValueError('Invalid feature state table')
 return entries

def check_kind(directory,kind,states,mother,mother_sha,role=None,view=None):
 directory=Path(directory).resolve();mf=locate_manifest(directory);d=read(mf);not_retired(d,mf)
 if role is not None:identity(directory,role,view)
 declared=d.get('sourceProvenance');provenance=None
 if declared:
  provenance=resolve_file(declared['file'],mf.parent)
  if sha(provenance)!=declared['sha256']:raise ValueError('Feature provenance changed')
  p=read(provenance);r=p.get('recipe',p);direct=r.get('source') or r.get('sourceMaster')
  if not direct:raise ValueError('Direct source image is missing from feature provenance')
  actual=resolve_file(direct,provenance.parent)
  if actual!=mother or sha(actual)!=mother_sha:raise ValueError('Feature direct source is a scene/other image, not the approved character mother: '+str(actual))
  for key in ['sourceSha256','sourceMasterSha256']:
   if key in r and r[key]!=mother_sha:raise ValueError('Feature provenance source hash changed')
 elif d.get('source'):
  actual=resolve_file(d['source'],mf.parent)
  if actual!=mother or d.get('sourceSha256')!=mother_sha or sha(actual)!=mother_sha:raise ValueError('Native feature source is not the approved character mother: '+str(actual))
 else:
  declared_m=d.get('approvedMother') or d.get('characterMaster') or d.get('sourceMaster') or d.get('master');declared_sha=d.get('approvedMotherSha256') or d.get('characterMasterSha256') or d.get('sourceMasterSha256') or d.get('masterSha256')
  if isinstance(declared_m,dict):
   if declared_sha and declared_sha!=declared_m.get('sha256'):raise ValueError('Conflicting feature mother declarations')
   declared_sha=declared_m.get('sha256');declared_m=declared_m.get('file')
  if not declared_m or resolve_file(declared_m,mf.parent)!=mother or declared_sha!=mother_sha:raise ValueError('Feature manifest does not bind the actual approved mother')
 rows=[];entries=state_entries(d,kind)
 for state in states:
  file=(directory/(state+'.png')).resolve();actual_sha=sha(file);entry=entries.get(state)
  if isinstance(entry,dict):
   not_retired(entry,file)
   if entry.get('file') and resolve_file(entry['file'],mf.parent)!=file:raise ValueError('Manifest state file differs: '+state)
   if entry.get('sha256')!=actual_sha:raise ValueError('State hash missing/changed: '+str(file))
   if entry.get('sourceMaster') and (resolve_file(entry['sourceMaster'],mf.parent)!=mother or entry.get('sourceMasterSha256')!=mother_sha):raise ValueError('State belongs to another mother: '+state)
  elif isinstance(entry,str):
   if len(entry)==64 and all(c in '0123456789abcdef' for c in entry):
    if entry!=actual_sha:raise ValueError('Native state hash changed: '+state)
   else:
    if resolve_file(entry,mf.parent)!=file:raise ValueError('Manifest state file differs: '+state)
    if not d.get('sourceControls'):raise ValueError('Constrained legacy atlas lacks source controls')
    validated_state_hash(file,mf,d)
  else:
   # Some unchanged legacy view manifests index mouth states only. Read the
   # existing authoritative eye index, never invent a project-side manifest.
   # Parent mother/role/view checks above and real validation remain mandatory.
   home=next((p for p in [directory,*directory.parents] if p.name=='facial-features'),None)
   index=read(home/'library.json') if home and (home/'library.json').is_file() else {}
   selected=index.get('views',{}).get(view,{}).get(kind,{}) if kind=='eyes' else {}
   indexed=selected.get('states',{}).get(state,{})
   not_retired(selected,'Current indexed eye directory')
   if isinstance(indexed,dict):not_retired(indexed,'Current indexed eye state: '+state)
   if (index.get('role')!=role or not selected.get('directory')
       or resolve_file(selected['directory'],home)!=directory
       or not isinstance(indexed,dict) or not indexed.get('file')
       or resolve_file(indexed['file'],home)!=file or indexed.get('sha256')!=actual_sha):
    raise ValueError('Selected state lacks mother provenance binding: '+state)
   validated_state_hash(file,mf,d)
  rows.append({'kind':kind,'state':state,'file':str(file),'sha256':actual_sha})
 return {'manifest':str(mf),'manifestSha256':sha(mf),'provenance':str(provenance) if provenance else None,'states':rows}

def require(config,consumed=None):
 raw=Path(config['library']).resolve();library,profile=selected_library(raw);role=config.get('role');view=config.get('view')
 if not role or not view:raise ValueError('Feature role/view must be explicit in registration')
 freeze=project_feature_freeze(config,role,raw,library)
 eye_rig=require_existing_eye_rig(config,raw,consumed)
 identity(library,role,view)
 if profile:
  p=read(profile['file'])
  if p.get('role')!=role or p.get('view')!=view:raise ValueError('Selected profile role/view differs')
 mother,msha,authority=mother_for(library)
 states=list(BASE_MOUTH)+(['EE_NARROW'] if (library/'mouth/EE_NARROW.png').is_file() else [])
 rows=[check_kind(library/'mouth','mouth',states,mother,msha,role,view)]
 if config.get('sourceEyeReferences'):rows.append(check_kind(Path(config.get('eyeLibrary',str(raw/'eyes'))),'eyes',list(EYES),mother,msha,role,view))
 freeze_audit=require_frozen_states(freeze,rows)
 if config.get('resolvedLibrary') and Path(config['resolvedLibrary']).resolve()!=library:raise ValueError('Recorded resolved library differs from actual current selection')
 if consumed is not None:
  if consumed.get('role')!=role or consumed.get('view')!=view:raise ValueError('Consumed feature role/view differs')
  expected_kinds={r['states'][0]['kind'] for r in rows}
  actual_kinds=set(consumed.get('scope',[]))
  if not actual_kinds or not actual_kinds.issubset(expected_kinds):raise ValueError('Consumed feature scope is empty or exceeds selected sources')
  for group in rows:
   kind=group['states'][0]['kind']
   if kind not in actual_kinds:continue
   expected={r['state']:r for r in group['states']};actual=consumed.get(kind,{}).get('states',{})
   if set(actual)!=set(expected):raise ValueError('Consumed selected states differ: '+kind)
   for state,r in expected.items():
    b=actual[state]
    if Path(b.get('file','')).resolve()!=Path(r['file']) or b.get('sha256')!=r['sha256']:raise ValueError('Consumed state file/hash differs from registered source: '+kind+'/'+state)
   prior=config.get('consumerContract',{}).get(kind,{}).get('states')
   if prior is not None and prior!=actual:raise ValueError('Consumer state bindings differ from registration: '+kind)
  geometry=library/'mouth/geometry.json';bound=consumed.get('mouth',{})
  if 'mouth' in actual_kinds and (Path(bound.get('geometry','')).resolve()!=geometry.resolve() or bound.get('geometrySha256')!=sha(geometry)):raise ValueError('Consumed mouth geometry differs from resolved library')
 return {'passed':True,'role':role,'view':view,'rawLibrary':str(raw),'resolvedLibrary':str(library),'selectedProfile':profile,'projectFeatureFreeze':freeze_audit,'existingEyeRig':eye_rig,'approvedMother':str(mother),'approvedMotherSha256':msha,'authorityManifest':str(authority),'authorityManifestSha256':sha(authority),'sources':rows,'scope':'Actual selected-source ancestry, existing eye-rig consumption, frozen-source identity when present, role/view and per-state file/hash bindings only; visual anatomy, audio and C1 still required.'}
