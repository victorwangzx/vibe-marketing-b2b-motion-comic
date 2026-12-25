"""Actual input regression for quantized onset guards; no images or media render."""
from pathlib import Path
import argparse,importlib.util,json,subprocess,tempfile,copy,hashlib
p=argparse.ArgumentParser();p.add_argument('--config',required=True,type=Path);p.add_argument('--report',required=True,type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('blink_frame_clock_actual',root/'scripts/plan-character-blinks.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);cfg=json.loads(a.config.read_text());policy=root/'rules/facial-performance-defaults.json';source_digest=hashlib.sha256(Path(cfg['audioFile']).read_bytes()).hexdigest() if cfg.get('audioFile') else None
old=copy.deepcopy(cfg);old.pop('eventBoundaryClock',None);legacy=mod.plan(old,policy);current=mod.plan({**cfg,'eventBoundaryClock':'quantized-frame-v1'},policy)
assert legacy['status']=='unmet-target-requires-timeline-review','This fixture must reproduce the actual old nominal-time failure'
assert current['status']=='planned' and current['plannedVisibleCount']==current['targetVisibleCount'],'New actual-frame planning failed'
run_entry=next((e for left,right in current['visibilityRuns'] for e in current['events'] if abs(e['phaseFrames']['HALF-closing'][0]/current['fps']-current['timelineOriginSeconds']-left-1)<1e-8),None)
assert run_entry,'No actual first-second boundary witness in this input'
bad=copy.deepcopy(current);e=next(e for e in bad['events'] if e['id']==run_entry['id']);e['phaseFrames']['HALF-closing'][0]+=1;e['startGlobalSeconds']+=1/current['fps']
js="import{readFileSync}from'node:fs';import{pathToFileURL}from'node:url';const{blinkPlanErrors}=await import(pathToFileURL(process.argv[1]).href);console.log(JSON.stringify(blinkPlanErrors(JSON.parse(readFileSync(process.argv[2])))));"
with tempfile.TemporaryDirectory(prefix='blink-frame-clock-') as temp:
 temp=Path(temp);errors=[]
 for name,plan in [('current',current),('late',bad)]:
  f=temp/(name+'.json');f.write_text(json.dumps(plan));r=subprocess.run(['node','--input-type=module','-e',js,str(root/'scripts/blink-plan-check.mjs'),str(f)],capture_output=True,text=True,check=True);errors.append(json.loads(r.stdout))
assert not errors[0],errors[0]
assert errors[1] and any('first blink later' in x for x in errors[1]),errors[1]
if source_digest:assert source_digest==hashlib.sha256(Path(cfg['audioFile']).read_bytes()).hexdigest(),'Source audio changed'
r={'passed':True,'scope':'Actual input clock/candidate regression only; no rendered/visual/listening approval','legacyStatus':legacy['status'],'newStatus':current['status'],'target':current['targetVisibleCount'],'events':len(current['events']),'exactFirstSecondWitness':run_entry['id'],'independentConsumerErrors':errors[0],'lateActualFrameRejected':errors[1],'audioUnchanged':True};a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False))
