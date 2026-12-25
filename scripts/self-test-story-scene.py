"""Synthetic outcome-record regression; never certifies the fixture's visual quality."""
from pathlib import Path
import argparse,sys,json,hashlib,copy,tempfile,shutil
p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--workdir',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.runtime.resolve()))
from layout_contract import require_scene
from first_frame_bank_gate import require_for_scene
r=a.workdir.resolve();r.mkdir(parents=True,exist_ok=True);(r/'source').mkdir(exist_ok=True);(r/'notes').mkdir(exist_ok=True);(r/'assets').mkdir(exist_ok=True)
def write(n,x):
 f=r/n;f.write_text(json.dumps(x));return f
def bind(f):return {'file':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
plan=write('plan.json',{'workflowProfile':'news-story-v5','shots':[{'id':'S01T01','speaker':'speaker','faceView':'front','visibleRoles':['speaker']}]})
scene=r/'assets/S01T01.png';scene.write_bytes(b'synthetic image binding, not an artwork claim')
good={'status':'reviewed','imageSha256':bind(scene)['sha256'],'reviewer':'synthetic-fixture','unresolved':[],'productionPlanSha256':bind(plan)['sha256'],'observedRoles':{'speaker':{'faceView':'front','mouthAndEyesReadable':True}},'checks':{k:{'passed':True,'findings':'Synthetic record consumption only'} for k in ['identity','spatialContinuity','contacts','framing']}}
checks=[]
def test(name,change=None,expected=True):
 review=copy.deepcopy(good)
 if change:change(review)
 rf=write('review.json',review);write('source/scene-layout-lock.json',{'basis':'story-scene-continuity-v5','productionPlan':bind(plan),'sceneReviews':{'S01T01':bind(rf)}})
 try:require_scene(r,'S01T01',scene);actual=True
 except ValueError:actual=False
 assert actual==expected,name
 checks.append(name)
test('actual-layout-consumer-v5')
test('actual-profile-not-allowed',lambda x:x['observedRoles']['speaker'].update(faceView='profile'),False)
test('occluded-speaker-rejected',lambda x:x['observedRoles']['speaker'].update(mouthAndEyesReadable=False),False)
test('failed-contact-rejected',lambda x:x['checks']['contacts'].update(passed=False),False)
test('stale-image-review-rejected',lambda x:x.update(imageSha256='0'*64),False)
workflow=write('production-workflow.json',{'fixture':'actual workflow binding only'})
design=write('design.json',{'fixture':True});dl=write('notes/design-lock.json',{'designFile':'../design.json','designSha256':bind(design)['sha256'],'shotIds':['S01T01']})
fr=write('frame-review.json',{'status':'first-frame-reviewed','imageSha256':bind(scene)['sha256'],'shotId':'S01T01','reviewer':'fixture','findings':'Synthetic binding only','unresolved':[]})
bank={'schemaVersion':2,'workflowProfile':'news-story-v5','requireAllFramesBeforeFacialWork':True,'productionWorkflow':bind(workflow),'sequence':['isometric-plan','first-speaker-hero','all-shot-images','mouth-eyes'],'designLock':bind(dl),'status':'all-first-frames-reviewed','shots':[{'id':'S01T01','status':'reviewed','image':bind(scene),'review':bind(fr)}]}
bankroot=Path(tempfile.mkdtemp(prefix='comic-v5-bank-'));(bankroot/'notes').mkdir();newscene=bankroot/'S01T01.png';shutil.copyfile(scene,newscene);bank['shots'][0]['image']=bind(newscene);dl=write('notes/design-lock.json',{'designFile':str(design),'designSha256':bind(design)['sha256'],'shotIds':['S01T01']});bank['designLock']=bind(dl);bankfile=bankroot/'notes/first-frame-bank.json';bankfile.write_text(json.dumps(bank));scene=newscene;assert require_for_scene({'scene':str(scene)})['shotCount']==1;checks.append('v5-bank-does-not-invent-user-approval')
bank['shots'][0]['status']='pending';bankfile.write_text(json.dumps(bank))
try:require_for_scene({'scene':str(scene)});raise AssertionError('Pending bank accepted')
except ValueError:checks.append('pending-image-bank-blocks-facial-work')
shutil.rmtree(bankroot)
report={'passed':True,'checks':checks,'scope':'Synthetic actual-consumer and record-binding tests only; no artwork or film QA claim.'};write('test-report.json',report);print(json.dumps(report))
