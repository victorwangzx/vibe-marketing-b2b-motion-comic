"""Prevent a scoped repair from losing already specified user breath groups."""
from pathlib import Path
import json

def require_boundary_lock(plan,plan_path=None):
 if not plan.get('userBoundaryLockRequired'):return
 name=plan.get('userBoundaryLock')
 if not name:raise ValueError('Required user breath-boundary lock is missing')
 file=Path(name)
 if not file.is_absolute():
  if plan_path is None:raise ValueError('Boundary lock must be absolute without plan path')
  file=Path(plan_path).parent/file
 locked=json.loads(file.read_text());turns={t['id']:t for t in plan['turns']}
 for row in locked['turns']:
  if row['id'] not in turns:continue
  if not row.get('evidence'):raise ValueError('Boundary lock has no user evidence')
  turn=turns[row['id']];text=turn['voiceoverText'];actual={b['afterChar']:b for b in turn['boundaries']};controls={b['afterChar'] for b in turn.get('prosodyBoundaries',[])}
  for boundary in row['boundaries']:
   pos=boundary['afterChar'];left,right=boundary['leftText'],boundary['rightText']
   if text[pos-len(left):pos]!=left or text[pos:pos+len(right)]!=right:raise ValueError('Locked boundary context moved: '+row['id'])
   if pos not in actual or actual[pos]['type']!=boundary['type']:raise ValueError('Required user boundary lost from plan: '+str(pos))
   if pos not in turn.get('userRequiredBoundaries',[]):raise ValueError('Required boundary export gate removed: '+str(pos))
   if plan.get('synthesisMode','').startswith('one-continuous-turn') and pos not in controls:raise ValueError('Required boundary not consumed by current synthesis: '+str(pos))
  if not set(row.get('protectedTerms',[])).issubset(turn['protectedTerms']):raise ValueError('Protected user phrase removed')
