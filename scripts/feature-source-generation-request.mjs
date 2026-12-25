/** Narrow mother-bound eye-source candidate input gate. No scene or source approval. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const digest=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const exact=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
export function compileFeatureSourceGenerationRequest(req,input){
 const base=path.dirname(path.resolve(input));
 const allowed=new Set(['schemaVersion','kind','sourceRole','approvedMother','characterAuthority','featureDesign','featureChangeAuthorization','faceView','facingDirection','canvas','commonRig','features','states','mode','transparentBackground','prompt','actualImageInputs','productionUseAllowed']);
 for(const key of Object.keys(req))if(!allowed.has(key))throw Error('Unsupported facial-feature-source field (scene/edit/reference fields forbidden): '+key);
 const check=(condition,message)=>{if(!condition)throw Error(message)};
 const bound=(row,label)=>{
  check(row&&typeof row==='object'&&!Array.isArray(row)&&Object.keys(row).length===2&&typeof row.file==='string'&&/^[a-f0-9]{64}$/.test(row.sha256??''),label+': exact file/SHA binding required');
  const file=path.resolve(base,row.file);check(fs.existsSync(file)&&fs.statSync(file).isFile()&&digest(file)===row.sha256,label+': missing/stale file');return file;
 };
 // A QA delegation or scene-ref selection is never an instruction to change
 // a usable feature library. Check this before even the design-file binding.
 const authorizationFile=bound(req.featureChangeAuthorization,'Explicit user feature-change authorization');
 const authorization=JSON.parse(fs.readFileSync(authorizationFile,'utf8'));
 check(authorization.kind==='user-explicit-feature-change'&&authorization.status==='explicitly-requested','Explicit user feature-change instruction required; general QA authority is insufficient');
 const quote=authorization.userQuote;
 check(typeof quote==='string'&&quote.trim().length>0,'Actual explicit user feature-change quote required');
 check(!/(不(?:要|能|准|许|应|可以)|禁止|不得|未经|除非|别(?:再|去)?(?:改|修改|重做|生成)|do not|don.t|must not|unless|forbid)/i.test(quote),'Prohibition/conditional permission is not an explicit feature-change instruction');
 const action=/(新增|新建|重做|重制|重新制作|修改|更新|替换|生成|制作|调整|修复|create|add|replace|regenerate|rebuild|modify|change)/i;
 const feature=/(元件|五官库|feature|眼形库|眼睛库|眼对库|眼库|嘴库|口型库|表情库|eye\s*(?:library|cels?|assets?)|viseme\s*(?:library|assets?))/i;
 check(action.test(quote)&&feature.test(quote),'User quote must expressly request feature creation/change, not general QA/remake or scene references');
 const scope=authorization.scope;
 check(scope&&scope.role===req.sourceRole&&exact(scope.features,req.features)&&scope.view===req.faceView&&scope.facingDirection===req.facingDirection&&scope.operation==='create-feature-source','Explicit feature-change scope differs from role/features/view/direction/operation');
 check(req.schemaVersion===1&&req.kind==='facial-feature-source','Expected schemaVersion 1 facial-feature-source');
 check(typeof req.sourceRole==='string'&&/^[a-z0-9][a-z0-9-]*$/.test(req.sourceRole),'Explicit sourceRole required');
 check(req.mode==='reference-guided-generation','Eye source requires fresh reference-guided-generation; no edit/repair');
 check(req.productionUseAllowed===false,'Eye source must remain non-production candidate');
 check(req.faceView==='three-quarter'&&req.facingDirection==='image-left','This eye-source route supports three-quarter image-left only');
 check(req.canvas==='1024x1536'&&req.commonRig===true&&req.transparentBackground===true,'Eye source requires 1024x1536, common rig and transparent background');
 check(exact(req.features,['eyes'])&&exact(req.states,['OPEN','HALF','CLOSED']),'Only eyes OPEN/HALF/CLOSED in order are supported');
 check(typeof req.prompt==='string'&&req.prompt.trim().length>=80,'Eye-source prompt must specify the actual local-source design');
 const mother=bound(req.approvedMother,'approved mother');
 const authorityFile=bound(req.characterAuthority,'character authority');
 const authority=JSON.parse(fs.readFileSync(authorityFile,'utf8'));const role=authority.roles?.[req.sourceRole];
 check(role&&typeof role.master==='string'&&role.masterSha256===req.approvedMother.sha256,'Source role/mother differs from character authority');
 check(path.resolve(path.dirname(authorityFile),role.master)===mother,'Approved mother must be the exact role master, never a scene or proxy');
 const bytes=fs.readFileSync(mother);
 check(bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))||(bytes[0]===255&&bytes[1]===216)||(bytes.subarray(0,4).toString()==='RIFF'&&bytes.subarray(8,12).toString()==='WEBP'),'Approved mother must be an actual PNG/JPEG/WebP image');
 const design=bound(req.featureDesign,'feature design');check(path.extname(design).toLowerCase()==='.md','Feature design must be editable Markdown');
 check(Array.isArray(req.actualImageInputs)&&req.actualImageInputs.length===1&&typeof req.actualImageInputs[0]==='string'&&path.resolve(base,req.actualImageInputs[0])===mother,'Upload exactly the approved original mother; no scene/proxy/additional reference');
 const prompt='Generate a completely new mother-constrained local EYE-PAIR source candidate, never a portrait or scene. Three rows OPEN / HALF / CLOSED share one original-size rig and both eye corners. Preserve the approved person and line style. Transparent non-feature pixels; exclude skin, brows, wrinkles, head, clothing and background. No scene or failed image is an edit target.\n\n'+req.prompt.trim();
 return {schemaVersion:1,kind:req.kind,sourceRole:req.sourceRole,faceView:req.faceView,facingDirection:req.facingDirection,canvas:req.canvas,commonRig:true,features:['eyes'],states:['OPEN','HALF','CLOSED'],transparentBackground:true,generationMode:'reference-guided-generation',productionUseAllowed:false,noAutoQualification:true,requestId:crypto.randomUUID(),sourceRequest:{file:path.resolve(input),sha256:digest(path.resolve(input))},sourceAuthority:{role:req.sourceRole,approvedMother:{file:mother,sha256:digest(mother)},characterAuthority:{file:authorityFile,sha256:digest(authorityFile)},featureDesign:{file:design,sha256:digest(design)},featureChangeAuthorization:{file:authorizationFile,sha256:digest(authorizationFile)}},actualImageInputs:[mother],prompt,promptSha256:crypto.createHash('sha256').update(prompt).digest('hex'),uploadBytes:bytes.length,spatialMasterAudit:{status:'not_applicable',reason:'Local facial-feature source candidate, not a scene; no spatial approval granted'},compiledAt:new Date().toISOString(),scope:'Input binding and upload eligibility only; actual source lineage, identity, transparency, shape compatibility, C0 and C1 remain unapproved'};
}
