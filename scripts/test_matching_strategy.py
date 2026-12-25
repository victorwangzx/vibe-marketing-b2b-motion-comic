"""Exercise the real registration entry with independent existing source evidence.
Does not approve its scene, source points, visual fit or performance.
"""
import argparse,copy,hashlib,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--registrar',type=Path,required=True);p.add_argument('--workdir',type=Path,required=True);a=p.parse_args();a.workdir.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def binding(p):return {'file':str(p.resolve()),'sha256':sha(p)}
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
c=json.loads(a.config.read_text());g=json.loads(Path(c['originalReferenceGuide']['file']).read_text());g['matchingStrategy']={'schema':'homologous-native-two-point-v1','coordinateFrame':'original-native-pixel-centers','sizeBasis':'homologous-anchor-distance','angleBasis':'homologous-anchor-vector','mouthPair':['L','R'],'eyePair':['leftOuter','rightOuter']};c['matchingStrategyRequired']=True
cases=[]
for name in ['positive','bbox-size','crop-local-coordinates','missing-independent-seam']:
 cfg=copy.deepcopy(c);guide=copy.deepcopy(g)
 if name=='bbox-size':guide['matchingStrategy']['sizeBasis']='alpha-bbox'
 if name=='crop-local-coordinates':guide['matchingStrategy']['coordinateFrame']='inspection-crop-local'
 if name=='missing-independent-seam':
  obs=json.loads(Path(guide['targetObservation']['file']).read_text());obs.pop('mouthSeamOrApertureCentre',None);of=a.workdir/(name+'-observation.json');write(of,obs);guide['targetObservation']=binding(of)
 gf=a.workdir/(name+'-guide.json');write(gf,guide);cfg['originalReferenceGuide']=binding(gf);dest=a.workdir/(name+'-output');cfg['output']=str(dest.resolve());cf=a.workdir/(name+'-input.json');write(cf,cfg);q=subprocess.run([sys.executable,str(a.registrar.resolve()),str(cf.resolve())],capture_output=True,text=True);(a.workdir/(name+'.log')).write_text(q.stdout+q.stderr)
 if name=='positive':passed=q.returncode==0 and (dest/'registration.json').is_file();reg=json.loads((dest/'registration.json').read_text()) if passed else {};passed=passed and reg.get('matchingStrategyRequired') is True and reg['consumerContract'].get('matchingStrategyRequired') is True
 else:passed=q.returncode!=0 and 'Matching strategy:' in q.stderr and not dest.exists()
 if name=='positive' and passed:
  sys.path.insert(0,str(Path(__file__).resolve().parent))
  from original_reference_guide_gate import check
  actual=check(reg);dropped=copy.deepcopy(reg['consumerContract']);dropped.pop('matchingStrategyRequired',None);negative=check(reg,dropped)
  passed=actual['passed'] and not negative['passed'] and 'Consumer dropped required matching strategy' in negative['errors']
 cases.append({'case':name,'passed':passed,'returnCode':q.returncode,'productionRasterWritten':dest.exists()});print(cases[-1],flush=True)
report={'passed':all(x['passed'] for x in cases),'cases':cases,'registrar':binding(a.registrar),'sourceConfig':binding(a.config),'scope':'Actual input protocol/entry rejection only. No new visual/C1 acceptance, no18-state inspection, source libraries unmodified.'};write(a.workdir/'verification.json',report);raise SystemExit(0 if report['passed'] else 1)
