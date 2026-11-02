"""Check actual decoded mouth pixels against the registered six-state scene.

This tests state/layer consumption, NOT identity, speech accuracy or naturalness.
REST/MBP states with identical images are explicitly equivalent, not mismatches.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image

p=argparse.ArgumentParser()
p.add_argument('config',type=Path)
p.add_argument('--inject-expected-state', help='QA positive fixture FRAME:STATE; never alters video or production timing')
p.add_argument('--video', help='Explicit export override; requires --report to preserve previous QA')
p.add_argument('--report')
args=p.parse_args()
c=json.loads(args.config.read_text())
if args.video:
    if not args.report:raise ValueError('--video requires explicit --report')
    c['video']=args.video
if args.report:c['report']=args.report
injected=args.inject_expected_state.split(':') if args.inject_expected_state else None
timing=json.loads(Path(c['timeline']).read_text())
blink_plan=json.loads(Path(c['blinkPlan']).read_text()) if c.get('featureType')=='blink' else None
state_names=c.get('states',['REST','MBP','AH','EE','O','U'])
results=[]
for case in c['cases']:
    x,y,w,h=case['outputCrop']
    start,end=case['frameRange']
    command=[c['ffmpeg'],'-v','error','-xerror','-i',c['video'],'-vf',
             f'trim=start_frame={start}:end_frame={end},format=rgb24,crop={w}:{h}:{x}:{y}:exact=1',
             '-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    raw=subprocess.check_output(command)
    actual=np.frombuffer(raw,dtype=np.uint8).reshape((-1,h,w,3))
    assert len(actual)==end-start, f'Decoded {len(actual)} frames, expected {end-start}'
    expected={}
    digests={}
    for state in state_names:
        path=Path(case['registeredRoot'])/(state+'-scene.png')
        im=Image.open(path).convert('RGB').resize(tuple(c['outputSize']),Image.Resampling.BILINEAR)
        expected[state]=np.asarray(im.crop((x,y,x+w,y+h))).astype(np.int16)
        digests[state]=hashlib.sha256(expected[state].tobytes()).hexdigest()
    rows=[]
    for offset,frame in enumerate(range(start,end)):
        sample=c.get('originSample',0)+(frame+c['sampleOffsetFrames'])/c['fps']*timing['sampleRate']
        if blink_plan:
            role=next(r for r in blink_plan['roles'] if r['id']==case['role'])
            phase=(frame+c['sampleOffsetFrames'])/c['fps']+c['localOriginSec']-role['startSec']
            d=blink_plan['phaseDurations']
            state='OPEN' if phase<0 or phase>=d['totalSec'] else 'HALF' if phase<d['loweringSec'] else 'CLOSED' if phase<d['loweringSec']+d['closedSec'] else 'HALF'
        else:
            state=timing['frames'][int(sample/timing['sampleRate']*c['fps'])]
        if injected and frame==int(injected[0]):state=injected[1]
        scores={s:float(np.abs(actual[offset].astype(np.int16)-image).mean()) for s,image in expected.items()}
        best=min(scores,key=scores.get)
        equivalent=digests[best]==digests[state]
        passed=equivalent and scores[state]<=c['maximumMeanRgbError']
        rows.append({'frame':frame,'expected':state,'bestPixelMatch':best,'equivalentPixels':equivalent,
                     'expectedMeanRgbError':scores[state],'bestMeanRgbError':scores[best],'passed':passed})
    results.append({'id':case['id'],'outputCrop':case['outputCrop'],'frameRange':[start,end],
                    'checkedFrames':len(rows),'passed':all(r['passed'] for r in rows),
                    'maximumExpectedMeanRgbError':max(r['expectedMeanRgbError'] for r in rows),
                    'rows':rows})
out={'video':c['video'],'videoSha256':hashlib.sha256(Path(c['video']).read_bytes()).hexdigest(),
     'timelineSha256':hashlib.sha256(Path(c['timeline']).read_bytes()).hexdigest(),
     'method':'Actual decoded native output crop vs registered six-state scene rasters, bilinear resize; identical state rasters equivalent',
     'limits':'Mouth state/layer consumption only. Not identity approval, normal-speed viewing, pronunciation or C1.',
     'maximumMeanRgbError':c['maximumMeanRgbError'],'passed':all(r['passed'] for r in results),'cases':results}
if blink_plan:
    out['featureType']='blink'
    out['blinkPlanSha256']=hashlib.sha256(Path(c['blinkPlan']).read_bytes()).hexdigest()
    out['method']='Actual decoded native output eye crop vs original OPEN and registered HALF/CLOSED scene rasters; expected blink state from consumed role plan'
    out['limits']='Eye state/layer consumption only. Not identity approval, normal-speed viewing, pronunciation or C1.'
target=Path(c['report']);target.parent.mkdir(parents=True,exist_ok=True)
if injected:
    out['fixtureInjectedExpectedState']=args.inject_expected_state
    target=target.with_name(target.stem+'-positive-fixture.json')
target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='cases'},ensure_ascii=False))
print(json.dumps([{k:v for k,v in r.items() if k!='rows'} for r in results],ensure_ascii=False))
if not out['passed']:raise SystemExit(1)
