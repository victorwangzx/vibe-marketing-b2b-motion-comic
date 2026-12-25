"""Bound current anatomy contract negatives; no source/measurement changes."""
from pathlib import Path
import argparse,copy,json,tempfile,subprocess,sys
from mother_view_baseline import resolve

def main():
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();base=a.contract.resolve().parent;data=json.loads(a.contract.read_text());shot=data['shots'][0];review=shot['anatomyReview'];g=Path(shot['mouth']['geometry']);m=Path(review['motherProportions']['file']);rows=[]
 def check(name,fn,want):
  try:r=fn();accepted=True;error=None
  except (OSError,KeyError,TypeError,ValueError) as ex:r=None;accepted=False;error=str(ex)
  rows.append({'case':name,'accepted':accepted,'passed':accepted==want,'error':error});assert accepted==want,(name,error)
  return r
 mv,trace=check('actual existing approved mirror lineage',lambda:resolve(shot,review,g,m),True)
 assert mv['mouthAngleDegrees']-mv['headRollDegrees']==1.3875000000000002 or abs(mv['mouthAngleDegrees']-mv['headRollDegrees']-1.3875)<1e-9
 assert mv['mouthLateralOffsetFromNosePx']==7.8485
 for name in ['missing derivation','wrong usage SHA','wrong source geometry SHA','missing user mirror evidence','wrong source view','wrong derived view','wrong role']:
  s=copy.deepcopy(shot);r=copy.deepcopy(review)
  if name=='missing derivation':r.pop('motherViewDerivation')
  if name=='wrong usage SHA':r['motherViewDerivation']['usageEvidence']['sha256']='0'*64
  if name=='wrong source geometry SHA':r['motherViewDerivation']['actualSourceGeometry']['sha256']='0'*64
  if name=='missing user mirror evidence':r['motherViewDerivation'].pop('userEvidence')
  if name=='wrong source view':r['motherViewSourceKey']='front'
  if name=='wrong derived view':r['motherViewOrientationVariant']='three-quarter'
  if name=='wrong role':s['role']='different-role'
  check(name,lambda s=s,r=r:resolve(s,r,g,m),False)
 for view in ['front','three-quarter']:
  s=copy.deepcopy(shot);s['view']=view;mv,trace=check('unchanged ordinary '+view+' lookup',lambda s=s:resolve(s,{},g,m),True);assert trace['basis']=='direct-existing-view'
 with tempfile.TemporaryDirectory(prefix='mother-view-contract-negatives-') as td:
  for name in ['actual anatomy rejects wrong mirrored angle sign','actual anatomy rejects missing user lineage']:
   d=copy.deepcopy(data);r=d['shots'][0]['anatomyReview']
   if name.endswith('sign'):r['independentComparison']['mouthAngleVsHead']['mother']=-1.3875
   else:r['motherViewDerivation'].pop('userEvidence')
   f=Path(td)/'contract.json';f.write_text(json.dumps(d));out=Path(td)/'report.json';run=subprocess.run([sys.executable,str(Path(__file__).with_name('validate-scene-anatomy.py')),'--contract',str(f),'--report',str(out)],capture_output=True,text=True);audit=json.loads(out.read_text());ok=run.returncode!=0 and audit['passed'] is False;rows.append({'case':name,'passed':ok,'errors':audit['errors']});assert ok
 report={'passed':all(r['passed'] for r in rows),'rows':rows,'scope':'Actual traced-view lookup and anatomy-consumer negative checks only; no source images, geometry, measurements or review labels edited'};a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'cases':len(rows)}))
if __name__=='__main__':main()
