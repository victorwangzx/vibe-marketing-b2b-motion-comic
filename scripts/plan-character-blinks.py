#!/usr/bin/env python3
"""Deterministic blink plan on one role's continuous frozen-audio clock.
No synthesis, amplitude driving or per-shot timer. Synthetic durations are QA only.
"""
from pathlib import Path
import argparse,json,hashlib,math,random,wave,bisect

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def halfup(x):return math.floor(x+.5)
def audio_header(audio):
 """Read metadata only; never convert, resample or replace a frozen master."""
 try:
  with wave.open(str(audio),'rb') as w:return w.getnframes(),w.getframerate(),'stdlib-wave'
 except wave.Error as original:
  try:import soundfile as sf
  except ImportError as error:raise ValueError('This WAV requires the existing SoundFile audio environment; do not convert the frozen master to bypass header reading') from error
  info=sf.info(str(audio))
  if info.format not in ('WAV','WAVEX') or info.subtype not in ('FLOAT','DOUBLE'):raise ValueError('Unsupported WAV header; only verified IEEE floating WAV fallback is allowed') from original
  if info.frames<=0 or info.samplerate<=0 or info.channels<=0:raise ValueError('Invalid floating WAV metadata')
  return info.frames,info.samplerate,'soundfile-float-wav-header'
def plan(config,policy_path):
 policy=json.loads(policy_path.read_text());b=policy['blink'];assert abs(b['nominalDurationSeconds']-b['closingSeconds']-b['closedHoldSeconds']-b['openingSeconds'])<1e-8
 activity=config.get('activity',policy.get('defaultActivity','conversation'))
 if activity not in policy.get('activityProfiles',{}) and policy.get('activityProfiles'):raise ValueError('Unknown blink activity: '+str(activity))
 b={**b,**policy.get('activityProfiles',{}).get(activity,{})}
 if not isinstance(b['maxBlinksPerRollingWindow'],int) or not 1<=b['maxBlinksPerRollingWindow']<=10:raise ValueError('Invalid rolling blink count budget')
 fps=float(config.get('fps',policy['defaultFps']));assert fps>0
 if config.get('audioFile'):
  audio=Path(config['audioFile']).resolve();digest=sha(audio)
  if config.get('audioSha256') and config['audioSha256']!=digest:raise ValueError('Audio hash changed')
  samples,rate,reader=audio_header(audio);duration=samples/rate
  source={'path':str(audio),'sha256':digest,'sampleRate':rate,'samples':samples,'durationSeconds':duration,'authority':config.get('audioAuthority','candidate'),'metadataReader':reader}
 elif config.get('allowSyntheticDuration') is True:
  duration=float(config['durationSeconds']);source={'durationSeconds':duration,'authority':'numeric-fixture-no-audio'};digest='synthetic'
 else:raise ValueError('Actual audioFile required; synthetic duration allowed only for explicitly marked QA')
 assert duration>0
 role=config['role'];group=config['continuityGroup'];origin=float(config.get('timelineOriginSeconds',0));originFrame=halfup(origin*fps);history=config.get('previousBlinksGlobalSeconds',[]);prev=history[-1] if history else config.get('previousBlinkGlobalSeconds');history=history if history else ([] if prev is None else [prev]);shots=config.get('shots') or [{'id':group+'-shot','startSeconds':0,'endSeconds':duration,'view':'front','visible':True}]
 animationScope=config.get('facialAnimationScope',policy.get('facialAnimationScope','legacy-all-visible'))
 if animationScope not in ['active-speaker-only','all-visible-explicit','legacy-all-visible']:raise ValueError('Unknown facial animation scope')
 if animationScope=='all-visible-explicit' and not config.get('facialAnimationScopeEvidence'):raise ValueError('Listener animation requires explicit separate scope evidence')
 def needed(s):return s.get('visible',True) and (animationScope!='active-speaker-only' or s.get('activity','speaking')=='speaking')
 for s in shots:
  if animationScope=='active-speaker-only' and config.get('shots') and s.get('activity') not in ['speaking','listening']:raise ValueError('Classify speaking/listening before facial planning')
  s['facialPerformanceRequired']=needed(s)
  assert 0<=s['startSeconds']<s['endSeconds']<=duration+1e-6
  if needed(s) and s.get('view') not in ['front','three-quarter']:raise ValueError('Visible unsupported view needs its own checked eye assets; do not hide it from blink scope')
 cuts=sorted(set(float(t) for t in config.get('cutSeconds',[]))|{float(s['startSeconds']) for s in shots if s['startSeconds']>0}|{float(s['endSeconds']) for s in shots if s['endSeconds']<duration})
 visibleShots=sorted([s for s in shots if needed(s) and s.get('view') in ['front','three-quarter']],key=lambda s:s['startSeconds']);runs=[]
 for shot in visibleShots:
  if runs and shot['startSeconds']<=runs[-1][1]+1e-6:runs[-1][1]=max(runs[-1][1],shot['endSeconds'])
  else:runs.append([shot['startSeconds'],shot['endSeconds']])
 visible=sum(end-start for start,end in runs)

 roleProfile=policy.get('roleCadences',{}).get(role)
 if policy.get('roleCadencePolicy') and roleProfile is None:
  value=int(hashlib.sha256(role.encode()).hexdigest()[:8],16)/0xffffffff
  roleProfile={'meanIntervalSeconds':round(2.15+.7*value,3),'intervalJitterSeconds':.12,'basis':'stable-role-id-hash'}
 if roleProfile:
  b={**b,'meanIntervalSeconds':roleProfile['meanIntervalSeconds']}
  if not 2<=b['meanIntervalSeconds']<=3:raise ValueError('Role cadence must remain within2–3seconds')
 mean=b['meanIntervalSeconds'];minGap,maxGap=b['intervalRangeSeconds'];closedCenter=b['closingSeconds']+b['closedHoldSeconds']/2;after=b['nominalDurationSeconds']-closedCenter;headTail=b['headTailHoldSeconds'];firstMin,firstMax=b['firstBlinkWindowSeconds']
 boundaryClock=config.get('eventBoundaryClock','legacy-nominal-seconds')
 if boundaryClock not in ['legacy-nominal-seconds','quantized-frame-v1']:raise ValueError('Unknown event boundary clock')
 def event_onset_seconds(t):return halfup((t-closedCenter)*fps)/fps if boundaryClock=='quantized-frame-v1' else t-closedCenter
 def event_end_seconds(t):return halfup((t+after)*fps)/fps if boundaryClock=='quantized-frame-v1' else t+after
 cast=config.get('coPresentRoles',[])
 if cast and (role not in cast or len(set(cast))!=len(cast)):raise ValueError('Invalid co-present role cast')
 if cast and roleProfile and prev is None:
  separation=math.ceil(b.get('multiActorMinimumOnsetSeparationSeconds',.25)*fps)/fps
  onset=.18+cast.index(role)*separation
  # A visible run that starts on a cut cannot place a blink inside the cut pad.
  # Keep the cast order, but move that first onset to the first legal moment.
  if runs and runs[0][0]>1e-6:onset=max(onset,b['cutAvoidSeconds']+1/fps)
  if onset>1:raise ValueError('Cast first-second staggering cannot fit; revise staging')
  firstMin=onset+closedCenter-1/fps;firstMax=onset+closedCenter+1/fps
 if prev is None and runs:
  firstMin+=runs[0][0];firstMax+=runs[0][0]
 if prev is not None:
  elapsed=origin-float(prev)
  if runs and origin+runs[0][0]-float(prev)>maxGap:
   # Offscreen time is not forced visible exposure. Keep the real history,
   # but constrain first visible re-entry instead of an impossible offscreen slot.
   firstMin+=runs[0][0];firstMax+=runs[0][0]
  else:firstMin=max(headTail+closedCenter,minGap-elapsed);firstMax=max(firstMin,maxGap-elapsed)
 required=[(s['id'],float(s['startSeconds']),min(float(s['endSeconds']),float(s['startSeconds'])+float(s.get('entryBlinkStartWithinSeconds',b.get('listenerFirstBlinkStartWithinSeconds',1))))) for s in visibleShots if animationScope!='active-speaker-only' and s.get('activity')=='listening']
 rawAudio=halfup(duration/mean);rawVisible=halfup(visible/mean);capacity=max(0,1+math.floor((duration-headTail-after-firstMin)/minGap));target=0 if duration<b['shortGroupNoBlinkBelowSeconds'] and prev is None else min(rawVisible,capacity)
 if prev is not None and target==0 and visible>=2 and origin-float(prev)>=minGap:target=min(1,capacity)
 target=max(target,len(required))
 otherPlans=[]
 for bound in config.get('otherRoleBlinkPlans',[]):
  fp=Path(bound['file']);other=json.loads(fp.read_text())
  if sha(fp)!=bound['sha256']:raise ValueError('Other actor blink plan changed')
  if other['sourceAudio'].get('sha256')!=digest or other['timelineOriginFrame']!=originFrame:raise ValueError('Other actor blink clock/audio mismatch')
  if roleProfile and abs(other.get('effectiveBlinkPolicy',{}).get('meanIntervalSeconds',mean)-mean)<policy['roleCadencePolicy']['minimumDifferentMeanSeconds']-1e-6:raise ValueError('Coactors need different role cadence baselines, not only shifted first blinks')
  otherPlans.append(other)
 seed=str(config.get('seed',role+'|'+group+'|'+digest));rng=random.Random(seed);jitter=[rng.random() for _ in range(halfup(duration*fps)+2)];pauses=config.get('pauseWindows',[]);stress=config.get('emphasisWindows',[])
 candidates=[];owners={};runIds={}
 for f in range(max(0,math.ceil((headTail+closedCenter)*fps)),math.floor((duration-headTail-after)*fps)+1):
  t=f/fps;start=event_onset_seconds(t);end=event_end_seconds(t)
  if any(abs(origin+start-e['startGlobalSeconds'])<b.get('multiActorMinimumOnsetSeparationSeconds',.45)-1e-6 for op in otherPlans for e in op['events']):continue
  if any(start<cut+b['cutAvoidSeconds'] and end>cut-b['cutAvoidSeconds'] for cut in cuts):continue
  if any(start<float(win[1])+b['emphasisAvoidSeconds'] and end>float(win[0])-b['emphasisAvoidSeconds'] for win in stress):continue
  own=next((s for s in shots if needed(s) and s.get('view') in ['front','three-quarter'] and start>=s['startSeconds'] and end<=s['endSeconds']),None)
  if own is None:continue
  candidates.append(f);owners[f]=own['id'];runIds[f]=next(i for i,run in enumerate(runs) if start>=run[0] and end<=run[1])
 # Maximum remaining capacity prevents a bounded beam from discarding the only
 # feasible early placement in a later short run. This is an upper bound:
 # final same-run maximum-gap and all other constraints still apply below.
 futureCapacity={}
 for idx in range(len(candidates)-1,-1,-1):
  nxt=bisect.bisect_left(candidates,candidates[idx]+minGap*fps-1e-6)
  futureCapacity[candidates[idx]]=1+(futureCapacity[candidates[nxt]] if nxt<len(candidates) else 0)
 placementCapacityUpperBound=futureCapacity.get(candidates[0],0) if candidates else 0
 # Count formula already caps the estimate by actual visible placement capacity.
 # Establish that bound before search, from real legal candidate positions,
 # rather than treating full offscreen audio duration as placement capacity.
 if animationScope=='active-speaker-only':target=max(len(required),min(target,placementCapacityUpperBound))
 minimumCoverageCount=None
 if animationScope=='active-speaker-only' and runs:
  # Compute a lower bound before selecting the budget, not after a failed search.
  # Semantic/cut exclusions may require more events than the mean-rate estimate.
  counts=[];runCapacityBounds=[]
  for ri,(left,right) in enumerate(runs):
   fs=[f for f in candidates if runIds[f]==ri];dp={};maximums={}
   for f in fs:
    t=f/fps;entry=event_onset_seconds(t)<=left+1+1e-6
    if ri==0 and prev is None:entry=entry and firstMin<=t<=firstMax
    options=[dp[g]+1 for g in dp if minGap-1e-6<=(f-g)/fps<=maxGap+1e-6]
    if entry:options.append(1)
    if options:
     dp[f]=min(options)
     maxOptions=[maximums[g]+1 for g in maximums if minGap-1e-6<=(f-g)/fps<=maxGap+1e-6]
     if entry:maxOptions.append(1)
     maximums[f]=max(maxOptions)
   ends=[n for f,n in dp.items() if right-event_onset_seconds(f/fps)<=maxGap+1e-6]
   if not ends:break
   counts.append(min(ends))
   runCapacityBounds.append(max(n for f,n in maximums.items() if right-event_onset_seconds(f/fps)<=maxGap+1e-6))
  if len(counts)==len(runs):
   minimumCoverageCount=sum(counts)
   # Tighten BEFORE search: a candidate pack that ignores first-entry/tail constraints
   # is not a usable count budget. Per-run maximum still remains an upper bound
   # because cross-run spacing/rolling windows are checked by the real search.
   placementCapacityUpperBound=min(placementCapacityUpperBound,sum(runCapacityBounds))
   target=max(min(target,placementCapacityUpperBound),minimumCoverageCount)
 initialWindowAvailable=any(firstMin<=f/fps<=firstMax for f in candidates)
 def place(n):
  if n==0:return [] if not required else None
  firstIdeal=min(firstMax,max(firstMin,firstMin+(firstMax-firstMin)*b['idealFirstWindowFraction']+(rng.random()-.5)*b['targetJitterAmplitudeSeconds']));lastIdeal=max(firstIdeal,duration-b['lastBlinkTargetTailSeconds'])
  if roleProfile:
   ideals=[firstIdeal]
   for _ in range(1,n):ideals.append(ideals[-1]+mean+rng.uniform(-roleProfile['intervalJitterSeconds'],roleProfile['intervalJitterSeconds']))
  else:ideals=[firstIdeal if n==1 else firstIdeal+i*(lastIdeal-firstIdeal)/(n-1) for i in range(n)]
  needed=(1<<len(required))-1;states=[(0.0,[],0)]
  for i in range(n):
   nextStates={}
   for cost,path,covered in states:
    if path:
     lo=bisect.bisect_left(candidates,path[-1]+minGap*fps-1e-6)
     options=candidates[lo:]
    else:options=candidates
    for f in options:
     t=f/fps
     if animationScope=='active-speaker-only' and futureCapacity[f]<n-i:continue
     if animationScope=='active-speaker-only':
      previousRun=runIds[path[-1]] if path else -1
      if runIds[f]>previousRun+1:continue
      if runIds[f]!=previousRun:
       if event_onset_seconds(t)>runs[runIds[f]][0]+1+1e-6:continue
       if path and runs[previousRun][1]-event_onset_seconds(path[-1]/fps)>maxGap+1e-6:continue
     if path and runIds[path[-1]]==runIds[f] and (f-path[-1])/fps>maxGap+1e-6:continue
     if not path and not (firstMin<=t<=firstMax or (not initialWindowAvailable and runIds[f]>0)):continue
     historyFrames=[halfup((v-origin)*fps) for v in history]+path
     if historyFrames and (f-historyFrames[-1])/fps<minGap-1e-6:continue
     k=b['maxBlinksPerRollingWindow']
     if len(historyFrames)>=k and (f-historyFrames[-k])/fps<b['rollingWindowSeconds']-1e-6:continue
     mask=covered;valid=True;startTime=event_onset_seconds(t)
     for j,(sid,left,deadline) in enumerate(required):
      if owners[f]==sid and left<=startTime<=deadline:mask|=1<<j
      if startTime>deadline and not(mask&(1<<j)):valid=False;break
     if not valid:continue
     pauseBonus=(-.08 if roleProfile else -2.0) if any(float(p[0])<=t<=float(p[1]) for p in pauses) else 0
     # Sparse on-screen speaking runs must not be scored as continuous exposure.
     # Keep event frames on the full audio clock, but place budget ideals in visible time.
     if animationScope=='active-speaker-only':
      exposed=sum(max(0,min(t,right)-left) for left,right in runs if t>left)
      exposedFirst=firstIdeal-runs[0][0]
      exposedLast=max(exposedFirst,visible-b['lastBlinkTargetTailSeconds'])
      ideal=exposedFirst if n==1 else exposedFirst+i*(exposedLast-exposedFirst)/(n-1)
      timingCost=((exposed-ideal)/2)**2
     else:timingCost=((t-ideals[i])/(.4 if roleProfile else 2))**2
     local=timingCost+(.02 if roleProfile else .25)*jitter[f]+pauseBonus
     newPath=path+[f];key=(tuple(newPath[-max(1,k):]),mask);row=(cost+local,newPath,mask)
     if key not in nextStates or row[0]<nextStates[key][0]:nextStates[key]=row
   if not nextStates:return None
   # Bound search work while preserving multiple recent-event histories and entry coverage.
   states=sorted(nextStates.values(),key=lambda x:(-x[2].bit_count(),x[0]))[:512]
  complete=[s for s in states if s[2]==needed and (animationScope!='active-speaker-only' or (s[1] and runIds[s[1][-1]]==len(runs)-1)) and (not s[1] or runIds[s[1][-1]]!=len(runs)-1 or runs[-1][1]-event_onset_seconds(s[1][-1]/fps)<=maxGap+1e-6)]
  return min(complete,key=lambda x:x[0])[1] if complete else None
 chosen=place(target)
 # Do not reduce the target after a search failure and claim success.
 chosen=chosen or [];events=[]
 for i,f in enumerate(chosen):
  t=f/fps;start=t-closedCenter;close=start+b['closingSeconds'];opened=close+b['closedHoldSeconds'];end=start+b['nominalDurationSeconds'];bounds=[halfup(v*fps)+originFrame for v in [start,close,opened,end]]
  events.append({'id':group+'-blink-'+str(i+1),'role':role,'shotId':owners[f],'centerAudioSeconds':t,'centerGlobalSeconds':origin+t,'startGlobalSeconds':(bounds[0]/fps if boundaryClock=='quantized-frame-v1' else origin+start),'endGlobalSeconds':(bounds[3]/fps if boundaryClock=='quantized-frame-v1' else origin+end),'nominalDurationSeconds':b['nominalDurationSeconds'],'effectiveDurationSeconds':(bounds[3]-bounds[0])/fps,'phaseFrames':{'HALF-closing':[bounds[0],bounds[1]],'CLOSED':[bounds[1],bounds[2]],'HALF-opening':[bounds[2],bounds[3]]},'defaultOutsideEvent':'OPEN'})
 for s in shots:s['blinkEventIds']=[e['id'] for e in events if e['shotId']==s['id']]
 entryChecks=[{'shotId':sid,'startWithinSeconds':deadline-left,'met':any(e['shotId']==sid and left-1e-6<=e['startGlobalSeconds']-origin<=deadline+1e-6 for e in events)} for sid,left,deadline in required]
 runChecks=[]
 if animationScope=='active-speaker-only':
  for left,right in runs:
   es=[e for e in events if left-1e-6<=e['startGlobalSeconds']-origin and e['endGlobalSeconds']-origin<=right+1e-6]
   runChecks.append({'visibleRange':[left,right],'eventCount':len(es),'firstWithinOneSecond':bool(es) and es[0]['startGlobalSeconds']-origin-left<=1+1e-6,'tailWithinMaximumInterval':bool(es) and right-(es[-1]['startGlobalSeconds']-origin)<=maxGap+1e-6})
 status='planned' if len(events)==target and all(x['met'] for x in entryChecks) and all(x['firstWithinOneSecond'] and x['tailWithinMaximumInterval'] for x in runChecks) else 'unmet-target-requires-timeline-review'
 return {'schemaVersion':1,'eventBoundaryClock':boundaryClock,'role':role,'continuityGroup':group,'policy':str(policy_path.resolve()),'policySha256':sha(policy_path),'activity':activity,'facialAnimationScope':animationScope,'roleCadenceProfile':roleProfile,'coPresentRoles':cast,'effectiveFirstCenterWindowSeconds':[firstMin,firstMax],'otherRoleBlinkPlans':config.get('otherRoleBlinkPlans',[]),'effectiveBlinkPolicy':b,'listenerEntryChecks':entryChecks,'clockMode':b['clockMode'],'timelineOriginSeconds':origin,'timelineOriginFrame':originFrame,'fps':fps,'sourceAudio':source,'audioDurationSeconds':duration,'visibleDurationSeconds':visible,'visibilityRuns':runs,'estimatedCountFromAudio':rawAudio,'estimatedCountFromVisibility':rawVisible,'placementCapacityUpperBound':placementCapacityUpperBound,'minimumVisibleCoverageCount':minimumCoverageCount,'perRunEntryTailCapacityUpperBounds':runCapacityBounds if animationScope=='active-speaker-only' and runs else [],'capacityBasis':'Pre-search intersection of legal candidate packing and per-run entry/tail-constrained maximum capacity under unchanged onset spacing. Upper bound ignores cross-run extra constraints; selected plan must independently satisfy all hard constraints. No post-failure target reduction.','visibleRunChecks':runChecks,'targetVisibleCount':target,'plannedVisibleCount':len(events),'status':status,'seed':seed,'cutSeconds':cuts,'emphasisWindows':stress,'pauseWindows':pauses,'previousBlinkGlobalSeconds':prev,'previousBlinksGlobalSeconds':history,'lastBlinkGlobalSeconds':events[-1]['centerGlobalSeconds'] if events else prev,'lastTwoBlinkGlobalSeconds':(history+[e['centerGlobalSeconds'] for e in events])[-2:],'events':events,'shots':shots,'limits':'Production cadence preset, not a physiological optimum. Exact counts depend on visibility/cuts/semantic exclusions. Quantized frames and actual normal-speed performance must be reviewed. No C1 approval implied.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--policy',type=Path,default=Path(__file__).resolve().parents[1]/'rules/facial-performance-defaults.json');a=p.parse_args();result=plan(json.loads(a.config.read_text()),a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:result[k] for k in ['role','audioDurationSeconds','estimatedCountFromAudio','targetVisibleCount','plannedVisibleCount','status']},ensure_ascii=False))
if __name__=='__main__':main()
