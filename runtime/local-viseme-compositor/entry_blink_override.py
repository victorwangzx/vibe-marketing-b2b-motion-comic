"""Apply explicit user-requested entry blinks to a role-global audio plan.
Opt-in only. Phase duration always comes from the bound authoritative policy.
"""
import math,hashlib,json
from pathlib import Path

def apply_entry_blinks(result,config,policy):
 requirement=config.get('entryBlinkRequirement',{})
 if not requirement.get('enabled'):return result
 if not requirement.get('evidence'):raise ValueError('Entry-blink override requires actual user evidence')
 deadline=float(requirement['completeWithinSeconds']);fps=result['fps'];origin=result['timelineOriginSeconds'];origin_frame=result['timelineOriginFrame'];b=policy['blink'];center_offset=b['closingSeconds']+b['closedHoldSeconds']/2;after=b['nominalDurationSeconds']-center_offset;gap=b['intervalRangeSeconds'][0]
 halfup=lambda x:math.floor(x+.5);entries=[];adjustments=[]
 for shot in result['shots']:
  if not shot.get('visible',True):continue
  left=shot['startSeconds'];right=shot['endSeconds'];center=left+20/30 # semantic-neutral early placement, quantized globally below
  start=center-center_offset;end=center+after
  if start<left+b['cutAvoidSeconds'] or end>min(left+deadline,right):raise ValueError('Entry blink cannot fit shot/deadline with cut protection: '+shot['id'])
  entries.append((center,shot['id'],'user-required-entry'))
 scheduled=list(entries)
 for old in result['events']:
  center=old['centerAudioSeconds'];own=next(s for s in result['shots'] if s['id']==old['shotId']);candidate=max(center,max((t+gap for t,_,_ in scheduled if t<=center),default=center))
  if candidate+after>own['endSeconds']-b['headTailHoldSeconds']:
   adjustments.append({'event':old['id'],'action':'removed-to-avoid-dense-blinks-after-required-entry'});continue
  if any(abs(candidate-t)<gap-1e-6 for t,_,_ in scheduled):
   adjustments.append({'event':old['id'],'action':'removed-to-protect-required-entry-spacing'});continue
  if sum(abs(candidate-t)<b['rollingWindowSeconds'] for t,_,_ in scheduled)>=b['maxBlinksPerRollingWindow']:
   adjustments.append({'event':old['id'],'action':'removed-to-retain-rolling-count-budget'});continue
  scheduled.append((candidate,own['id'],'retained-or-retimed-existing'))
  if abs(candidate-center)>1e-6:adjustments.append({'event':old['id'],'action':'retimed','fromSeconds':center,'toSeconds':candidate})
 events=[]
 for i,(center,shot_id,reason) in enumerate(sorted(scheduled)):
  start=center-center_offset;end=start+b['nominalDurationSeconds'];bounds=[halfup(x*fps)+origin_frame for x in [start,start+b['closingSeconds'],start+b['closingSeconds']+b['closedHoldSeconds'],end]]
  events.append({'id':result['continuityGroup']+'-entry-aware-blink-'+str(i+1),'role':result['role'],'shotId':shot_id,'centerAudioSeconds':center,'centerGlobalSeconds':origin+center,'startGlobalSeconds':origin+start,'endGlobalSeconds':origin+end,'nominalDurationSeconds':b['nominalDurationSeconds'],'effectiveDurationSeconds':(bounds[3]-bounds[0])/fps,'phaseFrames':{'HALF-closing':[bounds[0],bounds[1]],'CLOSED':[bounds[1],bounds[2]],'HALF-opening':[bounds[2],bounds[3]]},'defaultOutsideEvent':'OPEN','reason':reason})
 result['originalDefaultTargetVisibleCount']=result['targetVisibleCount'];result['targetVisibleCount']=len(events);result['plannedVisibleCount']=len(events);result['events']=events;result['entryBlinkRequirement']=requirement;result['entryBlinkAdjustments']=adjustments;result['entryBlinkChecks']=[];result['status']='planned'
 for shot in result['shots']:
  shot['blinkEventIds']=[e['id'] for e in events if e['shotId']==shot['id']]
  if not shot.get('visible',True):continue
  early=[e for e in events if e['shotId']==shot['id'] and e['reason']=='user-required-entry'];assert len(early)==1
  actual_end=max(v[1] for v in early[0]['phaseFrames'].values())/fps-origin
  assert actual_end-shot['startSeconds']<=deadline+1e-6
  result['entryBlinkChecks'].append({'shot':shot['id'],'completedAfterEntrySeconds':actual_end-shot['startSeconds'],'deadlineSeconds':deadline,'phaseFrames':early[0]['phaseFrames']})
 result['lastBlinkGlobalSeconds']=events[-1]['centerGlobalSeconds'] if events else result.get('previousBlinkGlobalSeconds');result['lastTwoBlinkGlobalSeconds']=[e['centerGlobalSeconds'] for e in events][-2:];result['entryOverrideToolSha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 return result
