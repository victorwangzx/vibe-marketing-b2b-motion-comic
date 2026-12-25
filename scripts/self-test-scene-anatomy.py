"""Synthetic protocol tests only: no anatomy, visual quality or approval claim."""
import argparse,copy,hashlib,importlib.util,json,struct,tempfile,zlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--workdir',type=Path,required=True);a=p.parse_args();a.workdir.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('anatomy_guard',Path(__file__).with_name('validate-scene-anatomy.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
results=[]
with tempfile.TemporaryDirectory(dir=a.workdir) as tmp:
 root=Path(tmp).resolve()
 def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
 raw=(b'\0'+bytes([220,180,150,255])*256)*256;png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',256,256,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'');scene=root/'synthetic.png';scene.write_bytes(png)
 sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
 rec=lambda f:{'file':str(f),'sha256':sha(f)}
 mother=root/'mother.json';mother.write_text(json.dumps({'views':{'front':{'ratios':{'mouthToFaceWidth':.5,'noseToMouthOverFaceWidth':1/6,'mouthToChinOverFaceWidth':.5,'mouthToChinOverNoseToChin':.75},'mouthAngleDegrees':0,'headRollDegrees':0}}}));geom=root/'geometry.json';geom.write_text(json.dumps({'sourceFaceProportions':str(mother)}));registration=root/'registration.json';reg={'role':'fixture','view':'front','scene':str(scene),'sourceSceneSha256':sha(scene),'bareSha256':sha(scene),'targetMouthCorners':[[100,140],[160,140]]};registration.write_text(json.dumps(reg))
 scene_values={'mouthToFaceWidth':.5,'noseToMouthOverFaceWidth':1/6,'mouthToChinOverFaceWidth':.5,'mouthToChinOverNoseToChin':.75,'mouthAngleVsHead':0}
 review={'status':'reviewed','basis':'original-scene-landmarks','originalScene':rec(scene),'motherProportions':rec(mother),'annotatedOriginal':rec(scene),'nativeMotherSceneComparison':rec(scene),'bareFace':{**rec(scene),'originalLipShadowRemoved':True},'mouthAnchorBasis':'visible-original-lip-corners','uncertaintyPixels':2,'landmarks':{'mouthLeft':[100,140],'mouthRight':[160,140],'noseBase':[130,120],'chinTip':[130,200],'faceWidthLeft':[70,140],'faceWidthRight':[190,140],'headAxisEyeCenters':[[100,100],[160,100]]},'independentComparison':{k:{'scene':v,'mother':v,'status':'reviewed','assessment':'synthetic arithmetic fixture only'} for k,v in scene_values.items()},'stateReviews':{k:{**rec(scene),'status':'reviewed','findings':'synthetic interface fixture, not a visual review'} for k in ['REST','MBP','AH','EE','O','U']},'reviewer':'synthetic-test','method':'protocol fixture, not human or model visual review'}
 fixed=root/'fixed-pixel-fixture.json';fixed.write_text(json.dumps({'passed':True,'cases':[{'source':str(scene),'result':str(scene),'region':r,'sourceSha256':sha(scene),'resultSha256':sha(scene),'pixelsUnchanged':True} for r in ['nose','chinTip','faceWidthLeft','faceWidthRight']]}));review['fixedAnatomyReport']=rec(fixed)
 base={'schemaVersion':1,'shots':[{'id':'fixture','role':'fixture','view':'front','scope':['mouth'],'registration':rec(registration),'mouth':{'geometry':str(geom),'targetCorners':{'left':[100,140],'right':[160,140]}},'anatomyReview':review}]}
 def test(name,data,want):
  f=root/(name+'.json');f.write_text(json.dumps(data));r=module.validate(f);assert r['passed']==want,(name,r);results.append({'case':name,'expected':want,'actual':r['passed'],'errors':r['errors']})
 test('complete-synthetic-protocol',base,True)
 d=copy.deepcopy(base);d['shots'][0]['mouth']['targetCorners']['left'][0]+=1;test('one-pixel-target-drift',d,False)
 d=copy.deepcopy(base);bad=copy.deepcopy(reg);bad['targetMouthCorners'][1][0]=170;f=root/'wrong-moustache-registration.json';f.write_text(json.dumps(bad));d['shots'][0]['registration']=rec(f);d['shots'][0]['mouth']['targetCorners']['right']=[170,140];test('moustache-edge-as-lip-corner',d,False)
 d=copy.deepcopy(base);d['shots'][0]['anatomyReview']['mouthAnchorBasis']='eye-baseline-estimate';test('eye-line-substitution',d,False)
 d=copy.deepcopy(base);d['shots'][0]['anatomyReview']['independentComparison']['mouthToFaceWidth']['scene']+=.1;test('invented-ratio',d,False)
 d=copy.deepcopy(base);d['shots'][0]['anatomyReview']['originalScene']['sha256']='0'*64;test('stale-scene',d,False)
 d=copy.deepcopy(base);del d['shots'][0]['anatomyReview']['stateReviews']['U'];test('cancelled-u-state-image-review-does-not-block',d,not json.loads((Path(__file__).resolve().parents[1]/'rules/feature-qa-policy.json').read_text())['preproduction']['requirePerShot18StateImages'])
 d=copy.deepcopy(base);d['shots'][0]['anatomyReview']['independentComparison']['mouthToFaceWidth']['mother']+=.1;test('wrong-mother-ratio',d,False)
report={'passed':True,'tests':results,'limits':'Synthetic schema/arithmetic/provenance checks only; does not prove that marked points are anatomically correct or that video looks natural.'};(a.workdir/'scene-anatomy-self-test.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':True,'tests':len(results),'report':str(a.workdir/'scene-anatomy-self-test.json')}))
