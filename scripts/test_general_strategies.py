"""Local regression: actual input consumers, no uploads, installs or film renders."""
from pathlib import Path
import argparse,json,sys,tempfile,copy,hashlib,subprocess,importlib.util
p=argparse.ArgumentParser();p.add_argument('--project',required=True);p.add_argument('--runtime',required=True);p.add_argument('--workdir',required=True);p.add_argument('--report',required=True);a=p.parse_args();project=Path(a.project).resolve();runtime=Path(a.runtime).resolve();work=Path(a.workdir).resolve();work.mkdir(parents=True,exist_ok=True);skill=Path(__file__).resolve().parents[1];sys.path.insert(0,str(skill/'scripts'));sys.path.insert(0,str(runtime));rows=[]
def case(name,fn,negative=False):
 try:fn()
 except (AssertionError,ValueError,KeyError,PermissionError) as e:
  if not negative:raise
  rows.append({'case':name,'passed':True,'rejected':str(e)});return
 if negative:raise AssertionError('Bad input accepted: '+name)
 rows.append({'case':name,'passed':True})
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');return p
from verify_dialogue_context import validate
plan=load(project/'source/full-film-clock-plan-v1.0.json');timeline=load(project/'source/proof-master-timeline.json')
case('full-film-accepted-as-film',lambda:(_ for _ in ()).throw(AssertionError(validate(plan,timeline,'film'))) if validate(plan,timeline,'film') else None)
assert validate(plan,timeline,'proof');rows.append({'case':'full-film-rejected-as-proof','passed':True})
bad=copy.deepcopy(plan);bad['windows'][0]['frames'][100]['masterFrame']=0;assert validate(bad,timeline,'film');rows.append({'case':'reordered-film-frame-rejected','passed':True})
from audio_acceptance import require
record=load(project/'qa/audio/frozen-master-acceptance-v1.1.json');case('existing-frozen-master-exact-accepted',lambda:require(record))
bad=copy.deepcopy(record);bad['productionUseAllowed']=False;case('old-contradictory-freeze-rejected',lambda:require(bad),True)
bad=copy.deepcopy(record);bad['masterSha256']='0'*64;case('wrong-frozen-master-rejected',lambda:require(bad),True)
bad=copy.deepcopy(record);bad.update(listeningRequired=True,normalSpeedListeningPassed=False);case('explicit-required-unperformed-listening-rejected',lambda:require(bad),True)
# Local acceptance without hearing; fixture report is integrity-only, not actual audio QA.
f=write(work/'technical-fixture.json',{'passed':True,'masterSha256':record['masterSha256']});new={**record,'schemaVersion':2,'contract':'frozen-audio-v2','localTechnicalReview':{'file':str(f),'sha256':sha(f)},'listeningRequired':False,'normalSpeedListeningPassed':False,'knownUnresolvedDefects':[]};case('optional-unperformed-listening-not-default-blocker',lambda:require(new));bad=copy.deepcopy(new);bad['knownUnresolvedDefects']=['known damaged syllable'];case('known-defect-remains-blocker',lambda:require(bad),True)
from original_protection import require as protection
old=load(project/'source/S01T06-registration-input.json');old.update(nativeObservationV2=True,protectedOriginalControls=[{'name':'independent-nose','point':[499,530],'radiusPixels':3}],output=str(work/'must-not-render'))
case('actual-old-nose-mask-rejected',lambda:protection(old),True)
new=load(project/'source/S01T06-registration-input-r3.json');new.update(nativeObservationV2=True,protectedOriginalControls=old['protectedOriginalControls']);case('actual-corrected-original-nose-mask-accepted',lambda:protection(new))
cf=write(work/'rejected-register.json',old);q=subprocess.run([sys.executable,str(runtime/'register_scene_features.py'),str(cf)],capture_output=True,text=True);assert q.returncode and 'protection lost' in q.stderr and not (work/'must-not-render').exists();rows.append({'case':'actual-registration-entry-rejects-before-raster-write','passed':True})
from prepare_original_observation import prepare
obs=load(project/'source/S01T08-registration-input-r2.json');obs['protectedOriginalControls']=[{'name':'nose','point':[525,550],'radiusPixels':1}];of=write(work/'observation-input.json',obs);case('native-point-preview-record-and-prepared-config',lambda:prepare(of,work/'native-observation'));prepared=load(work/'native-observation/prepared-registration-input.json');assert prepared['nativeObservationV2'] and prepared['matchingStrategyRequired'];assert load(work/'native-observation/observation-preview.json')['semanticReview'].startswith('pending')
from required_reads import required
state={'activePhase':'animation','detailedRules':[]};initial=required(state,skill);state['detailedRules']=[{**r,'readAt':'2026-11-20T00:00:00+08:00'} for r in initial];assert not required(state,skill);state['detailedRules'][0]['sha256']='0'*64;assert len(required(state,skill))==1;rows.append({'case':'sha-cache-only-returns-unread-or-changed-current-rules','passed':True})
# Real cover compile, same immutable scene sources; no ImageGen request is made.
req=load(project/'source/covers/portrait-request.json');req.pop('spatialMasters');req.pop('identityReview');req.update(firstFrameBank={'file':str(project/'notes/first-frame-bank.json'),'sha256':sha(project/'notes/first-frame-bank.json')},productionPlan={'file':str(project/'source/scene-production-plan-r6.json'),'sha256':sha(project/'source/scene-production-plan-r6.json')});request=write(work/'native-cover-request.json',req)
def cover(req,label,good):
 f=write(work/(label+'.json'),req);out=work/(label+'-compiled.json');z=subprocess.run(['node',str(skill/'scripts/compile-generation-request.mjs'),'--input',str(f),'--output',str(out)],capture_output=True,text=True);assert (z.returncode==0)==good,(label,z.stderr);assert good or not out.exists();rows.append({'case':label,'passed':True})
cover(req,'v5-bank-native-cover-positive',True);bad=copy.deepcopy(req);bad['actualImageInputs'].append(req['actualImageInputs'][0]);cover(bad,'extra-cover-reference-rejected',False);bad=copy.deepcopy(req);bad['firstFrameBank']['sha256']='0'*64;cover(bad,'stale-bank-rejected',False)
# Production ordering uses a local command sentinel, never a movie render.
from production_preflight import execute
manifest={'projectRoot':str(project),'ruleLedger':'notes/rule-execution-video.json','shotManifest':'notes/shot-images.json','timeline':'source/video-timeline.json','facialContract':'source/facial-performance-contract-full-v1.0.json','dialoguePlan':'source/full-film-clock-plan-v1.0.json','frozenAudioReview':'qa/audio/frozen-master-acceptance-v1.1.json','dialogueScope':'film','exposesOccludedBackground':False,'hasCaptions':False,'localRuntime':str(runtime),'renderCommand':[sys.executable,'-c',"from pathlib import Path;Path("+repr(str(work/'render-sentinel'))+").write_text('ran')"]}
mp=write(work/'production-negative.json',manifest);case('stale-ledger-prevents-render-command',lambda:execute(mp,work/'production-negative-report.json'),True);assert not (work/'render-sentinel').exists()
# A metadata-only fixture ledger permits testing command order; it grants no artifact QA.
registry=load(skill/'rules/registry.json');scopes=['render'];needed={r['id'] for r in registry['rules'] if (r['scopes']==['all'] or any(s in r['scopes'] for s in scopes)) and r.get('when')!='exposesOccludedBackground'}
for _ in range(10):
 for r in registry['rules']:
  if r['id'] in needed:needed.update(r.get('requires',[]))
ledger={'schemaVersion':1,'skill':registry['skill'],'skillVersion':registry['version'],'registrySha256':sha(skill/'rules/registry.json'),'scope':scopes,'context':{'exposesOccludedBackground':False},'rules':[{'id':r['id'],'ruleSha256':sha(skill/r['file']),'readAt':'2026-11-20T00:00:00+08:00','applicableRequirements':'Fixture input-gate order only; no visual/audio approval'} for r in registry['rules'] if r['id'] in needed]};lf=write(work/'fixture-ledger.json',ledger);manifest['ruleLedger']=str(lf);mp=write(work/'production-positive.json',manifest);case('all-real-input-checks-before-local-sentinel',lambda:execute(mp,work/'production-positive-report.json'));assert (work/'render-sentinel').read_text()=='ran';r=load(work/'production-positive-report.json');assert r['renderInvoked'] and all(x['returnCode']==0 for x in r['checks']);assert len(r['checks'])>=6
Path(a.report).write_text(json.dumps({'passed':True,'cases':rows,'limits':'Local behavior and integrity regressions, including actual project failure inputs. No uploads, installs, hearing or complete-video QA performed.'},ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':True,'cases':len(rows)}))
