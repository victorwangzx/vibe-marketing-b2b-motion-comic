#!/usr/bin/env python3
"""Exercise context frequency, continuous clocks, rolling counts and entry failure."""
from pathlib import Path
import argparse,json,importlib.util,subprocess
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);root=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('planner',root/'scripts/plan-character-blinks.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);policy=root/'rules/facial-performance-defaults.json';rows=[]
def cfg(seconds,**kw):return dict(role='numeric-fixture-role',continuityGroup='fixture',fps=30,allowSyntheticDuration=True,durationSeconds=seconds,timelineOriginSeconds=10,seed='research-regression',**kw)
def check(c):
 plan=m.plan(c,policy);assert plan==m.plan(c,policy);assert plan['status']=='planned',plan['status'];b=plan['effectiveBlinkPolicy'];centers=[e['centerGlobalSeconds'] for e in plan['events']];history=c.get('previousBlinksGlobalSeconds',[])+centers
 for x,y in zip(history,history[1:]):assert y-x>=b['intervalRangeSeconds'][0]-1e-6
 k=b['maxBlinksPerRollingWindow'];assert all(history[i]-history[i-k]>=b['rollingWindowSeconds']-1e-6 for i in range(k,len(history)))
 for e in plan['events']:
  assert abs(e['effectiveDurationSeconds']-.39)<=1/30+.001
  begin=e['startGlobalSeconds']-10;end=e['endGlobalSeconds']-10;assert all(not(begin<cut+b['cutAvoidSeconds'] and end>cut-b['cutAvoidSeconds']) for cut in plan['cutSeconds'])
 assert all(x['met'] for x in plan['listenerEntryChecks'])
 return plan
for duration in [3,5,8,10,15,20,30,60]:
 c=cfg(duration)
 if duration>=10:c['shots']=[dict(id='A',startSeconds=0,endSeconds=duration/2,view='three-quarter',activity='speaking'),dict(id='B',startSeconds=duration/2,endSeconds=duration,view='front',activity='speaking')]
 plan=check(c);(a.output/f'plan-{duration}s.json').write_text(json.dumps(plan,indent=2));rows.append(dict(seconds=duration,count=len(plan['events'])))
assert next(x['count'] for x in rows if x['seconds']==10)>=3,'Old sparse2/10s regression'
activityCounts={'unified':len(check(cfg(30))['events'])}
entry=check(cfg(8,facialAnimationScope='all-visible-explicit',facialAnimationScopeEvidence='numeric optional-listener fixture, not production approval',shots=[dict(id='listener',startSeconds=0,endSeconds=8,view='front',activity='listening')]));assert entry['events'][0]['startGlobalSeconds']-10<=1
bad=m.plan(cfg(3,facialAnimationScope='all-visible-explicit',facialAnimationScopeEvidence='numeric optional-listener fixture, not production approval',shots=[dict(id='listener',startSeconds=0,endSeconds=3,view='front',activity='listening')],emphasisWindows=[[0,3]]),policy);assert bad['status'].startswith('unmet') and not all(x['met'] for x in bad['listenerEntryChecks'])
# Required entries too close must remain unmet, never override the interval budget.
bad=m.plan(cfg(3,facialAnimationScope='all-visible-explicit',facialAnimationScopeEvidence='numeric optional-listener fixture, not production approval',shots=[dict(id='A',startSeconds=0,endSeconds=1.2,view='front',activity='listening'),dict(id='B',startSeconds=1.2,endSeconds=3,view='front',activity='listening')]),policy);assert bad['status'].startswith('unmet')
follow=m.plan({**cfg(8),'timelineOriginSeconds':20,'previousBlinksGlobalSeconds':[14,18]},policy);assert follow['status']=='planned' and follow['events'][0]['centerGlobalSeconds']-18>=2.0
visible=check(cfg(30,shots=[dict(id='hidden',startSeconds=0,endSeconds=20,view='front',visible=False,activity='listening'),dict(id='shown',startSeconds=20,endSeconds=30,view='front',activity='speaking')]));assert visible['visibleDurationSeconds']==10 and visible['plannedVisibleCount']==visible['estimatedCountFromVisibility']
code="""import {readFileSync} from 'node:fs';import {pathToFileURL} from 'node:url';const {eyeStateAtFrame}=await import(pathToFileURL(process.argv[1]).href);const p=JSON.parse(readFileSync(process.argv[2]));for(const e of p.events)for(const [phase,span] of Object.entries(e.phaseFrames))for(let f=span[0];f<span[1];f++)if(eyeStateAtFrame(p,f)!==(phase==='CLOSED'?'CLOSED':'HALF'))throw Error('phase mismatch');const e=p.events.find(x=>x.shotId==='B');const global=e.phaseFrames.CLOSED[0];if(eyeStateAtFrame(p,global)!=='CLOSED'||eyeStateAtFrame(p,global-750)==='CLOSED')throw Error('local reset negative failed');"""
subprocess.run(['node','--input-type=module','-e',code,str(root/'scripts/eye-state-at-frame.mjs'),str(a.output/'plan-30s.json')],check=True)
report=dict(passed=True,durationCases=rows,activityCounts=activityCounts,listenerFirstSecondPassed=True,conflictingEntryRejected=True,blockedSemanticWindowRejected=True,rollingWindowGeneralized=True,historyAndVisibilityPassed=True,globalFrameChecked=True,scope='Synthetic algorithm behavior, not human naturalness or C1');(a.output/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
