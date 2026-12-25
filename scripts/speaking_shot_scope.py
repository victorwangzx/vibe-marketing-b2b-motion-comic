"""Planning owns visible-speaker scope. Timeline/QA may verify, never silently redefine it."""
from pathlib import Path
import hashlib,json,argparse

def visible_speaker(shot):
 speaker=shot.get('speaker')
 flag=shot.get('visibleSpeaker')
 if flag is not None:
  if not isinstance(flag,bool):raise ValueError('visibleSpeaker must be boolean: '+shot['id'])
  if flag and not speaker:raise ValueError('Visible speaking shot needs speaker: '+shot['id'])
  if flag and 'visibleRoles' in shot and speaker not in shot['visibleRoles']:raise ValueError('Visible speaker absent from visibleRoles: '+shot['id'])
  return flag
 return bool(speaker) and ('visibleRoles' not in shot or speaker in shot['visibleRoles'])

def character_shots(shots):
 ids=[s['id'] for s in shots]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate physical shot IDs')
 return [s for s in shots if visible_speaker(s)]

def compile_scope(plan_file):
 p=Path(plan_file).resolve();plan=json.loads(p.read_text());shots=plan['shots'];character_shots(shots)
 for s in shots:
  if s.get('speaker') and 'visibleSpeaker' not in s and 'visibleRoles' not in s:raise ValueError('Planning must explicitly identify visible speaker or visibleRoles: '+s['id'])
 rows=[{'id':s['id'],'speaker':s.get('speaker'),'visibleSpeaker':visible_speaker(s)} for s in shots]
 return {'schema':'planned-visible-speakers-v1','planningSource':{'file':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()},'shots':rows,'characterShotIds':[r['id'] for r in rows if r['visibleSpeaker']],'characterShotCount':sum(r['visibleSpeaker'] for r in rows),'framesPerCharacterShot':1,'scope':'Frozen planning result; not visual acceptance.'}

def require_scope(scope,timeline):
 if scope.get('schema')!='planned-visible-speakers-v1':raise ValueError('Wrong planning scope schema')
 rebuilt=compile_scope(scope['planningSource']['file'])
 if rebuilt!=scope:raise ValueError('Planning source/scope changed; reconcile planning before production')
 rows=timeline['shots'] if isinstance(timeline,dict) else timeline
 selected=character_shots(rows)
 planned={s['id']:s for s in scope['shots']}
 if set(planned)!={s['id'] for s in rows}:raise ValueError('Timeline differs from planned physical shot set')
 for s in rows:
  p=planned[s['id']]
  if p['speaker']!=s.get('speaker') or p['visibleSpeaker']!=visible_speaker(s):raise ValueError('Timeline changes planned visible speaker: '+s['id'])
 if {s['id'] for s in selected}!=set(scope['characterShotIds']):raise ValueError('Timeline changes planned inspection scope')
 return selected

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--output',required=True);a=p.parse_args();Path(a.output).write_text(json.dumps(compile_scope(a.plan),ensure_ascii=False,indent=2)+'\n')
