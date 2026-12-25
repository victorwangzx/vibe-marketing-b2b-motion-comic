"""Existing-rig source/real registration entry checks; never mutates library assets."""
from pathlib import Path
import argparse,copy,json,hashlib,os,subprocess,sys,tempfile
from feature_source_lineage import require,existing_eye_rig

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--project',required=True,type=Path);ap.add_argument('--register',required=True,type=Path);ap.add_argument('--report',required=True,type=Path);a=ap.parse_args();P=a.project.resolve();rows=[];H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
 def check(name,fn,want):
  try:r=fn();accepted=True;error=None
  except (OSError,ValueError,KeyError,TypeError) as e:r=None;accepted=False;error=str(e)
  rows.append({'case':name,'accepted':accepted,'passed':accepted==want,'error':error});assert accepted==want,(name,error)
  return r
 bad=json.loads((P/'source/S01T06-left-qualified-candidate.json').read_text());good=copy.deepcopy(bad);rig=existing_eye_rig(Path(good['eyeLibrary']));good['sourceEyeReferences']=rig['sourceReferences']
 check('actual old project guide source pair rejected by source consumer',lambda:require(bad),False)
 result=check('actual unchanged authoritative rig source consumption',lambda:require(good),True);assert result['existingEyeRig']['sourceReferences']==good['sourceEyeReferences']
 consumed={'role':good['role'],'view':good['view'],'scope':['mouth','eyes']}
 for group in result['sources']:
  kind=group['states'][0]['kind'];consumed[kind]={'states':{r['state']:{'file':r['file'],'sha256':r['sha256']} for r in group['states']}}
 geo=Path(result['resolvedLibrary'])/'mouth/geometry.json';consumed['mouth'].update(geometry=str(geo),geometrySha256=H(geo));consumed['eyes']['sourceReferences']={'left':rig['sourceReferences'][0],'right':rig['sourceReferences'][1]}
 check('actual correct rig consumed contract',lambda:require(good,consumed),True)
 wrong=copy.deepcopy(consumed);wrong['eyes']['sourceReferences']['left']=bad['sourceEyeReferences'][0];check('consumer cannot drift rig after correct registration',lambda:require(good,wrong),False)
 # Read differing existing interfaces, without interpreting labels as new points.
 for name,directory in [('Chen front source-anchor interface',Path(good['library']).parent/'front/eyes'),('Guo front legacy index interface',Path(good['library']).parents[2]/'guo-teacher/facial-features/front/eyes')]:
  r=check(name,lambda directory=directory:existing_eye_rig(directory),True);rows[-1]['readRig']=r
 with tempfile.TemporaryDirectory(prefix='eye-rig-consumer-') as td:
  T=Path(td);c=copy.deepcopy(bad);c.pop('productionUseAllowed',None);c['status']='isolated-entry-regression-only';c['output']=str(T/'no-output');f=T/'input.json';f.write_text(json.dumps(c));env=os.environ.copy();env['PYTHONPATH']=str(Path(__file__).parent)+os.pathsep+str(a.register.resolve().parent)+os.pathsep+env.get('PYTHONPATH','')
  r=subprocess.run([sys.executable,str(a.register.resolve()),str(f)],env=env,capture_output=True,text=True);passed=r.returncode!=0 and 'differ from existing library rig' in r.stderr and not (T/'no-output').exists();rows.append({'case':'actual register CLI rejects old rig override before PNG/directory creation','passed':passed,'exitCode':r.returncode,'rejection':r.stderr.strip(),'pngCount':len(list(T.rglob('*.png')))});assert passed,r.stderr
  # Source-correct new image remains subject to all genuine downstream gates.
  c['sourceEyeReferences']=rig['sourceReferences'];c['scene']=str(P/'assets/candidates/S01T06-v3.8-original-mother-review.png');f.write_text(json.dumps(c));r=subprocess.run([sys.executable,str(a.register.resolve()),str(f)],env=env,capture_output=True,text=True)
  assert r.returncode!=0 and not (T/'no-output').exists(),r.stdout
  rows.append({'case':'new candidate correct source stops at genuine downstream prerequisite','passed':True,'exitCode':r.returncode,'actualUnresolvedGate':r.stderr.strip(),'pngCount':len(list(T.rglob('*.png'))),'scope':'Not a registration success or C0; no gate was bypassed.'})
 report={'passed':all(r['passed'] for r in rows),'rows':rows,'moduleSha256':H(Path(__file__).with_name('feature_source_lineage.py')),'scope':'Existing-source/rig consumption and before-write rejection only; no new image fit, cleanup, C0/C1 approval or library mutation'};a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'cases':len(rows)}))
if __name__=='__main__':main()
