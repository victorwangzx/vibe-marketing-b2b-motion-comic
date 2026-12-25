import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {requirePublishingPackage} from './publishing-package.mjs';
import {validateClock} from './work-item-clock.mjs';

export const LEGACY_PHASES=['planning','scene','audio','animation','copy-cover','delivery'];
export const PRODUCTION_PHASES=['planning','script','audio','scene','animation','video-delivery','copy-cover','delivery'];
export const ALL_PHASES=new Set([...PRODUCTION_PHASES,'repair']);
export const OUTPUTS={
 planning:['storyPlan'],script:['dialogueScript','voiceoverScript','captionScript'],
 audio:['speechMaster','speechTiming'],scene:['resourceSelection','environmentPlan','heroShot','shotImages'],
 animation:['videoMaster'],'video-delivery':['videoDelivery'],
 'copy-cover':['postCopy','portraitCover','landscapeCover'],delivery:['deliveryManifest','efficiencyReport'],
};
export const sequenceFor=state=>state.schemaVersion===2?PRODUCTION_PHASES:LEGACY_PHASES;
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
export function inspectStoryApproval(state,stateFile){
 if(state.workflowMode==='single-phase')return {passed:true,errors:[],scope:'Explicit single-phase task; no new full-story approval imposed.'};
 if(state.schemaVersion!==2)return {passed:true,errors:[]};
 const errors=[],a=state.storyApproval,b=state.productionOutputs?.planning?.storyPlan;
 if(a?.status!=='user-confirmed'||a?.actor!=='user'||typeof a?.evidence!=='string'||!a.evidence.trim())errors.push('Story requires explicit confirmation by the user; QA, topic selection and automatic continuation cannot approve it.');
 const base=path.dirname(path.resolve(stateFile));
 if(!a?.file||!a?.sha256||!b?.file||!b?.sha256)errors.push('Story approval must bind the actual story file and SHA.');
 else {const f=path.resolve(base,a.file);if(path.resolve(base,b.file)!==f||a.sha256!==b.sha256||!fs.existsSync(f)||sha(f)!==a.sha256)errors.push('Story approval is stale or binds a different story.');}
 if(state.storyReview?.productionAllowed===false)errors.push('Current story revision is not approved for downstream production.');
 return {passed:errors.length===0,errors};
}
export function inspectVoiceoverScript(file){
 const text=fs.readFileSync(file,'utf8'),errors=[];
 const sections=[...text.matchAll(/^## (D\d+)｜[^\n]*\n([\s\S]*?)(?=^## |$(?![\s\S]))/gm)];
 if(!sections.length)errors.push('Voiceover script requires per-turn visible production design.');
 const labels=['实际朗读文字','说话意图','逐句重音','多音字','轻声','气口示意','接话','检查状态'];
 for(const [,id,body] of sections){for(const label of labels)if(!body.includes(label))errors.push(id+': missing visible '+label);
  const rows=[...body.matchAll(/- 第\d+句：(.*?)\n  主重音：(.*?)。(.*?)(?=\n|$)/g)];
  if(!rows.length)errors.push(id+': sentence-level word/phrase stress missing');
  for(const [,sentence,main,tail] of rows){const secondary=tail.match(/次重音：(.*?)。/);for(const phrase of [...main.split('、'),...(secondary?secondary[1].split('、'):[])])if(!phrase||!sentence.includes(phrase)||phrase===sentence)errors.push(id+': stress must be an exact word/phrase within its sentence');}
 }
 return {passed:!errors.length,errors,scope:'Visible draft completeness and stress text binding only; not listening or naturalness acceptance.'};
}
export function inspectProductionOutputs(state,phase,stateFile){
 if(state.schemaVersion!==2)return {passed:true,scope:'Legacy state retains its approved workflow; no retroactive migration.'};
 const errors=[],base=path.dirname(path.resolve(stateFile));
 const approval=inspectStoryApproval(state,stateFile);if(!approval.passed)errors.push(...approval.errors);
 if(Math.max(state.executionPolicyVersion??1,state.requiredFeatureAcceptanceVersion??1)>=2){
  try{
   const b=phase==='copy-cover'?state.publishingPackage:phase==='animation'?state.featureVisualReview:null;
   if(['copy-cover','animation'].includes(phase)){
    if(!b?.file||!b.sha256)throw Error('Missing actual '+(phase==='copy-cover'?'publishing package':'feature visual review'));
    const f=path.resolve(base,b.file);if(sha(f)!==b.sha256)throw Error('Acceptance evidence changed');
    if(phase==='copy-cover'){
     const checked=requirePublishingPackage(f);if(checked.postCount!==(state.publishingScope?.postCount??1))throw Error('Published post count differs from user scope');
    }else{
     const review=JSON.parse(fs.readFileSync(f));
     if(review.video?.sha256!==state.productionOutputs?.animation?.videoMaster?.sha256)throw Error('Face review binds another movie');
     const sample=state.featureSamplePlan;if(!sample?.file||sample.sha256!==review.samplePlan?.sha256||path.resolve(base,sample.file)!==path.resolve(path.dirname(f),review.samplePlan?.file??''))throw Error('Face review differs from the frozen project sample plan');
     if(!state.validationPython)throw Error('Explicit existing image-check Python required');
     const result=spawnSync(state.validationPython,[fileURLToPath(new URL('./feature_visual_review.py',import.meta.url)),'--input',f],{encoding:'utf8'});if(result.status!==0)throw Error(result.stderr||'Actual face review failed');
    }
   }
  }catch(e){errors.push(e.message);}
 }
 const timing=validateClock(state,stateFile,phase);if(!timing.passed)errors.push(...timing.errors);
 for(const name of OUTPUTS[phase]??[]){
  const b=state.productionOutputs?.[phase]?.[name];
  if(!b?.file||!b.sha256){errors.push(`Production handoff missing ${phase}.${name}`);continue;}
  const f=path.resolve(base,b.file);
  if(!fs.existsSync(f)||!fs.statSync(f).isFile()||fs.statSync(f).size===0){errors.push(`Production artifact missing/empty: ${name}`);continue;}
  if(sha(f)!==b.sha256)errors.push(`Production artifact changed: ${name}`);
  if(/^(rejected|withdrawn|superseded)/.test(b.useStatus??''))errors.push(`Production artifact inactive: ${name}`);
  if(phase==='video-delivery'){
   try{
    const r=JSON.parse(fs.readFileSync(f,'utf8')),v=r.video;
    const vf=path.resolve(path.dirname(f),v?.file??'');
    const master=state.productionOutputs?.animation?.videoMaster;
    if(!r.deliveredAt||!r.shareLink||!v?.sha256||!fs.existsSync(vf)||sha(vf)!==v.sha256||v.sha256!==master?.sha256)errors.push('Deliver the actual completed video before copy-cover; receipt must bind the same movie and supplied link.');
    const acc=state.deliveryAcceptance||r.deliveryAcceptance;
    if(!acc?.file||!acc?.sha256)errors.push('video-delivery requires deliveryAcceptance report from accept-delivery (independent of registration anchors).');
    else{
     const af=path.resolve(base,acc.file);
     if(!fs.existsSync(af)||sha(af)!==acc.sha256)errors.push('deliveryAcceptance report missing or changed');
     else{
      const ar=JSON.parse(fs.readFileSync(af,'utf8'));
      if(ar.passed!==true)errors.push('deliveryAcceptance failed; do not deliver. See '+acc.file);
      if(ar.mp4?.sha256&&ar.mp4.sha256!==v.sha256)errors.push('deliveryAcceptance bound a different mp4 than the delivery receipt');
      if(Array.isArray(ar.forbidden)&&!ar.forbidden.includes('notes/registration/*.json'))errors.push('deliveryAcceptance must declare registration anchors forbidden');
     }
    }
   }catch(e){errors.push(e.message||'Invalid actual video-delivery receipt');}
  }
 }
 return {passed:errors.length===0,errors,scope:'Production file/hash/sequence readiness only. Does not judge story, speech, identity, naturalness or certify QA.'};
}
