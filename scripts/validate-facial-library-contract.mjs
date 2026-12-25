#!/usr/bin/env node
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,isAbsolute} from 'node:path';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {blinkPlanErrors} from './blink-plan-check.mjs';
const args=process.argv.slice(2);const val=k=>args[args.indexOf(k)+1];
if(!args.includes('--contract')){console.error('Usage: --contract project.json [--report report.json]');process.exit(2)}
const input=resolve(val('--contract'));const base=dirname(input);const errors=[];const checked=[];const blinkChecked=[];const continuityRecords=new Map();
const check=(ok,message)=>{if(!ok)errors.push(message)};const sha=p=>createHash('sha256').update(readFileSync(p)).digest('hex');const file=p=>isAbsolute(p)?p:resolve(base,p);
const finitePoint=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite);
function matrix(m,label,orientation=null){
 const ok=Array.isArray(m)&&m.length===3&&m.every(r=>Array.isArray(r)&&r.length===3&&r.every(Number.isFinite));check(ok,label+': invalid matrix');if(!ok)return false;
 check(Math.abs(m[2][0])+Math.abs(m[2][1])+Math.abs(m[2][2]-1)<1e-8,label+': invalid homogeneous row');
 const size=Math.hypot(m[0][0],m[1][0]);check(size>0,label+': zero scale');const mirrored=orientation?.horizontalMirror===true;check((mirrored?Math.abs(m[0][0]+m[1][1])+Math.abs(m[0][1]-m[1][0]):Math.abs(m[0][0]-m[1][1])+Math.abs(m[0][1]+m[1][0]))<1e-7*Math.max(1,size),label+': not one uniform signed similarity');check((m[0][0]*m[1][1]-m[0][1]*m[1][0])*(mirrored?-1:1)>0,label+': mirror decision/singular transform mismatch');return true;
}
const apply=(m,p)=>[m[0][0]*p[0]+m[0][1]*p[1]+m[0][2],m[1][0]*p[0]+m[1][1]*p[1]+m[1][2]];
function refs(m,source,target,label){
 for(const side of ['left','right']){check(finitePoint(source?.[side])&&finitePoint(target?.[side]),label+': missing '+side+' reference');if(finitePoint(source?.[side])&&finitePoint(target?.[side])){const q=apply(m,source[side]);check(Math.hypot(q[0]-target[side][0],q[1]-target[side][1])<=.01,label+': reference fit exceeds arithmetic tolerance .01px')}}
}
function images(group,names,label,expected){
 const canvases=[];check(group.states&&typeof group.states==='object',label+': states missing');
 for(const state of names){
  const rec=group.states?.[state];if(!rec){errors.push(label+': state missing '+state);continue}
  check(rec.transformRef===label.split(':').at(-1)+'.matrix3x3',label+'/'+state+': not shared transform');
  check(!['matrix3x3','scale','rotation','offset','anchorOffset'].some(k=>k in rec),label+'/'+state+': per-state transform override forbidden');
  try {const path=file(rec.file);check(sha(path)===rec.sha256,label+'/'+state+': PNG hash mismatch');const png=readFileSync(path);check(png.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])),label+'/'+state+': not PNG');check(png[25]===6,label+'/'+state+': PNG must be RGBA');const canvas=[png.readUInt32BE(16),png.readUInt32BE(20)];canvases.push(canvas.join('x'));
   if(expected?.[state]){check(rec.sha256===expected[state].sha256,label+'/'+state+': not geometry-bound asset');check(canvas[0]===expected[state].canvasPixels[0]&&canvas[1]===expected[state].canvasPixels[1],label+'/'+state+': canvas differs from geometry')}
   checked.push({label,state,file:path,sha256:sha(path),canvas});
  }catch(e){errors.push(label+'/'+state+': '+e.message)}
 }
 check(new Set(canvases).size===1,label+': unequal state canvases');
}
function compactness(shot,eyes,label){
 let required;
 try{if(shot.registration?.file)required=JSON.parse(readFileSync(file(shot.registration.file),'utf8')).eyeSharedCompactness;}catch(e){errors.push(label+': compactness registration binding '+e.message)}
 const c=eyes.sharedCompactness;if(required)check(JSON.stringify(c)===JSON.stringify(required),label+': actual registration shared compactness missing/drifted');
 if(!c)return;
 check(c.mode==='shared-uniform-about-outer-canthi'&&c.sharedAcrossStates===true,label+': unsupported compactness mode');
 check(Number.isFinite(c.factor)&&c.factor>0&&c.factor<=1,label+': invalid common compactness');
 check(!['leftFactor','rightFactor','leftTarget','rightTarget','stateOverrides'].some(k=>k in c),label+': independent eye/state compactness forbidden');
 try{const d=c.userDecision;check(sha(file(d.file))===d.sha256,label+': compactness decision hash changed');const decision=JSON.parse(readFileSync(file(d.file),'utf8'));check(((decision.accepted===true&&decision.answer==='采用共用比例校正')||(decision.authorization==='user-requested-eye-size-correction'&&Boolean(decision.userQuote)&&Boolean(decision.measurementBasis))),label+': shared compactness approval absent');check(Math.abs(decision.factor-c.factor)<1e-12,label+': common factor differs from approved data');check(JSON.stringify(decision.sourceReferences)===JSON.stringify([eyes.sourceReferences.left,eyes.sourceReferences.right]),label+': compactness source corners changed');}catch(e){errors.push(label+': '+e.message)}
 for(const state of ['OPEN','HALF','CLOSED'])check(JSON.stringify(eyes.states?.[state]?.transformChain)===JSON.stringify(['eyes.sharedCompactness','eyes.matrix3x3']),label+'/'+state+': common compactness chain missing/overridden');
}
function blink(shot,eyes,label){
 const b=eyes.blink;check(b,label+': blink plan binding missing');if(!b)return;
 try{const path=file(b.plan);check(sha(path)===b.sha256,label+': blink plan hash mismatch');const plan=JSON.parse(readFileSync(path,'utf8'));
  check(plan.role===shot.role&&plan.continuityGroup===b.continuityGroup,label+': blink role/continuity mismatch');
  check(plan.clockMode==='role-global-audio-clock'&&b.clockMode===plan.clockMode&&b.resetAtShotStart===false,label+': per-shot blink reset forbidden');
  check(plan.timelineOriginFrame===b.timelineOriginFrame,label+': blink origin frame changed');check(plan.status==='planned',label+': blink target count remains unmet');
  check(plan.sourceAudio?.authority==='frozen'&&plan.sourceAudio?.path,label+': frozen source audio required for performance stage');
  if(plan.sourceAudio?.path)check(sha(plan.sourceAudio.path)===plan.sourceAudio.sha256,label+': blink audio changed');
  check(sha(plan.policy)===plan.policySha256,label+': blink policy changed');
  for(const error of blinkPlanErrors(plan))check(false,label+': '+error);
  const planned=plan.shots?.filter(x=>x.id===shot.id)??[];let physicalView=shot.view;
  if(planned.length===1&&planned[0].view!==shot.view){
   // Library orientation is not the physical-view enum. Resolve only through
   // the same complete, approved derivation used by the anatomy consumer.
   const tool=resolve(dirname(fileURLToPath(import.meta.url)),'mother_view_baseline.py');
   const run=spawnSync(process.env.COMIC_PYTHON??'python3',[tool,'--contract',input,'--shot',shot.id],{encoding:'utf8'});let traced;try{traced=JSON.parse(run.stdout)}catch{}
   if(run.status===0&&traced?.passed===true&&traced.role===shot.role&&traced.geometrySha256===shot.mouth?.geometrySha256&&traced.orientationVariant===shot.view&&traced.signedReflectionApplied===true&&traced.basis==='traced-existing-approved-mirror;not-new-observation-or-same-pose-approval')physicalView=traced.sourceView;
  }
  check(planned.length===1&&['front','three-quarter'].includes(physicalView)&&planned[0].view===physicalView,label+': shot/view absent from continuous blink plan (no matching physical view or verified derivation)');
  const key=shot.role+'|'+b.continuityGroup;const fingerprint=[b.sha256,b.timelineOriginFrame,plan.sourceAudio?.sha256].join('|');if(continuityRecords.has(key))check(continuityRecords.get(key)===fingerprint,label+': same role/group uses inconsistent blink clock');else continuityRecords.set(key,fingerprint);
  blinkChecked.push({shot:shot.id,role:shot.role,plan:path,sha256:sha(path),count:plan.plannedVisibleCount});
 }catch(e){errors.push(label+': '+e.message)}
}
try {
 const data=JSON.parse(readFileSync(input,'utf8'));
 if((data.stage??'performance')==='performance' && (data.anatomyReviewRequired===true || (data.shots??[]).some(s=>s.anatomyReviewRequired===true))){
  check(args.includes('--report'),'anatomyReviewRequired needs an explicit --report path');
  if(args.includes('--report')){
   const anatomyReport=resolve(val('--report')).replace(/\.json$/,'')+'.anatomy.json';
   const tool=resolve(dirname(fileURLToPath(import.meta.url)),'validate-scene-anatomy.py');
   const run=spawnSync(process.env.COMIC_PYTHON??'python3',[tool,'--contract',input,'--report',anatomyReport],{encoding:'utf8'});
   if(run.status!==0){
    try{const audit=JSON.parse(readFileSync(anatomyReport,'utf8'));for(const error of audit.errors??[])errors.push('anatomy: '+error)}catch(e){errors.push('anatomy preflight failed: '+(run.error?.message??run.stderr??e.message))}
    check(false,'required anatomical review did not pass');
   }
  }
 }
 const stage=data.stage??'performance';check(['static','performance'].includes(stage),'invalid stage');check(data.schemaVersion===1,'schemaVersion must be 1');check(Array.isArray(data.shots)&&data.shots.length>0,'shots missing');const ids=new Set();
 for(const shot of data.shots??[]){
  check(shot.id&&!ids.has(shot.id),'shot ID missing/duplicate');ids.add(shot.id);check(shot.role&&shot.view,shot.id+': role/view missing');check(Array.isArray(shot.scope)&&shot.scope.length>0&&shot.scope.every(x=>['mouth','eyes'].includes(x)),shot.id+': explicit feature scope missing');
  if(shot.scope?.includes('mouth')){
   const g=shot.mouth;const label=shot.id+':mouth';check(g,label+': config missing');if(g){
    try {const gp=file(g.geometry);check(sha(gp)===g.geometrySha256,label+': geometry hash mismatch');const meta=JSON.parse(readFileSync(gp,'utf8'));let viewMatches=meta.view===shot.view;
     if(!viewMatches&&meta.role===shot.role){
      const tool=resolve(dirname(fileURLToPath(import.meta.url)),'mother_view_baseline.py');
      const run=spawnSync(process.env.COMIC_PYTHON??'python3',[tool,'--contract',input,'--shot',shot.id],{encoding:'utf8'});let traced;try{traced=JSON.parse(run.stdout)}catch{}
      viewMatches=run.status===0&&traced?.passed===true&&traced.role===shot.role&&traced.geometrySha256===g.geometrySha256&&traced.sourceView===meta.view&&traced.orientationVariant===shot.view&&traced.signedReflectionApplied===true&&traced.basis==='traced-existing-approved-mirror;not-new-observation-or-same-pose-approval';
     }
     check(meta.role===shot.role&&viewMatches,label+': role/view mismatch (no verified approved derivation)');check(g.bakedOffsetsAppliedAgain===false,label+': baked offsets must not be reapplied');check(!g.hairMatrix&&!g.hairTransform&&!g.separateHair,label+': separate hair transform forbidden');
     if(meta.faceProportionsSha256){const fp=isAbsolute(meta.sourceFaceProportions)?meta.sourceFaceProportions:resolve(dirname(gp),meta.sourceFaceProportions);check(sha(fp)===meta.faceProportionsSha256,label+': master proportion data changed')}
     if(shot.sourceCornerInkAuditRequired===true){
      const rec=shot.sourceCornerInkAudit;check(rec?.file&&rec?.sha256,label+': source-corner ink audit missing');
      if(rec?.file){const ap=file(rec.file);check(sha(ap)===rec.sha256,label+': source-corner ink audit hash changed');const audit=JSON.parse(readFileSync(ap,'utf8'));check(audit.passed===true&&audit.geometrySha256===g.geometrySha256,label+': source-corner ink audit failed/stale');
       for(const state of ['REST','MBP','AH','EE','O','U'])for(const side of ['Left','Right']){const row=audit.rows?.find(x=>x.state===state&&x.side===side);check(row?.supported===true&&row?.sha256===meta.states[state].sha256,label+'/'+state+'/'+side+': source-corner ink evidence missing/stale');}
      }
     }
     if(g.orientation)check(shot.originalReferenceGuideRequired===true,label+': signed mouth orientation needs original-guide validation');if(matrix(g.matrix3x3,label,g.orientation)){const rest=meta.states[meta.restState];const mirror=g.orientation?.horizontalMirror===true;refs(g.matrix3x3,{left:mirror?rest.mouthRight:rest.mouthLeft,right:mirror?rest.mouthLeft:rest.mouthRight},g.targetCorners,label)}
     images(g,['REST','MBP','AH','EE','O','U'],label,meta.states);
    }catch(e){errors.push(label+': '+e.message)}
   }
  }
  if(shot.scope?.includes('eyes')){
   const g=shot.eyes;const label=shot.id+':eyes';check(g,label+': config missing');if(g){if(matrix(g.matrix3x3,label))refs(g.matrix3x3,g.sourceReferences,g.targetReferences,label);check(!g.leftEyeMatrix&&!g.rightEyeMatrix,label+': independent eye transforms forbidden');images(g,['OPEN','HALF','CLOSED'],label);
    try{const raw=readFileSync(file(g.states.OPEN.file));const w=raw.readUInt32BE(16),h=raw.readUInt32BE(20);for(const side of ['left','right']){const p=g.sourceReferences[side];check(finitePoint(p)&&p[0]>=0&&p[0]<w&&p[1]>=0&&p[1]<h,label+': source '+side+' reference outside actual OPEN canvas '+w+'x'+h);}}catch(e){errors.push(label+': source-reference canvas check '+e.message)}
    compactness(shot,g,label);if(stage==='performance')blink(shot,g,label)}
  }
 }
}catch(e){errors.push(e.message)}
const result={passed:errors.length===0,contract:input,errors,checked,blinkChecked,limits:'Verifies file/hash/canvas, common transform and arithmetic only. Does not establish anatomical point accuracy, natural scene fit, eye-glasses masking, speech timing or C1.'};
if(args.includes('--report')){const out=resolve(val('--report'));mkdirSync(dirname(out),{recursive:true});writeFileSync(out,JSON.stringify(result,null,2)+'\n')}
console.log(JSON.stringify(result,null,2));process.exitCode=result.passed?0:1;
