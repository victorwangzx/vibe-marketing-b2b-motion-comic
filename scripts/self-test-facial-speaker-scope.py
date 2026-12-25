#!/usr/bin/env python3
from pathlib import Path
import json,importlib.util,argparse
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);root=Path(__file__).resolve().parents[1];s=importlib.util.spec_from_file_location('planner',root/'scripts/plan-character-blinks.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);policy=root/'rules/facial-performance-defaults.json'
base=dict(role='guo-teacher',continuityGroup='speaker-scope-fixture',fps=30,allowSyntheticDuration=True,durationSeconds=10)
listeners=[dict(id='listener-profile',startSeconds=0,endSeconds=10,view='profile',visible=True,activity='listening')]
r=m.plan({**base,'shots':listeners},policy);assert r['status']=='planned' and not r['events'] and r['visibleDurationSeconds']==0 and r['shots'][0]['visible'] is True and r['shots'][0]['facialPerformanceRequired'] is False
r2=m.plan({**base,'shots':[dict(id='speaker',startSeconds=0,endSeconds=4,view='three-quarter',activity='speaking'),dict(id='listener',startSeconds=4,endSeconds=10,view='rear',activity='listening')]},policy);assert r2['status']=='planned' and r2['visibleDurationSeconds']==4 and all(e['shotId']=='speaker' for e in r2['events'])
for bad in [{**base,'shots':[{**listeners[0],'activity':'speaking'}]},{**base,'facialAnimationScope':'all-visible-explicit','shots':listeners}]:
 try:m.plan(bad,policy)
 except ValueError:pass
 else:raise AssertionError('Unsupported speaking angle or unauthorised listener animation accepted')
report=dict(passed=True,profileListenerNeedsNoRigOrBlink=True,listenerRetainsSceneVisibility=True,onlySpeakerEvents=True,speakingProfileRejected=True,allVisibleWithoutEvidenceRejected=True,scope='Numeric scope routing only; no naturalness/C1 claim');(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
