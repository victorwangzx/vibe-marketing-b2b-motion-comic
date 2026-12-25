"""Authoritative low-cost feature QA scope. No image I/O or network."""
import json,secrets
from speaking_shot_scope import character_shots,require_scope
from pathlib import Path
POLICY=Path(__file__).resolve().parents[1]/'rules/feature-qa-policy.json'
def validate(plan,shots,planned_scope=None):
 shots=require_scope(planned_scope,shots) if planned_scope is not None else character_shots(shots)
 policy=json.loads(POLICY.read_text());errors=[]
 if plan.get('stage')!='post-feature-film':errors.append('Wrong QA stage')
 if plan.get('exhaustiveFrameQa') is not False:errors.append('Exhaustive film-frame QA is disabled')
 if plan.get('perShot18StateInspection') is not False:errors.append('Per-shot18-state inspection is cancelled')
 samples=plan.get('samples',[])
 if len(samples)!=len(shots):errors.append('Exactly one sample per physical shot required')
 for shot in shots:
  rows=[s for s in samples if s.get('shotId')==shot['id']]
  if len(rows)!=1:errors.append(shot['id']+': expected exactly one persisted random sample');continue
  frame=rows[0].get('frame')
  if not isinstance(frame,int) or not shot['startFrame']<=frame<shot['endFrame']:errors.append(shot['id']+': sample outside actual shot')
 if {s.get('shotId') for s in samples}!={s['id'] for s in shots}:errors.append('Sample shot set differs')
 if policy['postFeatureFilm']['framesPerShot']!=1:errors.append('Authoritative policy differs')
 return errors

def make_plan(shots,planned_scope=None):
 shots=require_scope(planned_scope,shots) if planned_scope is not None else character_shots(shots)
 return {'stage':'post-feature-film','selection':'uniform-random-once-persisted','exhaustiveFrameQa':False,'perShot18StateInspection':False,
         'samples':[{'shotId':s['id'],'frame':secrets.randbelow(s['endFrame']-s['startFrame'])+s['startFrame']} for s in shots]}

def require(plan,shots,planned_scope=None):
 errors=validate(plan,shots,planned_scope)
 if errors:raise ValueError('; '.join(errors))
 return plan
