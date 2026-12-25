import {inspectSetCameraSeating} from './set-camera-seating.mjs';
import fs from 'node:fs';import path from 'node:path';
import {inspectCameraBackgroundVisibility,cameraForShot} from './camera-background-visibility.mjs';
// Environment/isometric precedes top-view camera planning; no image I/O or generation.
export function inspectPlannedScene(plan,world,bound,base,design,stage,environmentBinding){
 if(plan.spatialPlanningPolicyVersion===1){if(!plan.legacySpatialPlanningReason)throw Error('Explicit unchanged legacy spatial reason required');return null;}
 if(design.planningPolicy!=='scene-planning-v2')throw Error('Lock explicit video design shot/environment specifications first');
 const e=plan.environmentStrategy;
 if(!e||!['reuse-existing-set','new-project-set'].includes(e.mode)||!e.reason?.trim()||!e.requiredElements?.length||!e.spatialRelationships?.trim())throw Error('Video design must choose existing/new set and specify environment needs');
 for(const [label,value] of Object.entries({'环境选择':e.mode,'环境依据':e.reason,'必要设施':e.requiredElements.join('、'),'空间关系':e.spatialRelationships}))if(design.environmentDecision[label]!==value)throw Error('Environment differs from locked video design: '+label);
 const references=(e.sourceReferences??[]).map(b=>bound(b,base));
 if(e.mode==='new-project-set'&&!references.length)throw Error('New project set requires actual traceable references');
 for(const s of plan.shots??[]){
  if(!s.shotSize||!s.visualPurpose||!['scene','graphic'].includes(s.visualKind)||typeof s.visibleSpeaker!=='boolean')throw Error('Plan every shot specification before generation: '+s.id);
  const spec=design.shotPlanningSpecs[s.id];
  if(!spec||spec.visualPurpose!==s.visualPurpose||spec.cameraId!==(s.cameraId??'不适用')||spec.visibleSpeaker!==String(s.visibleSpeaker)||design.shotVisualKinds[s.id]!==s.visualKind)throw Error('Shot specification differs from locked video design: '+s.id);
  if(s.visibleSpeaker&&(!s.speaker||!s.visibleRoles?.includes(s.speaker)))throw Error('Visible speaker specification inconsistent: '+s.id);
  if(stage!=='layout'&&s.visualKind==='scene'&&(!s.cameraId||!world.cameras[s.cameraId]))throw Error('Scene shot lacks planned camera: '+s.id);
  if(s.visualPurpose==='data-display'){
   if(!s.dataDisplay?.content?.trim()||!s.dataDisplay.readability?.trim()||!s.dataDisplay.sourceBindings?.length)throw Error('Data-display shot needs content, sources and readability: '+s.id);
   if(spec.content!==s.dataDisplay.content||spec.readability!==s.dataDisplay.readability)throw Error('Data display differs from locked video design: '+s.id);
   for(const b of s.dataDisplay.sourceBindings)bound(b,base);
  }
 }
 const result={environmentStrategy:e,environmentReferences:references,topViewImage:null,scope:'Environment decision and shot specifications only; no artwork QA claim.'};
 // Layout is the isometric room step: it MUST NOT depend on a later top-view diagram or Camera1.
 if(stage==='layout')return result;
 const setCameraSeating=inspectSetCameraSeating(plan,world,bound,base);
 const backgroundVisibility=inspectCameraBackgroundVisibility(plan,world);
 const primary=plan.primaryCameraId;
 if(!primary||!world.cameras?.[primary]||plan.shots?.[0]?.cameraId!==primary||design.environmentDecision['主机位']!==primary)throw Error('Primary camera must match actual Hero camera and locked design');
 if(plan.spatialPlanningPolicyVersion>=3&&plan.cameraPolicy!=='set-fixed-camera-v1'){
  for(const [id,c] of Object.entries(world.cameras??{})){
   const expected=c.viewType==='front'?`${c.targetRole}-front-camera2`:c.viewType==='three-quarter'?`${c.targetRole}-3/4-camera1`:null;
   if(id!==expected)throw Error('Camera must use role-view-camera naming with explicit viewType: '+id);
  }
 }
 if(world.cameras[primary].targetRole!==plan.shots[0].speaker)throw Error('Camera1 must target actual first speaker');
 const primaryCamera=cameraForShot(world,plan.shots[0]);
 const direction=primaryCamera.backgroundDirection;
 if(!direction||!world.backgroundDirections?.[direction]?.length)throw Error('Camera1 needs same-room background anchors');
 if(!plan.topViewPlanning)throw Error('Top-view blocking/camera diagram required AFTER isometric room, BEFORE Hero');
 const image=bound(plan.topViewPlanning.image,base),reviewFile=bound(plan.topViewPlanning.review,base),review=JSON.parse(fs.readFileSync(reviewFile));
 const room=bound(environmentBinding?.image,base);
 if(review.status!=='reviewed'||review.imageSha256!==plan.topViewPlanning.image.sha256||review.worldSha256!==plan.world.sha256||review.environmentImageSha256!==environmentBinding.image.sha256||review.primaryCameraId!==primary||!review.reviewer||!review.findings||review.unresolved?.length!==0)throw Error('Top-view review must bind existing isometric room, world and Camera1');
 if(path.resolve(path.dirname(design.design),design.environmentDecision['俯视规划图'])!==image||design.environmentDecision['Camera1背景']!==world.backgroundDirections[direction].join('、'))throw Error('Top-view diagram/background differs from locked video design');
 return {...result,setCameraSeating,backgroundVisibility,primaryCameraId:primary,primaryCamera,backgroundAnchors:world.backgroundDirections[direction],topViewImage:image,topViewReview:reviewFile,isometricRoom:room,scope:'Room -> top view -> primary camera -> Hero input bindings only; actual spatial/artwork quality separately reviewed.'};
}
