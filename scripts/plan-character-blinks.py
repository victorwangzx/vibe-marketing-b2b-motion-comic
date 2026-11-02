#!/usr/bin/env python3
"""Deterministic blink plan on one role's continuous frozen-audio clock.
No synthesis, amplitude driving or per-shot timer. Synthetic durations are QA only.
"""
from pathlib import Path
import argparse,json,hashlib,math,random,wave,bisect

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def halfup(x):return math.floor(x+.5)
def plan(config,policy_path):
 policy=json.loads(policy_path.read_text());b=policy['blink'];assert abs(b['nominalDurationSeconds']-b['closingSeconds']-b['closedHoldSeconds']-b['openingSeconds'])<1e-8
 if b['maxBlinksPerRollingWindow']!=2:raise ValueError('This planner implements the checked two-blink rolling-window profile; a different approved profile needs an equivalent checked planner')
 fps=float(config.get('fps',policy['defaultFps']));assert fps>0
 if config.get('audioFile'):
  audio=Path(config['audioFile']).resolve();digest=sha(audio)
  if config.get('audioSha256') and config['audioSha256']!=digest:raise ValueError('Audio hash changed')
  with wave.open(str(audio),'rb') as w:duration=w.getnframes()/w.getframerate();rate=w.getframerate();samples=w.getnframes()
  source={'path':str(audio),'sha256':digest,'sampleRate':rate,'samples':samples,'durationSeconds':duration,'authority':config.get('audioAuthority','candidate')}
 elif config.get('allowSyntheticDuration') is True:
  duration=float(config['durationSeconds']);source={'durationSeconds':duration,'authority':'numeric-fixture-no-audio'};digest='synthetic'
 else:raise ValueError('Actual audioFile required; synthetic duration allowed only for explicitly marked QA')
 assert duration>0
 role=config['role'];group=config['continuityGroup'];origin=float(config.get('timelineOriginSeconds',0));originFrame=halfup(origin*fps);history=config.get('previousBlinksGlobalSeconds',[]);prev=history[-1] if history else config.get('previousBlinkGlobalSeconds');history=history if history else ([] if prev is None else [prev]);shots=config.get('shots') or [{'id':group+'-shot','startSeconds':0,'endSeconds':duration,'view':'front','visible':True}]
 for s in shots:
  assert 0<=s['startSeconds']<s['endSeconds']<=duration+1e-6
  if s.get('visible',True) and s.get('view') not in ['front','three-quarter']:raise ValueError('Visible unsupported view needs its own checked eye assets; do not hide it from blink scope')
 cuts=sorted(set(float(t) for t in config.get('cutSeconds',[]))|{float(s['startSeconds']) for s in shots if s['startSeconds']>0}|{float(s['endSeconds']) for s in shots if s['endSeconds']<duration})
 visibleShots=sorted([s for s in shots if s.get('visible',True) and s.get('view') in ['front','three-quarter']],key=lambda s:s['startSeconds']);runs=[]
 for shot in visibleShots:
  if runs and shot['startSeconds']<=runs[-1][1]+1e-6:runs[-1][1]=max(runs[-1][1],shot['endSeconds'])
  else:runs.append([shot['startSeconds'],shot['endSeconds']])
 visible=sum(end-start for start,end in runs)

 mean=b['meanIntervalSeconds'];minGap,maxGap=b['intervalRangeSeconds'];closedCenter=b['closingSeconds']+b['closedHoldSeconds']/2;after=b['nominalDurationSeconds']-closedCenter;headTail=b['headTailHoldSeconds'];firstMin,firstMax=b['firstBlinkWindowSeconds']
 if prev is None and runs:
  firstMin+=runs[0][0];firstMax+=runs[0][0]
 if prev is not None:
  elapsed=origin-float(prev);firstMin=max(headTail+closedCenter,minGap-elapsed);firstMax=max(firstMin,maxGap-elapsed)
 rawAudio=halfup(duration/mean);rawVisible=halfup(visible/mean);capacity=max(0,1+math.floor((duration-headTail-after-firstMin)/minGap));target=0 if duration<b['shortGroupNoBlinkBelowSeconds'] and prev is None else min(rawVisible,capacity)
 if prev is not None and target==0 and visible>=2 and origin-float(prev)>=minGap:target=min(1,capacity)
 seed=str(config.get('seed',role+'|'+group+'|'+digest));rng=random.Random(seed);jitter=[rng.random() for _ in range(halfup(duration*fps)+2)];pauses=config.get('pauseWindows',[]);stress=config.get('emphasisWindows',[])
 candidates=[];owners={};runIds={}
 for f in range(max(0,math.ceil((headTail+closedCenter)*fps)),math.floor((duration-headTail-after)*fps)+1):
  t=f/fps;start=t-closedCenter;end=t+after
  if any(start<cut+b['cutAvoidSeconds'] and end>cut-b['cutAvoidSeconds'] for cut in cuts):continue
  if any(start<float(win[1])+b['emphasisAvoidSeconds'] and end>float(win[0])-b['emphasisAvoidSeconds'] for win in stress):continue
  own=next((s for s in shots if s.get('visible',True) and s.get('view') in ['front','three-quarter'] and start>=s['startSeconds'] and end<=s['endSeconds']),None)
  if own is None:continue
  candidates.append(f);owners[f]=own['id'];runIds[f]=next(i for i,run in enumerate(runs) if start>=run[0] and end<=run[1])
 initialWindowAvailable=any(firstMin<=f/fps<=firstMax for f in candidates)
 def place(n):
  if n==0:return []
  firstIdeal=min(firstMax,max(firstMin,firstMin+(firstMax-firstMin)*b['idealFirstWindowFraction']+(rng.random()-.5)*b['targetJitterAmplitudeSeconds']));lastIdeal=max(firstIdeal,duration-b['lastBlinkTargetTailSeconds'])
  ideals=[firstIdeal if n==1 else firstIdeal+i*(lastIdeal-firstIdeal)/(n-1) for i in range(n)];layers=[];old={}
  for i in range(n):
   now={}
   for f in candidates:
    t=f/fps;pauseBonus=-2.0 if any(float(p[0])<=t<=float(p[1]) for p in pauses) else 0;local=((t-ideals[i])/2)**2+.25*jitter[f]+pauseBonus
    if i==0:
     if (firstMin<=t<=firstMax or (not initialWindowAvailable and runIds[f]>0)) and (len(history)<2 or origin+t-history[-2]>=b['rollingWindowSeconds']):now[f]=(local,None)
    else:
     lo=0 if runIds[f]>0 else bisect.bisect_left(candidates,f-maxGap*fps-1e-6);hi=bisect.bisect_right(candidates,f-minGap*fps+1e-6);best=None
     for pf in candidates[lo:hi]:
      if pf not in old:continue
      if runIds[pf]==runIds[f] and (f-pf)/fps>maxGap+1e-6:continue
      previousPrevious=old[pf][1]
      if i>=2 and previousPrevious is not None and (f-previousPrevious)/fps<b['rollingWindowSeconds']-1e-6:continue
      if i==1 and history and origin+t-history[-1]<b['rollingWindowSeconds']-1e-6:continue
      if best is None or old[pf][0]<best[0]:best=(old[pf][0],pf)
     if best is not None:now[f]=(best[0]+local,best[1])
   layers.append(now);old=now
   if not now:return None
  last=min(old,key=lambda f:old[f][0]);path=[last]
  for i in range(n-1,0,-1):last=layers[i][last][1];path.append(last)
  return list(reversed(path))
 chosen=place(target);placedTarget=target
 while chosen is None and placedTarget>0:placedTarget-=1;chosen=place(placedTarget)
 chosen=chosen or [];events=[]
 for i,f in enumerate(chosen):
  t=f/fps;start=t-closedCenter;close=start+b['closingSeconds'];opened=close+b['closedHoldSeconds'];end=start+b['nominalDurationSeconds'];bounds=[halfup(v*fps)+originFrame for v in [start,close,opened,end]]
  events.append({'id':group+'-blink-'+str(i+1),'role':role,'shotId':owners[f],'centerAudioSeconds':t,'centerGlobalSeconds':origin+t,'startGlobalSeconds':origin+start,'endGlobalSeconds':origin+end,'nominalDurationSeconds':b['nominalDurationSeconds'],'effectiveDurationSeconds':(bounds[3]-bounds[0])/fps,'phaseFrames':{'HALF-closing':[bounds[0],bounds[1]],'CLOSED':[bounds[1],bounds[2]],'HALF-opening':[bounds[2],bounds[3]]},'defaultOutsideEvent':'OPEN'})
 for s in shots:s['blinkEventIds']=[e['id'] for e in events if e['shotId']==s['id']]
 status='planned' if len(events)==target else 'unmet-target-requires-timeline-review'
 return {'schemaVersion':1,'role':role,'continuityGroup':group,'policy':str(policy_path.resolve()),'policySha256':sha(policy_path),'clockMode':b['clockMode'],'timelineOriginSeconds':origin,'timelineOriginFrame':originFrame,'fps':fps,'sourceAudio':source,'audioDurationSeconds':duration,'visibleDurationSeconds':visible,'visibilityRuns':runs,'estimatedCountFromAudio':rawAudio,'estimatedCountFromVisibility':rawVisible,'targetVisibleCount':target,'plannedVisibleCount':len(events),'status':status,'seed':seed,'cutSeconds':cuts,'emphasisWindows':stress,'pauseWindows':pauses,'previousBlinkGlobalSeconds':prev,'lastBlinkGlobalSeconds':events[-1]['centerGlobalSeconds'] if events else prev,'lastTwoBlinkGlobalSeconds':(history+[e['centerGlobalSeconds'] for e in events])[-2:],'events':events,'shots':shots,'limits':'Production cadence preset, not a physiological optimum. Exact counts depend on visibility/cuts/semantic exclusions. Quantized frames and actual normal-speed performance must be reviewed. No C1 approval implied.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--policy',type=Path,default=Path(__file__).resolve().parents[1]/'rules/facial-performance-defaults.json');a=p.parse_args();result=plan(json.loads(a.config.read_text()),a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:result[k] for k in ['role','audioDurationSeconds','estimatedCountFromAudio','targetVisibleCount','plannedVisibleCount','status']},ensure_ascii=False))
if __name__=='__main__':main()
