import {inspectPlannedScene} from './planned-scene-inputs.mjs';
import {cameraForShot} from './camera-background-visibility.mjs';
import {requirePreimageReadiness,visualOnlyAuthorization} from './preimage-readiness.mjs';
import {inspectKnownFeatureFacing} from './known-feature-facing.mjs';
import {inspectUserSpatialAuthority} from './user-spatial-authority.mjs';
import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {inspectVideoDesignLock} from './validate-video-design-shots.mjs';
import {frontalSpeakerGaze} from './frontal-speaker-gaze.mjs';
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const normalizeShotSize=value=>{const v=String(value??'').trim().toLowerCase().replaceAll('_','-').replaceAll(' ','-');if(['中景','medium','medium-shot'].includes(v))return 'medium';if(['近景','medium-close','medium-close-up','close-shot'].includes(v))return 'close';if(['特写','close-up','closeup'].includes(v))return 'close-up';if(['大特写','extreme-close-up','extreme-closeup'].includes(v))return 'extreme-close-up';if(['全景','wide','wide-shot'].includes(v))return 'wide';if(['大全景','extreme-wide','extreme-wide-shot'].includes(v))return 'extreme-wide';return v;};
export function compileStoryScene(req,input){
 const base=path.dirname(path.resolve(input));
 const bound=(b,root=base)=>{if(!b?.file||!b.sha256)throw Error('Missing production input file/SHA');const f=path.resolve(root,b.file);if(!fs.existsSync(f)||!fs.statSync(f).size||sha(f)!==b.sha256)throw Error('Production input missing/changed: '+f);return f;};
 if(req.workflowProfile!=='news-story-v5'||!['layout','hero','shot'].includes(req.stage))throw Error('Explicit v5 production stage required');
 if(req.mode && req.mode!=='new-full-generation')throw Error('Use full new generation; no failure-image editing');
 const pf=bound(req.productionPlan),pb=path.dirname(pf),plan=read(pf);
 if(plan.workflowProfile!=='news-story-v5')throw Error('Wrong production workflow plan');
 const deferredVisualOnly=visualOnlyAuthorization(plan,pb);
 for(const key of ['dialogueScript','voiceoverScript','captionScript',...(deferredVisualOnly?[]:['speechMaster','speechTiming'])])bound(plan[key],pb);
 const df=bound(plan.videoDesignLock,pb),design=inspectVideoDesignLock(df);if(!design.passed)throw Error(design.errors.join('\n'));
 const wf=bound(plan.world,pb),world=read(wf);if(!world.fixedElements||!world.actors||!world.cameras)throw Error('Declare fixed scene elements, actor relations and camera views; no metric reconstruction required');
 let requiredState=null;for(let at=pb;;at=path.dirname(at)){const candidate=path.join(at,'notes/execution-state.json');if(fs.existsSync(candidate)){requiredState=JSON.parse(fs.readFileSync(candidate));break;}if(path.dirname(at)===at)break;}if(requiredState?.setStagingRequired&&req.stage!=='layout'&&!plan.setStagingRequired)throw Error('Current project requires set-bound owner/guest and fixed cameras');
 const plannedScene=inspectPlannedScene(plan,world,bound,pb,design,req.stage,req.environment??plan.environment);
 const rf=bound(plan.resourceSelection,pb),resources=read(rf),rb=path.dirname(rf);
 const select=(entry,kind)=>{if(!entry?.id)throw Error('Select an existing '+kind+' asset');const cf=bound(entry.catalog,rb),catalog=read(cf),rows=kind==='set'?catalog.scenes:catalog.assets;const row=rows?.find(r=>r.id===entry.id);if(!row)throw Error('Selected asset absent from actual catalog');const f=path.resolve(path.dirname(cf),row.image??row.file);if(!fs.existsSync(f)||sha(f)!==row.sha256)throw Error('Selected catalog asset changed');return f;};
 const set=plannedScene?.environmentStrategy.mode==='new-project-set'?null:select(resources.set,'set'),props=(resources.props??[]).map(x=>select(x,'prop'));
 const cmf=bound(plan.characterMasters,pb),roles=read(cmf).roles;
 let statePath=null;for(let at=pb;;at=path.dirname(at)){const candidate=path.join(at,'notes/execution-state.json');if(fs.existsSync(candidate)){statePath=candidate;break;}if(path.dirname(at)===at)break;}
 const policy=Math.max(req.executionPolicyVersion??2,statePath?read(statePath).executionPolicyVersion??1:1,plan.executionPolicyVersion??1);
 if(req.stage!=='layout'&&policy>=2)requirePreimageReadiness(plan,world,roles,pb,path.dirname(cmf));
 const first=plan.shots?.[0];if(!first||plan.heroShotId!==first.id||!first.speaker)throw Error('Hero must bind the actual first speaker and first shot');
 const allCast=design.openingContract.requiredVisibleRoles;
 if(!allCast?.length)throw Error('Opening requires all visible cast including silent roles');
 for(const role of new Set(plan.shots.flatMap(s=>s.visibleRoles??[])))if(!allCast.includes(role))throw Error('Production cast absent from locked all-cast roster: '+role);
 for(const role of allCast)if(!first.visibleRoles?.includes(role)||!roles[role]||!world.actors[role])throw Error('Hero must establish all visible cast: '+role);
 if(!['front','three-quarter'].includes(first.faceView))throw Error('First speaker must be front or three-quarter');
 const sid=req.stage==='layout'?'LAYOUT-MASTER':req.stage==='hero'?plan.heroShotId:req.shotId;
 const shot=req.stage==='layout'?null:plan.shots.find(s=>s.id===sid);
 if(req.stage!=='layout'&&!shot)throw Error('Actual shot ID is missing from production plan');
 if(shot?.visualKind==='graphic')throw Error('Planned graphic/data shot uses deterministic local composition, not scene ImageGen');
 if(shot&&!design.shotIds.includes(sid))throw Error('Shot missing from locked design');
 if(design.workflowProfile!=='news-story-v5')throw Error('v5 scene production requires a v5 design lock; do not silently migrate a legacy approval');
 if(shot && (design.shotSpeakers[sid]!==shot.speaker|| (shot.speaker&&design.shotFaceViews[sid]!==shot.faceView)||JSON.stringify([...design.shotVisibleRoles[sid]].sort())!==JSON.stringify([...shot.visibleRoles].sort())))throw Error('Actual planned speaker/view/cast differs from locked design');
 const shotSize=shot?normalizeShotSize(shot.shotSize):null;
 if(shot&&['close-up','extreme-close-up'].includes(shotSize))throw Error('Comic uses waist-up or chest-up speaking shots; head-only close-ups are not generated');
 if(shot&&!shotSize)throw Error('Actual shotSize is required');
 if(shot&&design.shotSizes[sid]!==shotSize)throw Error('Actual shotSize differs from locked design');
 if(shot && (!Array.isArray(shot.visibleRoles)||shot.visibleRoles.some(r=>!roles[r]||!world.actors[r])))throw Error('Actual shot contains an unspecified character');
 if(shot?.speaker && (!shot.visibleRoles.includes(shot.speaker)||!['front','three-quarter'].includes(shot.faceView)))throw Error('Visible speaker must be front or three-quarter');
 if(shot&&!shot.speaker&&shot.kind!=='evidence')throw Error('A dialogue shot needs its actual speaker');
 let relationshipForeground=null;
 const foregroundOffscreen=Boolean(shot?.foregroundOffscreenReason&&design.shotRelationshipForegrounds[sid]==='画外：'+shot.foregroundOffscreenReason);
 if(shot?.speaker&&['medium','close'].includes(shotSize)&&!foregroundOffscreen){
  relationshipForeground=shot.relationshipForeground;
  if(!relationshipForeground?.role||!relationshipForeground.fragment||!relationshipForeground.screenEdge||relationshipForeground.occludesSpeakerFeatures!==false||!relationshipForeground.description)throw Error('Medium/close dialogue requires structured relationshipForeground with role, edge, fragment, non-occlusion and locked description');
  if(relationshipForeground.role===shot.speaker||!shot.visibleRoles.includes(relationshipForeground.role)||!roles[relationshipForeground.role]||!world.actors[relationshipForeground.role])throw Error('Medium/close relationship foreground must be a visible non-speaker from the locked world');
  if(!/^(left|right|左|右)/i.test(relationshipForeground.screenEdge))throw Error('Medium/close relationship foreground screenEdge must be left or right');
  if(relationshipForeground.description!==design.shotRelationshipForegrounds[sid])throw Error('Medium/close relationship foreground differs from locked design');
 }
 const original=role=>{const r=roles[role];if(!r||r.referenceMode&&r.referenceMode!=='original-master')throw Error('Use approved original role master, not a proxy');const f=path.resolve(path.dirname(cmf),r.master);if(sha(f)!==r.masterSha256)throw Error('Original role master changed');return f;};
 const ready=(entry,label)=>{const image=bound(entry?.image,pb),reviewFile=bound(entry?.review,pb),review=read(reviewFile);if(review.status!=='reviewed'||review.imageSha256!==sha(image)||review.unresolved?.length!==0||!review.reviewer||!review.findings)throw Error(label+' actual acceptance missing/stale');return image;};
 let expected,environment=null,hero=null;
 if(req.stage==='layout')expected=[...(set?[set]:plannedScene.environmentReferences),...props];
 else{environment=ready(req.environment??plan.environment,'Environment');if(req.stage==='hero')expected=[environment,...[first.speaker,...allCast.filter(r=>r!==first.speaker)].map(original)];else{hero=ready(req.hero??plan.hero,'Hero');if(hero===environment||sha(hero)===sha(environment))throw Error('Hero cannot alias the isometric plan');expected=[environment,hero,...(shot.speaker?[original(shot.speaker)]:[])];}}
 if(plannedScene?.topViewImage&&!expected.includes(plannedScene.topViewImage))expected.push(plannedScene.topViewImage);
 const userSpatialAuthority=inspectUserSpatialAuthority(plan,pf,world,shot,req.stage);
 if(userSpatialAuthority&&shot?.speaker){for(const f of [userSpatialAuthority.referenceImage,userSpatialAuthority.planningDiagram].filter(Boolean))if(!expected.includes(f))expected.push(f);}
 if(new Set(expected).size!==expected.length)throw Error('Distinct reference purposes cannot alias one source');
 if(req.actualImageInputs){const actual=req.actualImageInputs.map(f=>path.resolve(base,f));if(actual.length!==expected.length||actual.some((f,i)=>f!==expected[i]))throw Error('Actual references differ from environment / Hero / active original-speaker contract');}
 const sections=(req.stage==='layout'?plan.environment:shot)?.swiftPM?.sections;
 if(!sections||Object.keys(sections).sort().join('')!==[...'SWIFTPM'].sort().join('')||Object.values(sections).some(v=>typeof v!=='string'||!v.trim()))throw Error('Complete seven SWIFT PM production instructions required');
 if(!/^\d+x\d+$/.test(req.canvas??plan.canvas??''))throw Error('Declare actual output canvas');
 const camera=req.stage==='layout'?{kind:'isometric-cutaway'}:cameraForShot(world,shot);if(!camera)throw Error('Shot camera missing from the same world');
 const knownFeatureFacing=shot?.speaker?inspectKnownFeatureFacing(original(shot.speaker),shot.faceView,world.actors[shot.speaker],camera):null;
 let authority=req.stage==='layout'?'Existing selected set and props guide a new isometric room plan.':req.stage==='hero'?'Image1: isometric room layout. Remaining images: ORIGINAL character identities in this order: '+[first.speaker,...allCast.filter(r=>r!==first.speaker)].join(', ')+'. Generate the actual FIRST ESTABLISHING WIDE SHOT in normal perspective. Show ALL cast '+allCast.join(', ')+', recognizable with readable positions, interpersonal relationships and room context. No offscreen-only roles, no shoulder-only substitute, no single-person close-up. Keep the first speaker front or three-quarter with mouth and eyes unobscured and large enough for lip-sync. Choose camera and blocking to satisfy both constraints.':'Image1: isometric room. Image2: Hero for scene continuity, not a replacement identity master. '+(shot.speaker?'Image3: ORIGINAL current speaking character identity.':'No speaking portrait is required for this evidence insert.');
 if(userSpatialAuthority&&shot?.speaker){const n=expected.length,originalIndex=userSpatialAuthority.planningDiagram?n-1:n;authority=req.stage==='hero'?`Image1: actual isometric room. Images2-${originalIndex-1}: ORIGINAL identities in order ${[first.speaker,...allCast.filter(r=>r!==first.speaker)].join(', ')}. Image${originalIndex}: USER'S actual top-view blocking/shoulder/camera drawing. Generate a full-cast normal-perspective establishing shot, never a diagram. `:authority+` Image${originalIndex}: USER'S actual blocking/shoulder/camera drawing. `;if(userSpatialAuthority.planningDiagram)authority+=` Image${n}: latest checked top-view planning diagram implementing user's corrections; its Camera numbers, actor shoulder axes and perpendicular A/B backgrounds specify how to rotate viewpoint. It is a planning guide, not a shot to copy or a new character master. Original sketch and user's latest statements remain authority. `;authority+=' Keep fixed feet; implement the active shoulder relation and role-specific camera; derive the two background directions from the same room. The drawing is spatial authority, original masters are identity authority; no alternative proxy portraits.';}
 const framing=['medium','close'].includes(shotSize)&&relationshipForeground?`Shot size: ${shotSize.toUpperCase()} RELATIONAL SHOT. Preserve ${relationshipForeground.role} only as a near-edge ${relationshipForeground.fragment} at the ${relationshipForeground.screenEdge} edge, consistent with the locked seat and Hero. Do not obscure the speaker face, mouth, eyes, key gesture or evidence. Preserve the planned subject size; include only a small real addressee shoulder/back fragment at the edge, never obscure the face. `:shotSize?`Shot size: ${shotSize}. Use a genuinely distinct camera distance and subject proportion while preserving the same axis and room anchors; do not digitally crop or scale another shot. `:'';
 if(plannedScene){
  if(plannedScene.setCameraSeating?.fixedOpeningLocks)authority+=`\nHard source door/window positions (never relocate for composition): ${JSON.stringify(plannedScene.setCameraSeating.fixedOpeningLocks)}. A wall label is not permission to place a door at that wall's center. Preserve the exact source relationship to the office desk and reception area. `;
  if(plannedScene.topViewImage){
   const activeId=shot.cameraId,activeCamera=camera,anchors=world.backgroundDirections[activeCamera.backgroundDirection]??[];
   authority+=`\nImage${expected.indexOf(plannedScene.topViewImage)+1} is the checked top-view blocking/camera diagram, planning guidance only. ACTIVE camera for THIS image: ${JSON.stringify({cameraId:activeId,camera:activeCamera,visibleBackground:anchors})}. `;
   authority+=req.stage==='hero'?'Generate the full-cast normal-perspective Hero from this active primary camera. ':'Generate only the current normal-perspective shot from THIS active camera. The Hero reference supplies fixed seats/room identity, NOT its camera angle or its visible background. A reverse angle must NOT copy the Hero background behind the other actor. ';
   authority+='Keep fixed actors and room; camera changes viewpoint, not their seats. ';
  }else authority+=`\nEnvironment decision: ${JSON.stringify(plannedScene.environmentStrategy)}. Complete the isometric room before top-view camera planning. `;
 }
 const cropInstruction=shotSize==='close'?' CHEST-UP speaking shot: show the complete head, shoulders and upper chest naturally. Do NOT use a head-only, face-filling or extreme close-up. Preserve the actual offscreen/foreground relation; never invent an addressee fragment. ':shotSize==='medium'?' WAIST-UP relational speaking shot, visibly wider than the chest-up shot. Do not produce a face-filling portrait. ':'';
 const closedMouth=(req.stage==='hero'||shot?.speaker)?' The plate mouth is normally closed: lips together in a shuttle shape, no teeth, no open oral cavity. Mouth shapes are replaced later and must not be drawn open on this plate. ':'';
 const prompt='Output canvas: '+(req.canvas??plan.canvas)+' pixels; compose exactly for this aspect ratio.\n'+authority+'\n'+Object.entries(sections).map(([k,v])=>k+': '+v).join('\n')+'\n'+(shot?.speaker?`Actual speaker ${shot.speaker}; face view ${shot.faceView}; address ${shot.addressee??'the planned listener'}. `:'')+frontalSpeakerGaze(shot,sections)+framing+cropInstruction+closedMouth+'Full new complete image; references are not edit targets. No baked lettering, no new cast or portraits. Keep supported hands/props and the same fixed room.';
 const counts={};for(const a of req.attempts??[])if(a.status!=='resolved'&&a.productionPlanSha256===req.productionPlan.sha256)counts[a.errorClass]=(counts[a.errorClass]??0)+1;if(Object.values(counts).some(n=>n>=2))throw Error('Same-input repeated failure: change actual production inputs before another generation');
 return {schemaVersion:2,requestId:crypto.randomUUID(),workflowProfile:'news-story-v5',classification:'production-preflight',stage:req.stage,shotId:sid,sceneImage:shot?`assets/scenes/${sid}.png`:null,assetImage:shot?null:'assets/environment/isometric-room.png',generationMode:'new-full-generation',productionPlan:{file:pf,sha256:sha(pf)},videoDesignLock:df,visibleRoles:shot?.visibleRoles??[],visibleSpeakingRole:shot?.speaker??null,faceView:shot?.faceView??null,shotSize,relationshipForeground,canvas:req.canvas??plan.canvas,camera,plannedScene,userSpatialAuthority,actualImageInputs:expected,inputBindings:expected.map(f=>({file:f,sha256:sha(f),bytes:fs.statSync(f).size})),referenceMethod:'speaker-master-story-v1',sourceRequest:{file:path.resolve(input),sha256:sha(input)},prompt,promptSha256:crypto.createHash('sha256').update(prompt).digest('hex'),uploadBytes:expected.reduce((n,f)=>n+fs.statSync(f).size,0),compiledAt:new Date().toISOString(),qaPassed:false,visualOnlyAuthorization:deferredVisualOnly,productionAnimationAllowed:false,limits:'Actual production inputs and methods only. Generated artwork identity, angle, continuity, contacts and naturalness require actual acceptance.'};
}
