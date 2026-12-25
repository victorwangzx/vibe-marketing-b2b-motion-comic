#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {inspectVideoDesignLock} from './validate-video-design-shots.mjs';
import {shotIdentityErrors,sceneImagePath} from './shot-image-contract.mjs';
import {inspectSupportingSceneAsset} from './supporting-scene-asset.mjs';
import {compileCoverGenerationRequest} from './cover-generation-request.mjs';
import {compileFeatureSourceGenerationRequest} from './feature-source-generation-request.mjs';
import {compileVenueInsert} from './venue-insert-generation-request.mjs';
import {compileStoryScene} from './story-scene-request.mjs';

const argv=process.argv.slice(2);
const get=n=>{const i=argv.indexOf(n);return i>=0?argv[i+1]:null};
const input=get('--input'), output=get('--output');
if(!input||!output){console.error('Usage: node compile-generation-request.mjs --input <request.json> --output <compiled.json>');process.exit(2)}
const req=JSON.parse(fs.readFileSync(input,'utf8'));
if(req.workflowProfile==='news-story-v5'){try{const c=compileStoryScene(req,input);fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});fs.writeFileSync(output,JSON.stringify(c,null,2)+'\n');console.log(JSON.stringify({ok:true,classification:c.classification,shotId:c.shotId,referenceMethod:c.referenceMethod,imageInputs:c.actualImageInputs.length,qaPassed:false}));process.exit(0)}catch(e){console.error(e.message);process.exit(1)}}
if(req.kind==='venue-insert'){try{const c=compileVenueInsert(req,input);fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});fs.writeFileSync(output,JSON.stringify(c,null,2)+'\n');console.log(JSON.stringify({ok:true,kind:c.kind,shotId:c.shotId,uploadBytes:c.uploadBytes}));process.exit(0)}catch(e){console.error(e.message);process.exit(1)}}
if(req.kind==='facial-feature-source'){try{const c=compileFeatureSourceGenerationRequest(req,input);fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});fs.writeFileSync(output,JSON.stringify(c,null,2)+'\n');console.log(JSON.stringify({ok:true,kind:c.kind,sourceRole:c.sourceRole,uploadBytes:c.uploadBytes,productionUseAllowed:false}));process.exit(0)}catch(e){console.error(e.message);process.exit(1)}}
if(req.kind==='independent-cover'){try{const c=compileCoverGenerationRequest(req,input);fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});fs.writeFileSync(output,JSON.stringify(c,null,2)+'\n');console.log(JSON.stringify({ok:true,assetId:c.assetId,uploadBytes:c.uploadBytes}));process.exit(0)}catch(e){console.error(e.message);process.exit(1)}}
const errors=[];
const referenceRun=spawnSync(process.env.COMIC_PYTHON||'python3',[path.join(path.dirname(fileURLToPath(import.meta.url)),'validate-generation-references.py'),'--request',path.resolve(input)],{encoding:'utf8'});
let referenceAudit;try{referenceAudit=JSON.parse(referenceRun.stdout.trim())}catch{}
if(referenceRun.status!==0||!referenceAudit?.passed)errors.push(...(referenceAudit?.errors??['Generation reference policy failed']));
const heroEnvironmentOnly=referenceAudit?.passed&&['hero-environment-only','hero-environment-user-identity-master'].includes(referenceAudit.mode);
const selectedSpeakingOriginal=referenceAudit?.passed&&referenceAudit.mode==='layout-active-speaker-original';
const prepMaster=['layout-master','core-master'].includes(req.spatialStage)&&['LAYOUT-MASTER','CORE-MASTER'].includes(req.shotId);
if(!prepMaster) errors.push(...shotIdentityErrors(req.shotId));
if(!prepMaster&&req.sceneImage && req.sceneImage.replaceAll('\\','/')!==sceneImagePath(req.shotId)) errors.push('sceneImage must use '+sceneImagePath(req.shotId));
if(req.mode && /edit|inpaint|outpaint|variation/i.test(req.mode)) errors.push('Scene image requires independent full generation, not image repair');
if(!req.videoDesignLock) errors.push('missing videoDesignLock binding');
else {
  try {
    const designLock=path.resolve(path.dirname(path.resolve(input)),req.videoDesignLock);
    const designResult=inspectVideoDesignLock(designLock,{requiredShotIds:prepMaster?[]:[req.shotId]});
    if(!designResult.passed) errors.push(...designResult.errors.map(x=>`video design: ${x}`));
    if(req.spatialStage==='core-master' && designResult.openingContract){
      const mf=JSON.parse(fs.readFileSync(path.resolve(path.dirname(path.resolve(input)),req.spatialMasters.file),'utf8'));
      if(mf.coreMaster?.shotId!==designResult.openingContract.shotId) errors.push('hero must bind actual first design shot');
    }
    if(designResult.openingContract && (req.shotId===designResult.openingContract.shotId || req.spatialStage==='core-master')){
      for(const role of designResult.openingContract.speakingRoles) if(!req.visibleRoles?.includes(role)) errors.push('opening: generation request omits speaking role '+role);
    }
  } catch(e) { errors.push(`video design: ${e.message}`); }
}
if(req.minimalSceneRequired){
  const binding=req.minimalSceneBrief;
  if(!binding?.file||!fs.existsSync(binding.file)) errors.push('missing minimal scene design authority');
  else {
    const actual=crypto.createHash('sha256').update(fs.readFileSync(binding.file)).digest('hex');
    if(actual!==binding.sha256) errors.push('minimal scene brief SHA changed');
    const brief=JSON.parse(fs.readFileSync(binding.file,'utf8'));
    for(const key of ['requiredElements','excludedDecorativeElements','allowedShotVariables','userEvidence']) if(!brief[key]?.length) errors.push(`minimal scene brief missing ${key}`);
  }
  if(req.decorativeDesignRequests?.length) errors.push('decorative design variation is outside the communication brief');
}
for(const key of ['shotId','canvas','camera','prompt','visibleRoles','references']) if(req[key]===undefined) errors.push(`missing ${key}`);
if(!/^\d+x\d+$/.test(req.canvas||'')) errors.push('canvas must be WIDTHxHEIGHT');
if(!Array.isArray(req.visibleRoles)||new Set(req.visibleRoles).size!==req.visibleRoles?.length) errors.push('visibleRoles must be a unique array');
if(!Array.isArray(req.references)) errors.push('references must be an array');
const roles=(req.references||[]).map(x=>x.role);
for(const role of req.visibleRoles||[]) if(!heroEnvironmentOnly&&!(selectedSpeakingOriginal&&role!==referenceAudit.referenceRole)&&!roles.includes(role)) errors.push(`visible role lacks reference: ${role}`);
for(const role of roles) if(!req.visibleRoles?.includes(role)) errors.push(`reference role is not visible: ${role}`);
for(const ref of req.references||[]){
  if(!ref.path||!fs.existsSync(ref.path)) errors.push(`missing reference file: ${ref.path}`);
  if(ref.kind!=='proxy' && ref.kind!=='original-master') errors.push(`invalid reference kind for ${ref.role}`);
  if(ref.kind==='original-master' && req.spatialStage!=='core-master' && !ref.proxyExceptionReason) errors.push(`original master requires proxyExceptionReason: ${ref.role}`);
}
const localOnly=['mouth-library','eye-library','font','layout-json','remotion-source','intermediate-frame','qa-file'];
for(const asset of req.remoteAssets||[]) if(localOnly.includes(asset.kind)) errors.push(`local-only asset cannot be uploaded: ${asset.kind}`);
if((req.prompt||'').trim().length<80) errors.push('prompt is too short for a production scene request');
const supportingAudit=inspectSupportingSceneAsset(req,input);
if(!supportingAudit.passed)errors.push(...supportingAudit.errors);
// A selected attractive core frame does not replace the spatial reference.
// Always run this before writing a request that could reach ImageGen.
const spatialTool=path.join(path.dirname(fileURLToPath(import.meta.url)),'validate-spatial-masters.py');
const spatialRun=spawnSync(process.env.COMIC_PYTHON||'python3',[spatialTool,'--request',path.resolve(input)],{encoding:'utf8'});
let spatialAudit;
try {spatialAudit=JSON.parse(spatialRun.stdout.trim());}catch{}
if(spatialRun.status!==0||!spatialAudit?.passed) errors.push(...(spatialAudit?.errors??[spatialRun.stderr?.trim()||spatialRun.error?.message||'Two spatial masters are required before scene generation']));
const priorRound=[...(referenceAudit?.identityReferenceException?.priorRoundFailures??[]),...(spatialAudit?.criteriaTransition?.priorRoundFailures??[])];
for(const prior of priorRound){const actual=(req.attempts??[]).find(x=>x.id===prior.id);if(!actual||actual.errorClass!==prior.errorClass||actual.status==='resolved')errors.push('Prior-round failure differs from actual unresolved history: '+prior.id);}
const priorIds=new Set(priorRound.map(x=>x.id));
const openFailures=(req.attempts||[]).filter(x=>x.status!=='resolved'&&!priorIds.has(x.id));
const counts={};for(const x of openFailures) counts[x.errorClass]=(counts[x.errorClass]||0)+1;
for(const [k,v] of Object.entries(counts)) if(k&&v>=2) errors.push(`circuit breaker: ${k} already failed ${v} times`);
if(errors.length){console.error(errors.join('\n'));process.exit(1)}
const digest=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const refs=req.references.map(x=>({...x,path:path.resolve(x.path),bytes:fs.statSync(x.path).size,sha256:digest(x.path)}));
const actualImageInputs=[...new Set([...(req.actualImageInputs??[]),...refs.map(x=>x.path)].map(x=>path.resolve(x)))];
const authority=spatialAudit.method==='visible-continuity-fixed-standing-roles'?`VISIBLE CONTINUITY DESIGN AUTHORITY (relative relationships, not metric reconstruction): ${JSON.stringify(spatialAudit.promptAuthority)}. These scene relationships and camera information must actually appear in the generated planning/image; do not treat them as unused metadata.\n\n`:spatialAudit.stage==='layout-master'?'':`${spatialAudit.method==='visible-continuity-fixed-standing-roles'?'VISIBLE CONTINUITY':'FIXED WORLD / CAMERA'} AUTHORITY: ${JSON.stringify({worldSha256:spatialAudit.worldSha256,cameraId:req.cameraId,camera:spatialAudit.camera,backgroundVisibility:req.backgroundVisibility})}. Change the camera projection, never actor positions or fixture walls. World west/east are not fixed image-left/right.\n\n`;
const prompt=authority+req.prompt.trim();
const compiled={schemaVersion:1,visibleHeadRoles:req.visibleHeadRoles??null,visibleSpeakingRole:req.visibleSpeakingRole??null,userSpatialCriteria:req.userSpatialCriteria??null,criteriaTransition:req.criteriaTransition??null,referencePolicy:req.referencePolicy??null,identityReferenceException:req.identityReferenceException??null,referenceAudit,shotId:req.shotId,sceneImage:supportingAudit.asset?null:(prepMaster?req.sceneImage:sceneImagePath(req.shotId)),...(supportingAudit.asset?{supportingAsset:supportingAudit.asset,assetImage:supportingAudit.asset.image}:{}),generationMode:'new-full-generation',requestId:crypto.randomUUID(),canvas:req.canvas,camera:{...req.camera,...spatialAudit.camera},visibleRoles:req.visibleRoles,references:refs,actualImageInputs,spatialStage:req.spatialStage,spatialMasters:req.spatialMasters,cameraId:req.cameraId,backgroundVisibility:req.backgroundVisibility,spatialMasterAudit:spatialAudit,swiftPM:req.swiftPM,sourceRequest:{file:path.resolve(input),sha256:digest(path.resolve(input))},prompt,promptSha256:crypto.createHash('sha256').update(prompt).digest('hex'),negativeConstraints:req.negativeConstraints||[],attempts:req.attempts||[],uploadBytes:actualImageInputs.reduce((n,x)=>n+fs.statSync(x).size,0),compiledAt:new Date().toISOString()};
fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});
fs.writeFileSync(output,JSON.stringify(compiled,null,2)+'\n');
console.log(JSON.stringify({ok:true,shotId:req.shotId,visibleRoles:req.visibleRoles,uploadBytes:compiled.uploadBytes},null,2));
