"""Behavioral regressions for planning scope and early production rejection. No media I/O."""
from pathlib import Path
import argparse,copy,json,tempfile,subprocess,sys
from speaking_shot_scope import compile_scope,require_scope,character_shots
from feature_qa_policy import make_plan,require as require_samples
from native_scope_preflight import require as require_native

def run(workdir,production_manifest=None):
 results=[]
 def case(name,fn,reject=False):
  try:fn()
  except (ValueError,AssertionError,KeyError) as e:
   if not reject:raise
   results.append({'case':name,'passed':True,'rejected':str(e)});return
  if reject:raise AssertionError('Failed to reject '+name)
  results.append({'case':name,'passed':True})
 with tempfile.TemporaryDirectory(dir=workdir) as tmp:
  q=Path(tmp);plan=q/'plan.json'
  shots=[{'id':'a','speaker':'teacher','visibleRoles':['teacher'],'startFrame':0,'endFrame':90},{'id':'b','speaker':None,'visibleRoles':[],'startFrame':90,'endFrame':180},{'id':'c','speaker':'narrator','visibleSpeaker':False,'visibleRoles':[],'startFrame':180,'endFrame':270},{'id':'d','speaker':'manager','visibleRoles':['manager','teacher'],'startFrame':270,'endFrame':360}]
  plan.write_text(json.dumps({'shots':shots}));scope=compile_scope(plan);assert scope['characterShotCount']==2 and scope['characterShotIds']==['a','d'];samples=make_plan(shots,scope)
  case('planning includes visible speakers only',lambda:require_samples(samples,shots,scope))
  for n in [0,1,3,25]:
   rows=[{'id':f's{i}','speaker':'x','visibleSpeaker':True,'startFrame':i*90,'endFrame':(i+1)*90} for i in range(n)]
   case('dynamic shot count '+str(n),lambda rows=rows:require_samples(make_plan(rows),rows))
  bad=copy.deepcopy(samples);bad['samples']=bad['samples'][:1];case('missing speaking sample',lambda:require_samples(bad,shots,scope),True)
  bad=copy.deepcopy(samples);bad['samples'].append({'shotId':'c','frame':200});case('voiceover must not add feature frame',lambda:require_samples(bad,shots,scope),True)
  timeline=copy.deepcopy(shots);timeline[0]['speaker']='other';case('timeline cannot redefine planned speaker',lambda:require_scope(scope,timeline),True)
  timeline=copy.deepcopy(shots);timeline[0]['visibleSpeaker']=False;case('timeline cannot reduce planned scope',lambda:require_scope(scope,timeline),True)
  def row(s):
   states={'eyes':['OPEN','HALF','CLOSED'],'mouth':['REST','MBP','AH','EE','O','U']}
   return {'id':s['id'],'role':s['speaker'],'mouthObservation':{'file':'measured'},'mouthOriginalDrawingCleanup':{'basis':'independent'},'originalEyeDrawingCleanup':{'basis':'independent'},**{k:{'sourceStates':dict.fromkeys(v,{}),'nativeLayers':dict.fromkeys(v,{}),**({'mode':'paired-similarity'} if k=='eyes' else {})} for k,v in states.items()}}
  contract={'rows':[row(s) for s in character_shots(shots)]};case('native coverage uses same planned set',lambda:require_native(contract,{'shots':shots},scope))
  bad=copy.deepcopy(contract);bad['rows'].pop();case('missing native shot',lambda:require_native(bad,{'shots':shots},scope),True)
  bad=copy.deepcopy(contract);bad['rows'].append(bad['rows'][0]);case('duplicate native shot',lambda:require_native(bad,{'shots':shots},scope),True)
  bad=copy.deepcopy(contract);bad['rows'][0]['eyes']['nativeLayers'].pop('CLOSED');case('missing actual closed state',lambda:require_native(bad,{'shots':shots},scope),True)
  bad=copy.deepcopy(contract);bad['rows'][0].pop('originalEyeDrawingCleanup');case('placement is not drawing cleanup',lambda:require_native(bad,{'shots':shots},scope),True)
  bad=copy.deepcopy(contract);bad['rows'][0]['eyes']['matrices']={};case('independent eye bypass',lambda:require_native(bad,{'shots':shots},scope),True)
  plan.write_text(json.dumps({'shots':shots[:1]}));case('changed planning source',lambda:require_scope(scope,shots),True)
  if production_manifest:
   manifest=Path(production_manifest).resolve();c=json.loads(manifest.read_text());root=(manifest.parent/c['projectRoot']).resolve();tl=json.loads((root/c['timeline']).read_text());original=json.loads((root/c['facialContract']).read_text());original['rows'].pop();badfile=q/'native.json';badfile.write_text(json.dumps(original));scopeplan=q/'real-plan.json';scopeplan.write_text(json.dumps(tl));scopefile=q/'scope.json';scopefile.write_text(json.dumps(compile_scope(scopeplan)));samplefile=q/'samples.json';samplefile.write_text(json.dumps(make_plan(tl['shots'],compile_scope(scopeplan))));marker=q/'render-called';c.update(projectRoot=str(root),facialContract=str(badfile),plannedFeatureScope=str(scopefile),featureSamplePlan=str(samplefile),nativeDataPolicyVersion=2,renderCommand=[sys.executable,'-c',f'from pathlib import Path;Path({str(marker)!r}).touch()']);mf=q/'production.json';mf.write_text(json.dumps(c));report=q/'report.json';p=subprocess.run([sys.executable,str(Path(__file__).with_name('production_preflight.py')),'--manifest',str(mf),'--report',str(report)],capture_output=True,text=True)
   assert p.returncode and not marker.exists();receipt=json.loads(report.read_text());assert len(receipt['checks'])==1 and 'native_scope_preflight.py' in receipt['checks'][0]['command'][1] and 'exactly planned' in receipt['checks'][0]['stderr'];results.append({'case':'actual production rejects missing registration before other gates/render','passed':True,'renderInvoked':False})
 return {'passed':True,'tests':results,'imagesViewed':0,'mediaRendered':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--work-dir',required=True);p.add_argument('--report',required=True);p.add_argument('--production-manifest');a=p.parse_args();r=run(a.work_dir,a.production_manifest);Path(a.report).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r))
