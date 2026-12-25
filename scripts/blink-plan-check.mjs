import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
// Recheck actual exported event frames; never accept only a writer's status flag.
export function blinkPlanErrors(plan) {
 const errors=[];const check=(ok,why)=>{if(!ok)errors.push(why)};
 const policy=JSON.parse(readFileSync(plan.policy,'utf8'));
 if(Number(policy.version)<2)return errors; // Preserve unchanged historical exact-shot scope.
 const activity=plan.activity??policy.defaultActivity;let b={...policy.blink,...policy.activityProfiles?.[activity]};
 if(policy.roleCadencePolicy){let profile=policy.roleCadences?.[plan.role];if(!profile){const bytes=createHash('sha256').update(plan.role).digest('hex');profile={meanIntervalSeconds:Math.round((2.15+.7*parseInt(bytes.slice(0,8),16)/0xffffffff)*1000)/1000,intervalJitterSeconds:.12,basis:'stable-role-id-hash'};}check(JSON.stringify(plan.roleCadenceProfile)===JSON.stringify(profile),'role-specific cadence profile missing/stale');b={...b,meanIntervalSeconds:profile.meanIntervalSeconds};}
 check(JSON.stringify(plan.effectiveBlinkPolicy)===JSON.stringify(b),'effective context policy differs from bound authority');
 check(plan.status==='planned','blink planning requirements remain unmet');
 const fps=plan.fps,origin=plan.timelineOriginFrame,events=plan.events??[];
 const frameClock=plan.eventBoundaryClock==='quantized-frame-v1';
 const halfup=x=>Math.floor(x+.5);
 const onset=(f,c)=>frameClock?halfup(f-c*fps)/fps:f/fps-c;
 const offset=(f,a)=>frameClock?halfup(f+a*fps)/fps:f/fps+a;
 const expected=Math.floor(plan.visibleDurationSeconds/b.meanIntervalSeconds+.5);
 check(plan.estimatedCountFromVisibility===expected,'visible count estimate uses stale frequency');
 let first=plan.effectiveFirstCenterWindowSeconds?.[0]??(b.firstBlinkWindowSeconds[0]+(plan.visibilityRuns?.[0]?.[0]??0));
 if(plan.previousBlinkGlobalSeconds!=null)first=Math.max(b.headTailHoldSeconds+b.closingSeconds+b.closedHoldSeconds/2,b.intervalRangeSeconds[0]-(plan.timelineOriginSeconds-plan.previousBlinkGlobalSeconds));
 const after=b.nominalDurationSeconds-b.closingSeconds-b.closedHoldSeconds/2;
 const capacity=Math.max(0,1+Math.floor((plan.audioDurationSeconds-b.headTailHoldSeconds-after-first)/b.intervalRangeSeconds[0]));
 const required=(plan.shots??[]).filter(s=>plan.facialAnimationScope!=='active-speaker-only'&&s.visible!==false&&s.activity==='listening');
 if(plan.facialAnimationScope==='active-speaker-only')for(const e of events)check(plan.shots.some(s=>s.id===e.shotId&&s.activity!=='listening'),'unauthorized listener facial event');
 let budget=plan.audioDurationSeconds<b.shortGroupNoBlinkBelowSeconds&&plan.previousBlinkGlobalSeconds==null?0:Math.min(expected,capacity);
 if(plan.previousBlinkGlobalSeconds!=null&&budget===0&&plan.visibleDurationSeconds>=2&&plan.timelineOriginSeconds-plan.previousBlinkGlobalSeconds>=b.intervalRangeSeconds[0])budget=Math.min(1,capacity);
 const legalCapacityMode=plan.facialAnimationScope==='active-speaker-only'&&Number.isInteger(plan.placementCapacityUpperBound);
 if(legalCapacityMode){
  const center=b.closingSeconds+b.closedHoldSeconds/2,after=b.nominalDurationSeconds-center;
  const visible=(plan.shots??[]).filter(s=>s.visible!==false&&s.activity==='speaking');
  const candidates=[];
  for(let f=Math.ceil((b.headTailHoldSeconds+center)*fps);f<=Math.floor((plan.audioDurationSeconds-b.headTailHoldSeconds-after)*fps);f++){
   const a=onset(f,center),z=offset(f,after);
   if(!visible.some(s=>a>=s.startSeconds-1e-8&&z<=s.endSeconds+1e-8))continue;
   if((plan.cutSeconds??[]).some(c=>a<c+b.cutAvoidSeconds-1e-8&&z>c-b.cutAvoidSeconds+1e-8))continue;
   if((plan.emphasisWindows??[]).some(([l,r])=>a<r+b.emphasisAvoidSeconds-1e-8&&z>l-b.emphasisAvoidSeconds+1e-8))continue;
   candidates.push(f);
  }
  const packing=[];for(const f of candidates)if(!packing.length||(f-packing.at(-1))/fps>=b.intervalRangeSeconds[0]-1e-8)packing.push(f);
  let actualCapacity=packing.length;
  budget=Math.min(budget,packing.length);
  if(policy.blink.minimumVisibleCoverageBudget===true){
   let minimum=0,feasible=true;const runCapacities=[];
   for(const [ri,[left,right]] of (plan.visibilityRuns??[]).entries()){
    const fs=candidates.filter(f=>onset(f,center)>=left-1e-8&&offset(f,after)<=right+1e-8),dp=new Map(),maximums=new Map();
    for(const f of fs){
     const t=f/fps,entry=onset(f,center)<=left+1+1e-6&&(ri!==0||plan.previousBlinkGlobalSeconds!=null||(t>=plan.effectiveFirstCenterWindowSeconds[0]-1e-8&&t<=plan.effectiveFirstCenterWindowSeconds[1]+1e-8));
     const options=[...dp].filter(([g])=>(f-g)/fps>=b.intervalRangeSeconds[0]-1e-6&&(f-g)/fps<=b.intervalRangeSeconds[1]+1e-6).map(([,n])=>n+1);
     if(entry)options.push(1);if(options.length){dp.set(f,Math.min(...options));const maxOptions=[...maximums].filter(([g])=>(f-g)/fps>=b.intervalRangeSeconds[0]-1e-6&&(f-g)/fps<=b.intervalRangeSeconds[1]+1e-6).map(([,n])=>n+1);if(entry)maxOptions.push(1);maximums.set(f,Math.max(...maxOptions));}
    }
    const ends=[...dp].filter(([f])=>right-onset(f,center)<=b.intervalRangeSeconds[1]+1e-6).map(([,n])=>n);
    if(!ends.length){feasible=false;break;}minimum+=Math.min(...ends);runCapacities.push(Math.max(...[...maximums].filter(([f])=>right-onset(f,center)<=b.intervalRangeSeconds[1]+1e-6).map(([,n])=>n)));
   }
   const requiredMinimum=feasible?minimum:null;
   check(plan.minimumVisibleCoverageCount===requiredMinimum,'minimum legal visibility coverage changed');
   if(requiredMinimum!==null){if(Array.isArray(plan.perRunEntryTailCapacityUpperBounds)){check(JSON.stringify(plan.perRunEntryTailCapacityUpperBounds)===JSON.stringify(runCapacities),'per-run entry/tail capacity changed');actualCapacity=Math.min(actualCapacity,runCapacities.reduce((a,b)=>a+b,0));budget=Math.min(budget,actualCapacity);}budget=Math.max(budget,requiredMinimum);}
  }
  check(plan.placementCapacityUpperBound===actualCapacity,'actual visible legal-candidate capacity changed');
 }
 budget=Math.max(budget,required.length);
 check(plan.targetVisibleCount===budget,'target count changed from context/visibility budget');
 check(events.length===budget&&plan.plannedVisibleCount===events.length,'actual event count does not satisfy budget');
 for(const e of events){
  const span=e.phaseFrames;check(span&&Object.values(span).every(r=>r.length===2&&Number.isInteger(r[0])&&Number.isInteger(r[1])&&r[1]>r[0]),'invalid blink exposure frames');
  if(!span)continue;
  const start=(span['HALF-closing'][0]-origin)/fps,end=(span['HALF-opening'][1]-origin)/fps;
  const own=plan.shots.find(s=>s.id===e.shotId);check(own&&start>=own.startSeconds-1/fps&&end<=own.endSeconds+1/fps,'blink escaped visible shot');
  check(Math.abs((end-start)-b.nominalDurationSeconds)<=1/fps+.001,'blink duration differs from authority');
  if(legalCapacityMode){check(!(plan.cutSeconds??[]).some(c=>start<c+b.cutAvoidSeconds-1e-8&&end>c-b.cutAvoidSeconds+1e-8),'actual blink intersects cut protection');check(!(plan.emphasisWindows??[]).some(([l,r])=>start<r+b.emphasisAvoidSeconds-1e-8&&end>l-b.emphasisAvoidSeconds+1e-8),'actual blink intersects stress protection');}
 }
 const centers=[...(plan.previousBlinksGlobalSeconds??(plan.previousBlinkGlobalSeconds==null?[]:[plan.previousBlinkGlobalSeconds])),...events.map(e=>e.centerGlobalSeconds)];
 for(let i=1;i<centers.length;i++)check(centers[i]-centers[i-1]>=b.intervalRangeSeconds[0]-1e-6,'too-dense blink interval');
 for(let i=1;i<events.length;i++){const x=events[i-1],y=events[i];if((plan.visibilityRuns??[]).some(r=>x.centerGlobalSeconds-plan.timelineOriginSeconds>=r[0]&&y.centerGlobalSeconds-plan.timelineOriginSeconds<=r[1]))check(y.centerGlobalSeconds-x.centerGlobalSeconds<=b.intervalRangeSeconds[1]+1e-6,'blink interval exceeds3seconds');}
 if(events.length&&plan.previousBlinkGlobalSeconds==null)check(events[0].startGlobalSeconds-plan.timelineOriginSeconds-(plan.visibilityRuns?.[0]?.[0]??0)<=1,'first blink later than1second');
 for(let i=b.maxBlinksPerRollingWindow;i<centers.length;i++)check(centers[i]-centers[i-b.maxBlinksPerRollingWindow]>=b.rollingWindowSeconds-1e-6,'rolling blink budget exceeded');
 for(const run of plan.visibilityRuns??[]){const es=events.filter(e=>e.startGlobalSeconds-plan.timelineOriginSeconds>=run[0]-1e-6&&e.endGlobalSeconds-plan.timelineOriginSeconds<=run[1]+1e-6);if(es.length){const last=es.at(-1);check(run[1]-(last.phaseFrames['HALF-closing'][0]-origin)/fps<=b.intervalRangeSeconds[1]+1/fps,'visible tail exceeds3-second cadence');}}
 if(legalCapacityMode)for(const [l,r] of plan.visibilityRuns??[]){const es=events.filter(e=>(e.phaseFrames['HALF-closing'][0]-origin)/fps>=l-1e-8&&(e.phaseFrames['HALF-opening'][1]-origin)/fps<=r+1e-8);check(es.length>0,'whole visible run has no blink');if(es.length){check((es[0].phaseFrames['HALF-closing'][0]-origin)/fps-l<=1+1e-8,'visible re-entry first blink later than1second');check(r-(es.at(-1).phaseFrames['HALF-closing'][0]-origin)/fps<=b.intervalRangeSeconds[1]+1e-8,'visible tail exceeds maximum onset interval');}}
 for(const bound of plan.otherRoleBlinkPlans??[]){const bytes=readFileSync(bound.file);check(createHash('sha256').update(bytes).digest('hex')===bound.sha256,'other actor plan changed');const op=JSON.parse(bytes);if(policy.roleCadencePolicy)check(Math.abs(op.effectiveBlinkPolicy.meanIntervalSeconds-b.meanIntervalSeconds)>=policy.roleCadencePolicy.minimumDifferentMeanSeconds-1e-6,'coactors share same blink frequency baseline');check(op.sourceAudio.sha256===plan.sourceAudio.sha256&&op.timelineOriginFrame===origin,'other actor clock mismatch');for(const e of events)for(const other of op.events)check(Math.abs(e.startGlobalSeconds-other.startGlobalSeconds)>=b.multiActorMinimumOnsetSeparationSeconds-1e-6,'multiple actors blink together');}
 for(const s of required){const deadline=s.entryBlinkStartWithinSeconds??b.listenerFirstBlinkStartWithinSeconds;
  check(events.some(e=>e.shotId===s.id&&(e.phaseFrames['HALF-closing'][0]-origin)/fps>=s.startSeconds-1e-6&&(e.phaseFrames['HALF-closing'][0]-origin)/fps<=s.startSeconds+deadline+1e-6),'listener first-second event absent: '+s.id);}
 return errors;
}
