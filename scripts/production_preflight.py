"""Run production gates BEFORE a render/mux command; no installations or shell."""
from pathlib import Path
import argparse,json,subprocess,sys,hashlib,os

def execute(manifest,report):
 report=str(Path(report).resolve());Path(report).parent.mkdir(parents=True,exist_ok=True)
 f=Path(manifest).resolve();c=json.loads(f.read_text());root=(f.parent/c['projectRoot']).resolve();skill=Path(__file__).resolve().parents[1];scripts=skill/'scripts';runtime=skill/'runtime/local-viseme-compositor';runtime=runtime if runtime.exists() else Path.home()/'Documents/Codex/tools/local-viseme-compositor'
 state_file=root/'notes/execution-state.json'
 state=json.loads(state_file.read_text()) if state_file.exists() else {}
 if max(state.get('executionPolicyVersion',1),c.get('executionPolicyVersion',2))>=2:
  binding=c.get('executionInputs')
  assert binding and binding.get('file') and binding.get('sha256'),'New production needs a bound current-input manifest'
  inputs=(root/binding['file']).resolve()
  assert hashlib.sha256(inputs.read_bytes()).hexdigest()==binding['sha256'],'Current-input manifest changed'
  from production_inputs import require_inputs
  actual=require_inputs(inputs)
  # Checkers inherit actual paths; current scripts must consume these or explicit CLI arguments.
  c['_currentInputs']=actual['assets']
  if state_file.exists():
   state['requiredFeatureAcceptanceVersion']=2
   state_file.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
  if c.get('operation','render')=='render':
   assert any((root/a).resolve()==Path(actual['assets']['renderEntry']) for a in c['renderCommand'][1:] if not a.startswith('--')),'Actual render command uses a different entry'
 # Local author runtime can be explicitly supplied; distributable defaults are relative.
 if c.get('localRuntime'):runtime=Path(c['localRuntime']).resolve()
 required=['ruleLedger','shotManifest','timeline','facialContract','dialoguePlan','frozenAudioReview','dialogueScope','renderCommand','exposesOccludedBackground']
 for k in required:assert k in c,'Missing production input '+k
 assert c['dialogueScope'] in ['proof','film'];assert isinstance(c['exposesOccludedBackground'],bool)
 assert isinstance(c['renderCommand'],list) and c['renderCommand'] and all(isinstance(x,str) for x in c['renderCommand'])
 if c.get('hasCaptions',True):assert c.get('captionCheckCommand'),'Actual caption check required'
 if c.get('nativeFeatureProduction',True):assert c.get('nativeEyeMode','paired-similarity')=='paired-similarity','Whole eye pair requires one similarity; per-eye production is withdrawn'
 assert isinstance(c.get('hasAnnotations'),bool),'Declare actual hasAnnotations; legacy unvalidated note paths are retired'
 if c['hasAnnotations']:
  for key in ['annotationContract','annotationPlan','annotationManifest','annotationValidator']:assert c.get(key),'Missing actual annotation input: '+key
 def path(k):return str((root/c[k]).resolve())
 ledger=json.loads(Path(path('ruleLedger')).read_text());assert ledger.get('context',{}).get('exposesOccludedBackground')==c['exposesOccludedBackground'],'Production/ledger motion context mismatch'
 from audio_acceptance import require
 require(json.loads(Path(path('frozenAudioReview')).read_text()))
 if c.get('usesSceneRepairMatte'):
  assert c.get('matteInvariantReport'),'Scene repair matte requires actual colour invariant evidence'
  matte=json.loads(Path(path('matteInvariantReport')).read_text());helper=Path(matte['helper']['file'])
  assert matte.get('passed') and matte.get('sameOutputAlpha') and matte.get('transparentCelRejected'),'Matte colour/alpha invariant failed'
  assert hashlib.sha256(helper.read_bytes()).hexdigest()==matte['helper']['sha256'],'Matte projection helper changed after actual test'
 if c.get('usesTransparentRigPrecisionRepair'):
  assert c.get('rgbaInvariantReport'),'Transparent rig requires actual precision invariant'
  rgba=json.loads(Path(path('rgbaInvariantReport')).read_text())
  assert rgba.get('passed') and rgba.get('actualDefaultConsumerColourError',999)<=1,'Default RGBA sampler precision check failed'
  for binding in [rgba['helper'],rgba['defaultConsumer']]:
   assert hashlib.sha256(Path(binding['file']).read_bytes()).hexdigest()==binding['sha256'],'RGBA sampling consumer changed after actual test'
 contract=json.loads(Path(path('facialContract')).read_text())
 sys.path.insert(0,str(runtime))
 from flat_skin_fill import require_contract as require_flat_skin_contract
 flat_skin_report=require_flat_skin_contract(path('facialContract'),root)
 Path(report).with_suffix('.flat-skin.json').write_text(json.dumps(flat_skin_report,ensure_ascii=False,indent=2)+'\n')
 if contract.get('originalEyeBackgroundProtectionRequired'):
  proof=json.loads(Path(contract['originalEyeBackgroundProtectionReport']).read_text())
  assert proof.get('passed') and len(proof.get('rows',[]))>0,'Original non-eye protection failed'
  def bind_tree(value):
   if isinstance(value,dict):
    if 'file' in value and 'sha256' in value:
     assert hashlib.sha256(Path(value['file']).read_bytes()).hexdigest()==value['sha256'],'Original protection evidence changed: '+value['file']
    for child in value.values():bind_tree(child)
   elif isinstance(value,list):
    for child in value:bind_tree(child)
  bind_tree(proof)
  for row in proof['rows']:
   assert len(row['actualSourceProtection'])==3 and all(x['unpreservedOriginalNonEyeInkPixels']==0 for x in row['actualSourceProtection']),'Original non-eye ink lost'
 checks=[['node',str(scripts/'validate-rule-execution.mjs'),'--ledger',path('ruleLedger'),'--stage','prepare'],['node',str(scripts/'validate-shot-images.mjs'),'--manifest',path('shotManifest'),'--timeline',path('timeline'),'--public-dir',str(root/c.get('publicDir','assets'))],['node',str(scripts/'validate-shot-durations.mjs'),'--timeline',path('timeline'),'--stage','prepare'],([sys.executable,str(runtime/'paired_native_contract.py'),'--input',path('facialContract'),'--report',str(Path(report).with_suffix('.facial.json'))] if contract.get('schema')=='native-paired-v1' else ['node',str(scripts/'validate-facial-library-contract.mjs'),'--contract',path('facialContract'),'--report',str(Path(report).with_suffix('.facial.json'))]),[sys.executable,str(runtime/'verify_dialogue_context.py'),'--project',str(root),'--plan',path('dialoguePlan'),'--scope',c['dialogueScope'],'--report',str(Path(report).with_suffix('.clock.json'))]]
 if contract.get('schema')=='native-paired-v1':
  scope_command=[sys.executable,str(scripts/'native_scope_preflight.py'),'--contract',path('facialContract'),'--timeline',path('timeline')]
  if c.get('nativeDataPolicyVersion',2)>=2:
   assert c.get('plannedFeatureScope'),'New native production requires frozen planning visible-speaker scope'
   assert c.get('featureSamplePlan'),'New production requires persisted feature sample plan'
   scope_command += ['--planned-scope',path('plannedFeatureScope'),'--sample-plan',path('featureSamplePlan')]
  else:
   assert c.get('legacyScopeReason'),'Explicit legacy unchanged-contract reason required; not for new plans'
  checks.insert(0,scope_command)
 if contract.get('schema')!='native-paired-v1':checks.insert(3,[sys.executable,str(runtime/'eye_foreground_clearance.py'),'--contract',path('facialContract'),'--report',str(Path(report).with_suffix('.eyes.json'))])
 if json.loads(Path(path('facialContract')).read_text()).get('eyeCleanupBoundaryRequired'):
  checks.insert(4,[sys.executable,str(runtime/'eye_cleanup_boundary.py'),'--contract',path('facialContract'),'--report',str(Path(report).with_suffix('.skin-boundary.json'))])
 # v10.6.0: force motion-comic QA suite before render when registration notes exist
 suite=scripts/'motion_comic_qa_suite.py'
 if not suite.exists():
  suite=runtime/'motion_comic_qa_suite.py'
 if suite.exists() and (root/'notes/registration').exists():
  checks.append([sys.executable,str(suite),'sync-speakers','--project',str(root)])
  checks.append([sys.executable,str(suite),'preflight','--project',str(root)])
 if c.get('captionCheckCommand'):checks.append(c['captionCheckCommand'])
 if c['hasAnnotations']:checks.append([sys.executable,c['annotationValidator'],'--contract',path('annotationContract'),'--plan',path('annotationPlan'),'--manifest',path('annotationManifest'),'--report',str(Path(report).with_suffix('.notes.json'))])
 receipts=[]
 for cmd in checks+[c['renderCommand']]:
  environment=dict(os.environ)
  for key,value in c.get('_currentInputs',{}).items():environment['COMIC_'+{'filmPayload':'FILM_PAYLOAD','captionManifest':'CAPTION_MANIFEST','captionTimeline':'CAPTION_TIMELINE'}.get(key,key.upper())]=value
  if c.get('canonicalValidatorPython'):environment['COMIC_PYTHON']=str(Path(c['canonicalValidatorPython']).resolve())
  p=subprocess.run(cmd,cwd=root,capture_output=True,text=True,env=environment);receipts.append({'command':cmd,'returnCode':p.returncode,'stdout':p.stdout[-3000:],'stderr':p.stderr[-1500:]})
  Path(report).write_text(json.dumps({'passed':p.returncode==0,'manifestSha256':hashlib.sha256(f.read_bytes()).hexdigest(),'renderInvoked':cmd==c['renderCommand'],'checks':receipts,'scope':'Executed input gates/order only; actual output QA separate.'},ensure_ascii=False,indent=2)+'\n')
  if p.returncode:raise ValueError('Production stopped before next command: '+str(cmd))
 return receipts
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--report',required=True);a=p.parse_args();execute(a.manifest,a.report)
