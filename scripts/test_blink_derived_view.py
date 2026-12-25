"""Actual performance CLI negatives for physical view versus approved orientation."""
from pathlib import Path
import argparse,copy,hashlib,json,os,subprocess,sys,tempfile

def main():
 p=argparse.ArgumentParser();p.add_argument('--contract',required=True,type=Path);p.add_argument('--report',required=True,type=Path);a=p.parse_args();original=json.loads(a.contract.read_text());shot=original['shots'][0];planfile=Path(shot['eyes']['blink']['plan']);plan=json.loads(planfile.read_text());H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();before=H(planfile);rows=[];env=os.environ.copy();env['COMIC_PYTHON']=sys.executable
 with tempfile.TemporaryDirectory(prefix='blink-derived-view-') as tmp:
  T=Path(tmp)
  for name in ['actual approved derived physical view','wrong plan shot ID','wrong plan role','front plan for quarter','missing lineage','mismatched lineage SHA','impossible planner orientation enum']:
   data=copy.deepcopy(original);s=data['shots'][0];b=copy.deepcopy(plan)
   if name=='wrong plan shot ID':b['shots'][0]['id']='S01T99'
   if name=='wrong plan role':b['role']='victor'
   if name=='front plan for quarter':b['shots'][0]['view']='front'
   if name=='missing lineage':s['anatomyReview'].pop('motherViewDerivation')
   if name=='mismatched lineage SHA':s['anatomyReview']['motherViewDerivation']['usageEvidence']['sha256']='0'*64
   if name=='impossible planner orientation enum':b['shots'][0]['view']='three-quarter-left'
   if name in ['wrong plan shot ID','wrong plan role','front plan for quarter','impossible planner orientation enum']:
    f=T/'plan.json';f.write_text(json.dumps(b));s['eyes']['blink']['plan']=str(f);s['eyes']['blink']['sha256']=H(f)
   f=T/'contract.json';f.write_text(json.dumps(data));out=T/'gate.json';r=subprocess.run(['node',str(Path(__file__).with_name('validate-facial-library-contract.mjs')),'--contract',str(f),'--report',str(out)],env=env,capture_output=True,text=True);audit=json.loads(out.read_text());want=name=='actual approved derived physical view';ok=audit['passed']==want and (r.returncode==0)==want;rows.append({'case':name,'passed':ok,'accepted':audit['passed'],'errors':audit['errors']});assert ok,(name,audit['errors'])
 assert H(planfile)==before
 report={'passed':all(x['passed'] for x in rows),'rows':rows,'actualPlan':{'file':str(planfile),'sha256':before,'unchanged':True},'scope':'Actual blink/performance input gate only; no event/audio/library/registration changes and no C1 render or normal-speed qualification'};a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'cases':len(rows)}))
if __name__=='__main__':main()
