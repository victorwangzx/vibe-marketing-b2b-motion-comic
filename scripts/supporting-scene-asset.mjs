import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
export function inspectSupportingSceneAsset(req,input){
  const a=req.supportingAsset;if(!a)return {passed:true,asset:null,errors:[]};
  const errors=[];const base=path.dirname(path.resolve(input));
  const readBinding=(b,label)=>{try{if(!b?.file||!b?.sha256)throw Error('missing file/hash');const f=path.resolve(base,b.file);if(hash(f)!==b.sha256)throw Error('SHA changed');return {file:f,data:JSON.parse(fs.readFileSync(f,'utf8'))};}catch(e){errors.push(`${label}: ${e.message}`);return null;}};
  if(a.kind!=='empty-scene-plate')errors.push('support asset: unsupported kind');
  if(a.parentShotId!==req.shotId)errors.push('support asset: parentShotId differs from request shot');
  if(!new RegExp(`^assets/environment/${req.shotId}-[a-z0-9-]+\\.png$`).test(a.image||''))errors.push('support asset: image must be a distinct parent-prefixed environment PNG');
  if(req.sceneImage)errors.push('support asset cannot claim the primary sceneImage');
  if(req.visibleRoles?.length||req.references?.length)errors.push('empty plate must not upload actor identities or claim visible actors');
  const p=readBinding(a.plan,'support plan');
  if(p){
    const d=p.data;
    if(d.kind!==a.kind||d.parentShotId!==a.parentShotId||d.image!==a.image)errors.push('support plan/type/output binding mismatch');
    if(d.compositorOnly!==true||d.retainFullImagegenPrimaryScene!==true)errors.push('support plan must retain complete primary scene and compositor-only scope');
    for(const item of ['people','mobile-display','table'])if(!d.absences?.includes(item))errors.push('support plan missing absence: '+item);
    for(const k of ['S','W','I','F','T','P','M'])if(!d.swiftPM?.sections?.[k]?.trim())errors.push('support plan missing SWIFT.'+k);
    const lock=JSON.parse(fs.readFileSync(path.resolve(base,req.videoDesignLock),'utf8'));
    if(d.videoDesign?.sha256!==lock.designSha256)errors.push('support plan current video design SHA mismatch');
    try{if(hash(d.videoDesign.file)!==d.videoDesign.sha256)errors.push('support plan design file changed');}catch(e){errors.push('support plan design missing');}
    try{if(!d.specification?.file||hash(d.specification.file)!==d.specification.sha256)errors.push('support plan editable specification missing/changed');}catch(e){errors.push('support specification missing');}
    const world=readBinding(d.spatialMasters,'support world');
    if(!world||d.spatialMasters.file!==req.spatialMasters?.file||d.spatialMasters.sha256!==req.spatialMasters?.sha256)errors.push('support plan world differs from actual request');
    try{
      const primary=d.primaryScene;const generation=readBinding(d.primaryGeneration,'support primary generation');
      if(!primary?.file||hash(primary.file)!==primary.sha256)errors.push('complete primary scene missing/changed');
      const manifest=JSON.parse(fs.readFileSync(d.primarySceneManifest,'utf8'));const row=manifest.shots.find(x=>x.id===req.shotId);
      if(!row||path.resolve(row.image)!==path.resolve(primary.file)||row.imageSha256!==primary.sha256||row.generation.kind!=='imagegen-full-generation'||row.generation.requestSha256!==d.primaryGeneration.sha256)errors.push('support parent is not the actual independent full ImageGen primary');
      if(!generation||generation.data.shotId!==req.shotId||!generation.data.visibleRoles?.length)errors.push('support primary generation is not a character scene');
    }catch(e){errors.push('support primary provenance: '+e.message);}
    try{
      const masters=world.data;const expected=[masters.layoutMaster.image.file,masters.coreMaster.image.file].map(x=>path.resolve(x));const actual=(req.actualImageInputs||[]).map(x=>path.resolve(x));
      if(actual.length!==2||expected.some(x=>!actual.includes(x)))errors.push('empty plate inputs must be approved layout+Hero only');
    }catch(e){errors.push('support world image inputs missing');}
  }
  return {passed:errors.length===0,asset:errors.length?null:{...a,plan:{file:p.file,sha256:hash(p.file)},compositorOnly:true,primaryShotImage:false},errors};
}
