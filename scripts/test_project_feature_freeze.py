"""Real unchanged-source check plus isolated source-freeze consumer negatives."""
from pathlib import Path
import argparse,copy,hashlib,json,shutil,tempfile
from feature_source_lineage import require,existing_eye_rig,BASE_MOUTH,EYES

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--project',required=True,type=Path);ap.add_argument('--report',required=True,type=Path);a=ap.parse_args();rows=[]
 H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
 def W(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
 def check(name,call,want):
  try:r=call();accepted=True;error=None
  except (ValueError,KeyError,TypeError,OSError) as e:r=None;accepted=False;error=str(e)
  rows.append({'case':name,'accepted':accepted,'expectedAccepted':want,'passed':accepted==want,'error':error});assert accepted==want,(name,error)
  return r
 P=a.project.resolve();original=json.loads((P/'source/S01T06-left-qualified-candidate.json').read_text());original['sourceEyeReferences']=existing_eye_rig(original['eyeLibrary'])['sourceReferences']
 result=check('actual existing Chen source and project freeze unchanged',lambda:require(original),True);assert result['projectFeatureFreeze']
 old=copy.deepcopy(original);old.pop('scene',None);result=check('source-only no-scene analysis retains original ancestry checks',lambda:require(old),True);assert result['projectFeatureFreeze'] is None
 # Fixture-only PNG bytes are not a visual/C0 source qualification.
 png=bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000b49444154789c636000020000050001a5f645400000000049454e44ae426082')
 cases=['positive','shadow same bytes','changed PNG','changed manifest metadata','changed geometry','changed anchors','added PNG','added JSON','deleted file','role missing','resolved library mismatch','outside eye shadow','historical no freeze']
 for name in cases:
  with tempfile.TemporaryDirectory(prefix='feature-freeze-regression-') as td:
   T=Path(td);home=T/'shared/fixture/facial-features';lib=home/'front';project=T/'project';mother=T/'mother.png';mother.write_bytes(png)
   manifest={'role':'fixture','view':'front','approvedMother':str(mother),'approvedMotherSha256':H(mother),'states':{'mouth':{},'eyes':{}}}
   for kind,states in [('mouth',BASE_MOUTH),('eyes',EYES)]:
    for state in states:
     f=lib/kind/(state+'.png');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(png);manifest['states'][kind][state]={'file':kind+'/'+state+'.png','sha256':H(f),'sourceMaster':str(mother),'sourceMasterSha256':H(mother)}
   W(lib/'manifest.json',manifest);W(lib/'mouth/geometry.json',{'fixture':'unchanged geometry'});W(lib/'eyes/source-anchors.json',{'fixture':'source interface protocol only, no rendering approval','landmarks':{'leftOuter':[0,0],'rightOuter':[1,1]}})
   scene=project/'assets/scenes/S.png';scene.parent.mkdir(parents=True);scene.write_bytes(png)
   freeze={'schemaVersion':1,'basis':'user-locked-existing-feature-library','policy':{'useExistingOnly':True,'requiresExplicitUserFeatureChange':True},'roles':{'fixture':{'directory':str(home),'files':[{'file':str(f.resolve()),'sha256':H(f)} for f in sorted(home.rglob('*')) if f.is_file() and f.suffix.lower() in ('.png','.json','.md')]}}};ff=project/'notes/feature-library-lock.json';W(ff,freeze)
   config={'role':'fixture','view':'front','library':str(lib),'eyeLibrary':str(lib/'eyes'),'sourceEyeReferences':[[0,0],[1,1]],'scene':str(scene)}
   if name=='shadow same bytes':
    shadow=project/'qa/shadow';shutil.copytree(lib,shadow);config['library']=str(shadow);config['eyeLibrary']=str(shadow/'eyes')
   if name=='outside eye shadow':
    shadow=project/'qa/eye-shadow';shutil.copytree(lib/'eyes',shadow);config['eyeLibrary']=str(shadow)
   if name=='changed PNG':(lib/'eyes/OPEN.png').write_bytes(png+b'changed')
   if name=='changed manifest metadata':manifest['metadataRevision']='unrequested';W(lib/'manifest.json',manifest)
   if name=='changed geometry':W(lib/'mouth/geometry.json',{'fixture':'changed geometry'})
   if name=='changed anchors':W(lib/'eyes/source-anchors.json',{'fixture':'changed anchors'})
   if name=='added PNG':(lib/'eyes/NEW.png').write_bytes(png)
   if name=='added JSON':W(lib/'new-source.json',{'new':True})
   if name=='deleted file':(lib/'eyes/source-anchors.json').unlink()
   if name=='role missing':freeze['roles']={};W(ff,freeze)
   if name=='resolved library mismatch':config['resolvedLibrary']=str(project/'shadow')
   if name=='historical no freeze':ff.unlink()
   check('isolated actual require: '+name,lambda:require(config),name in ('positive','historical no freeze'))
 report={'passed':all(r['passed'] for r in rows),'cases':rows,'scope':'Existing-source identity/integrity only; fixture authorization/geometry are not real source C0, scene or performance approval. Shared assets never mutated.'};a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'cases':len(rows)}))
if __name__=='__main__':main()
