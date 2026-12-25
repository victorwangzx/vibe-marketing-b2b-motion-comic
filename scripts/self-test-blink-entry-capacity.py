"""Regression against an actual sparse-visibility input; no images or synthesis."""
import argparse,json,types,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();source=Path(__file__).with_name('plan-character-blinks.py');text=source.read_text();policy=source.parents[1]/'rules/facial-performance-defaults.json';cfg=json.loads(a.config.read_text())
def run(s):
 m=types.ModuleType('blink_fixture');m.__file__=str(source);exec(compile(s,str(source),'exec'),m.__dict__);return m.plan(json.loads(json.dumps(cfg)),policy)
old=text.replace('placementCapacityUpperBound=min(placementCapacityUpperBound,sum(runCapacityBounds))\n   target=max(min(target,placementCapacityUpperBound),minimumCoverageCount)','target=max(target,minimumCoverageCount)')
before=run(old);after=run(text);assert before['status'].startswith('unmet') and after['status']=='planned';assert before['targetVisibleCount']>after['targetVisibleCount'];assert after['targetVisibleCount']==after['plannedVisibleCount'];assert before['emphasisWindows']==after['emphasisWindows'] and before['cutSeconds']==after['cutSeconds'];assert all(x['firstWithinOneSecond'] and x['tailWithinMaximumInterval'] for x in after['visibleRunChecks'])
for e in after['events']:
 start,end=e['startGlobalSeconds'],e['endGlobalSeconds'];b=after['effectiveBlinkPolicy']
 assert all(not(start<cut+b['cutAvoidSeconds'] and end>cut-b['cutAvoidSeconds']) for cut in cfg['cutSeconds'])
 assert all(not(start<z+b['emphasisAvoidSeconds'] and end>x-b['emphasisAvoidSeconds']) for x,z in cfg['emphasisWindows'])
r={'passed':True,'inputFile':str(a.config.resolve()),'inputSha256':hashlib.sha256(a.config.read_bytes()).hexdigest(),'oldStatus':before['status'],'oldBudget':before['targetVisibleCount'],'newStatus':after['status'],'newBudget':after['targetVisibleCount'],'perRunEntryTailCapacity':after['perRunEntryTailCapacityUpperBounds'],'unchangedStressAndCutProtections':True,'allEmittedFramesRespectProtections':True,'limits':'Numeric planning regression, never certifies rendered performance.'};a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r))
