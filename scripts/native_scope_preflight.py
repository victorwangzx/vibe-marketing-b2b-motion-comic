"""Check planned visible-speaker coverage before expensive asset gates or rendering."""
import json,argparse
from pathlib import Path
from speaking_shot_scope import require_scope,character_shots

def require(contract,timeline,scope=None):
 shots=require_scope(scope,timeline) if scope is not None else character_shots(timeline['shots'])
 rows=contract['rows'];ids=[r['id'] for r in rows]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate native registration IDs')
 if set(ids)!={s['id'] for s in shots}:raise ValueError('Native registrations must cover exactly planned visible-speaking shots')
 lookup={s['id']:s for s in shots}
 for r in rows:
  s=lookup[r['id']]
  if r['role']!=s['speaker']:raise ValueError('Registration speaker mismatch: '+r['id'])
  if scope is not None:
   for field in ['mouthObservation','mouthOriginalDrawingCleanup','originalEyeDrawingCleanup']:
    if not r.get(field):raise ValueError('Missing independently measured '+field+': '+r['id'])
  if r['eyes'].get('mode')!='paired-similarity' or 'matrices' in r['eyes']:raise ValueError('Independent-eye method forbidden')
  for name,required in [('eyes',{'OPEN','HALF','CLOSED'}),('mouth',{'REST','MBP','AH','EE','O','U'})]:
   g=r[name];source=set(g['sourceStates']);native=set(g['nativeLayers'])
   if not required<=source or source!=native:raise ValueError('Missing/unmatched actual '+name+' state layers: '+r['id'])
 return {'passed':True,'characterShots':len(shots),'shotIds':[s['id'] for s in shots],'planningScopeChecked':scope is not None,'scope':'Planning/native structure only; actual pixels, source authentication and final appearance checked separately.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',required=True);p.add_argument('--timeline',required=True);p.add_argument('--planned-scope');p.add_argument('--sample-plan');a=p.parse_args();R=lambda f:json.loads(Path(f).read_text());result=require(R(a.contract),R(a.timeline),R(a.planned_scope) if a.planned_scope else None)
 if a.planned_scope:
  if not a.sample_plan:raise ValueError('Frozen sample plan required for planned speaking shots')
  from feature_qa_policy import require as require_samples
  require_samples(R(a.sample_plan),R(a.timeline)['shots'],R(a.planned_scope))
 print(json.dumps(result))
