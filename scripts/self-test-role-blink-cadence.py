#!/usr/bin/env python3
"""Silent numeric fixture only. Test distinct cadences and shared multi-actor clock."""
from pathlib import Path
import argparse,json,importlib.util,hashlib,wave,subprocess
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);root=Path(__file__).resolve().parents[1];s=importlib.util.spec_from_file_location('planner',root/'scripts/plan-character-blinks.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);policy=root/'rules/facial-performance-defaults.json';roles=['guo-teacher','li-principal','victor','chen-manager'];wav=a.output/'silent-numeric-fixture.wav'
with wave.open(str(wav),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(bytes(30*8000*2))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[];bounds=[];means=[]
for role in roles:
 cfg=dict(facialAnimationScope='all-visible-explicit',facialAnimationScopeEvidence='Explicit numeric test of optional all-visible mode, not a production/user approval',role=role,continuityGroup='numeric-role-cast',fps=30,audioFile=str(wav),audioSha256=sha(wav),audioAuthority='numeric-fixture-not-production',coPresentRoles=roles,seed=role,otherRoleBlinkPlans=bounds.copy(),shots=[dict(id='all-cast-'+role,startSeconds=0,endSeconds=30,view='front',activity='listening')]);plan=m.plan(cfg,policy);assert plan['status']=='planned',role
 starts=[e['startGlobalSeconds'] for e in plan['events']];gaps=[y-x for x,y in zip(starts,starts[1:])];assert starts[0]<=1 and all(2-1e-6<=x<=3+1e-6 for x in gaps)
 for op in rows:assert all(abs(x-y)>=.15-1e-6 for x in starts for y in op['starts'])
 actualMean=sum(gaps)/len(gaps);means.append(round(actualMean,2));file=a.output/(role+'-plan.json');file.write_text(json.dumps(plan,indent=2)+'\n');bounds.append(dict(file=str(file),sha256=sha(file)));rows.append(dict(role=role,baseline=plan['roleCadenceProfile']['meanIntervalSeconds'],actualMean=actualMean,starts=starts,plan=str(file)))
assert len(set(means))==len(roles),'Different baseline collapsed into same rendered cadence'
wrong=json.loads(policy.read_text());wrong['roleCadences']['chen-manager']['meanIntervalSeconds']=wrong['roleCadences']['guo-teacher']['meanIntervalSeconds'];badPolicy=a.output/'same-baseline-negative-policy.json';badPolicy.write_text(json.dumps(wrong))
try:m.plan(cfg,badPolicy)
except ValueError as e:assert 'different role cadence baselines' in str(e)
else:raise AssertionError('Same cadence with shifted initial phase wrongly accepted')
report=dict(passed=True,roles=rows,firstSecond=True,allIntervals2to3=True,allCoactorsStaggered=True,distinctActualMeans=True,sameBaselineRejected=True,scope='Silent synthetic fixture and numerical timeline only. No current film asset or render modified.');(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['passed','firstSecond','allIntervals2to3','allCoactorsStaggered','distinctActualMeans']}))
