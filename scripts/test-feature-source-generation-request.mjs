#!/usr/bin/env node
/** Real compiler CLI regression; actual bound local mother/authority/design, no generation. */
import fs from 'node:fs';import path from 'node:path';import os from 'node:os';import crypto from 'node:crypto';import {spawnSync} from 'node:child_process';import {fileURLToPath} from 'node:url';
const args=process.argv.slice(2),arg=k=>args[args.indexOf(k)+1];
if(!args.includes('--project')||!args.includes('--report'))throw Error('--project and --report required');
const root=path.resolve(arg('--project')),compiler=path.join(path.dirname(fileURLToPath(import.meta.url)),'compile-generation-request.mjs');
const H=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'),B=p=>({file:p,sha256:H(p)});
const authority=path.join(root,'source/character-master-bindings.json'),role=JSON.parse(fs.readFileSync(authority)).roles['chen-manager'];
const mother=path.resolve(path.dirname(authority),role.master),design=path.join(root,'video-design/S06浅左向眼对源路由核查_v1.0.md');
const base={schemaVersion:1,kind:'facial-feature-source',sourceRole:'chen-manager',approvedMother:B(mother),characterAuthority:B(authority),featureDesign:B(design),faceView:'three-quarter',facingDirection:'image-left',canvas:'1024x1536',commonRig:true,features:['eyes'],states:['OPEN','HALF','CLOSED'],mode:'reference-guided-generation',transparentBackground:true,prompt:'Create only the approved Chen eye pair at a shallow image-left three-quarter view. Preserve adult narrow eyes, original pigment and line width. Three rows have unchanged outer corners, scale and placement: open, half closed, fully closed. No face or skin.',actualImageInputs:[mother],productionUseAllowed:false};
const cases=[['actual approved mother',q=>q,true],['relative bindings',q=>q,true],['extra image reference',q=>q.actualImageInputs.push(mother),false],['wrong mother',q=>{q.approvedMother=B(JSON.parse(fs.readFileSync(authority)).roles['guo-teacher'].master);q.actualImageInputs=[q.approvedMother.file]},false],['mother SHA changed',q=>q.approvedMother.sha256='0'.repeat(64),false],['authority SHA changed',q=>q.characterAuthority.sha256='0'.repeat(64),false],['design SHA changed',q=>q.featureDesign.sha256='0'.repeat(64),false],['unknown role',q=>q.sourceRole='unknown-role',false],['edit mode',q=>q.mode='edit',false],['inpaint mode',q=>q.mode='inpaint',false],['scene shotId',q=>q.shotId='S01T06',false],['scene camera',q=>q.camera={},false],['scene image',q=>q.sceneImage='assets/scenes/S01T06.png',false],['extra references field',q=>q.references=[],false],['role proxy upload',q=>q.actualImageInputs=[role.referenceProxy.file],false],['failed scene upload',q=>q.actualImageInputs=[path.join(root,'assets/scenes/S01T06.png')],false],['production true',q=>q.productionUseAllowed=true,false],['wrong state set',q=>q.states=['OPEN','CLOSED'],false],['extra feature',q=>q.features.push('mouth'),false],['no transparency',q=>q.transparentBackground=false,false],['independent rig',q=>q.commonRig=false,false],...['missing explicit authorization','general QA quote','scene reference quote','scene eye-change quote','user prohibition','conditional quote','wrong feature-change scope','authorization SHA changed'].map(name=>[name,q=>q,false])];
const td=fs.mkdtempSync(path.join(os.tmpdir(),'feature-source-cli-')),rows=[];
try{
 for(const [name,mutate,want] of cases){
  const q=structuredClone(base);
  // Synthetic user-instruction fixture only, never an actual project approval.
  const authorization={kind:'user-explicit-feature-change',status:'explicitly-requested',userQuote:'测试夹具：请新增陈经理的浅左向眼库元件。',scope:{role:'chen-manager',features:['eyes'],view:'three-quarter',facingDirection:'image-left',operation:'create-feature-source'}};
  if(name==='general QA quote')authorization.userQuote='之后不需要人工复核任何步骤，通过QA来执行，失败的就重新制作';
  if(name==='scene reference quote')authorization.userQuote='参考图只有hero shot和环境设计图';
  if(name==='scene eye-change quote')authorization.userQuote='请修改这张图的眼睛';
  if(name==='user prohibition')authorization.userQuote='除非我来要求，否则不要私自去修改元件库';
  if(name==='conditional quote')authorization.userQuote='除非我要求新增元件，否则保持眼库';
  if(name==='wrong feature-change scope')authorization.scope.view='front';
  const authFile=path.join(td,'synthetic-authorization-fixture.json');fs.writeFileSync(authFile,JSON.stringify(authorization));q.featureChangeAuthorization=B(authFile);
  if(name==='missing explicit authorization')delete q.featureChangeAuthorization;
  if(name==='authorization SHA changed')q.featureChangeAuthorization.sha256='0'.repeat(64);
  mutate(q);
  const input=path.join(td,'request.json'),output=path.join(td,'compiled.json');
  if(name==='relative bindings'){for(const k of ['approvedMother','characterAuthority','featureDesign','featureChangeAuthorization'])q[k].file=path.relative(td,q[k].file);q.actualImageInputs=q.actualImageInputs.map(p=>path.relative(td,p));}
  fs.writeFileSync(input,JSON.stringify(q,null,2)+'\n');if(fs.existsSync(output))fs.unlinkSync(output);
  const r=spawnSync(process.execPath,[compiler,'--input',input,'--output',output],{encoding:'utf8'}),accepted=r.status===0;
  let outputsSafe=!fs.existsSync(output);
  if(accepted){const c=JSON.parse(fs.readFileSync(output));outputsSafe=c.productionUseAllowed===false&&c.noAutoQualification===true&&c.actualImageInputs.length===1&&c.actualImageInputs[0]===mother&&c.sourceRequest.sha256===H(input)&&c.promptSha256===crypto.createHash('sha256').update(c.prompt).digest('hex')&&c.spatialMasterAudit.status==='not_applicable'&&!('shotId'in c)&&!('camera'in c)&&!('sceneImage'in c);}
  rows.push({case:name,expectedAccepted:want,accepted,passed:accepted===want&&outputsSafe,outputSafetyVerified:outputsSafe,rejection:r.stderr.trim()||null});
 }
 const old=path.join(root,'source/requests/Chen-eye-pair-shallow-left-source-v1.json');
 if(fs.existsSync(old)){const output=path.join(td,'old-rejected.json');const r=spawnSync(process.execPath,[compiler,'--input',old,'--output',output],{encoding:'utf8'});rows.push({case:'actual withdrawn raw project request lacks explicit user feature instruction',accepted:r.status===0,passed:r.status!==0&&!fs.existsSync(output)&&r.stderr.includes('Explicit user feature-change authorization'),rejection:r.stderr.trim()});}
 const r={passed:rows.every(x=>x.passed),cases:rows,sourceBindings:{approvedMother:B(mother),characterAuthority:B(authority),featureDesign:B(design)},compiler:{file:compiler,sha256:H(compiler)},module:{file:path.join(path.dirname(compiler),'feature-source-generation-request.mjs'),sha256:H(path.join(path.dirname(compiler),'feature-source-generation-request.mjs'))},scope:'Actual CLI input/upload/hash gating with temporary synthetic instruction fixtures only; no real feature-change permission, image generation or source/C0/C1 approval'};
 const out=path.resolve(arg('--report'));fs.mkdirSync(path.dirname(out),{recursive:true});fs.writeFileSync(out,JSON.stringify(r,null,2)+'\n');console.log(JSON.stringify({passed:r.passed,cases:rows.length,failures:rows.filter(x=>!x.passed)}));process.exitCode=r.passed?0:1;
}finally{fs.rmSync(td,{recursive:true,force:true})}
