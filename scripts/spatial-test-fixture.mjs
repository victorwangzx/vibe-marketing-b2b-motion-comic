// Synthetic file-binding fixtures only: never production assets or visual approval.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
export function spatialTestFixture(root){
  const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
  const put=(name,data)=>{const f=path.join(root,name);fs.writeFileSync(f,JSON.stringify(data));return f};
  const bind=file=>({file,sha256:sha(file)});
  const layout=path.join(root,'synthetic-layout.png'),core=path.join(root,'synthetic-core.png');
  fs.writeFileSync(layout,Buffer.from('SYNTHETIC LAYOUT BINDING ONLY'));fs.writeFileSync(core,Buffer.from('SYNTHETIC CORE BINDING ONLY'));
  const world=put('synthetic-world.json',{coordinateSystem:'synthetic test metres',walls:{north:{kind:'solid',span:[[0,0],[4,0]],basis:'synthetic fixture'}},wallElements:{},notApplicable:{window:'synthetic no window',door:'synthetic cropped room',display:'synthetic no wall display'},furniture:{table:{centerXY:[2,2]}},actors:{victor:{positionXY:[2,1],bodyFacing:'south',propOwnership:'none'}},cameras:{C0:{positionXY:[2,3],targetXY:[2,1],horizontalFovDegrees:60,positionDescription:'synthetic south',viewDirectionDescription:'north'}}});
  const review=(image,more)=>put(path.basename(image)+'.review.json',{status:'reviewed',imageSha256:sha(image),worldSha256:sha(world),unresolved:[],reviewer:'synthetic test only; not human QA',findings:'File-binding fixture, not artwork approval',...more});
  const lr=review(layout,{relationshipCoverage:['north','victor']});
  const cr=review(core,{bodyDeviceSeparation:{status:'passed',findings:'Synthetic no equipment case only'},layoutConsistency:'passed',layoutImageSha256:sha(layout)});
  const swiftPM={sections:Object.fromEntries([...'SWIFTPM'].map(k=>[k,'Synthetic fixture '+k]))};
  const clearance=put('synthetic-clearance.json',{basis:'synthetic rectangles; not actual image QA',states:[{id:'start',actors:[{id:'victor',bounds:[1,1,2,2]}],equipment:[]}]});
  const manifest=put('synthetic-masters.json',{schemaVersion:1,environmentReferenceMode:'isometric-room-hero-v1',clearancePlan:bind(clearance),world:bind(world),layoutMaster:{kind:'isometric-cutaway',swiftPM,image:bind(layout),review:bind(lr)},coreMaster:{kind:'normal-perspective',shotId:'S01T01',cameraId:'C0',swiftPM,image:bind(core),review:bind(cr)}});
  return {spatialStage:'shot',spatialMasters:bind(manifest),cameraId:'C0',actualImageInputs:[layout,core],backgroundVisibility:{}};
}
