import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {inspectKnownFeatureFacing} from './known-feature-facing.mjs';
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
export function visualOnlyAuthorization(plan,base){
 if(!plan.visualOnlyAuthorization)return null;
 const b=plan.visualOnlyAuthorization,f=path.resolve(base,b.file);if(sha(f)!==b.sha256)throw Error('Visual-only user authorization changed');
 const a=JSON.parse(fs.readFileSync(f)),sf=path.resolve(base,'../../notes/execution-state.json');
 const alternative=path.resolve(base,'../notes/execution-state.json');const stateFile=fs.existsSync(sf)?sf:alternative;
 if(!fs.existsSync(stateFile))throw Error('Current project authorization state missing');
 const recorded=JSON.parse(fs.readFileSync(stateFile)).visualWorkAuthorization;
 if(a.actor!=='user'||!a.evidence||!a.scope?.includes('Static visual')||!a.deferred?.includes('frozen speech master')||recorded?.sha256!==b.sha256)throw Error('Explicit current user instruction needed for visuals before audio approval');
 return {file:f,sha256:b.sha256,evidence:a.evidence,scope:'Static visuals only; speech freeze, final timing and blink plans deferred; no animation/final approval'};
}
export function requirePreimageReadiness(plan,world,masters,base,masterBase=base){
 const bound=(b,root=base)=>{if(!b?.file||!b.sha256)throw Error('Pre-image input needs file/SHA');const f=path.resolve(root,b.file);if(sha(f)!==b.sha256)throw Error('Pre-image input changed');return f;};
 const rf=bound(plan.preImageReadiness),r=JSON.parse(fs.readFileSync(rf)),rb=path.dirname(rf);
 const deferred=visualOnlyAuthorization(plan,base);
 const master=deferred?null:bound(plan.speechMaster),timing=deferred?null:JSON.parse(fs.readFileSync(bound(plan.speechTiming)));
 if(!deferred&&timing.masterSha256!==sha(master))throw Error('Pre-image timing does not bind frozen audio');
 const timeline=deferred?null:JSON.parse(fs.readFileSync(bound(r.timeline,rb))),byId=deferred?null:new Map(timeline.shots.map(s=>[s.id,s]));
 if(!deferred&&byId.size!==plan.shots.length)throw Error('Pre-image timeline shot count differs');
 const used=new Map();
 for(const s of plan.shots){const t=byId?.get(s.id);if(!deferred&&(!t||t.startFrame!==s.startFrame||t.endFrame!==s.endFrame||!(s.endFrame>s.startFrame)))throw Error('Legal cut windows must be settled before image generation');
  if(!s.speaker||s.visibleSpeaker===false)continue;
  const camera=world.cameras[s.cameraId];if(!camera||camera.targetRole!==s.speaker||camera.viewType!==s.faceView)throw Error('Camera does not cover actual speaker/view');
  const views=used.get(s.speaker)??new Map();if(views.has(s.faceView)&&views.get(s.faceView)!==s.cameraId)throw Error('Use one camera position per person/front or three-quarter direction');views.set(s.faceView,s.cameraId);used.set(s.speaker,views);
  const m=masters[s.speaker];const original=path.resolve(masterBase,m.file??m.image??(typeof m.master==='string'?m.master:m.master?.file)??'');
  const cap=r.featureSources?.find(x=>x.role===s.speaker&&x.view===s.faceView);if(!cap)throw Error('Read current frozen source capability before Hero: '+s.speaker+'/'+s.faceView);
  const source=bound(cap.openEye,rb),manifestFile=bound(cap.manifest,rb),manifest=JSON.parse(fs.readFileSync(manifestFile));const entry=manifest.views?.[s.faceView]?.eyes?.states?.OPEN??manifest.states?.eyes?.OPEN;const declared=typeof entry==='string'?entry:(entry?.file??entry?.path);if(!declared||path.resolve(path.dirname(manifestFile),declared)!==source)throw Error('OPEN is not the current role/view manifest source');if(manifest.role!==s.speaker)throw Error('Wrong character source capability');if(!cap.observation?.reviewer||!cap.observation?.findings)throw Error('Actual native source direction/scale inspection required');
  // Existing facing policy remains authoritative; do not invent mirrored eye sources.
  inspectKnownFeatureFacing(original,s.faceView,world.actors[s.speaker],camera);
  if(!source.endsWith('.png'))throw Error('Use actual current eye PNG, not a generic view label');
 }
 const roles=new Set([...used.keys()]);
 if(deferred)return {passed:true,roles:[...roles],visualOnlyAuthorization:deferred,audioFrozen:false,productionAnimationAllowed:false,scope:'Current frozen source capability only; user explicitly deferred audio/timing/blink checks for static visuals'};
 for(const b of r.blinkPlans??[]){const p=JSON.parse(fs.readFileSync(bound(b,rb)));if(p.status!=='planned'||p.sourceAudio?.sha256!==sha(master))throw Error('Unmet/stale blink plan before image generation');if(!roles.delete(p.role))throw Error('Duplicate/unplanned blink role');}
 if(roles.size)throw Error('Visible speech needs feasible blink windows before image generation');
 return {passed:true,roles:[...used.keys()],scope:'Frozen audio/cuts/current-source readiness; image results and native target landmarks still require actual review'};
}
