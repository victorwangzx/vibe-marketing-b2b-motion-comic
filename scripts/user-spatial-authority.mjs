import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
const digest=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
export function inspectUserSpatialAuthority(plan,planFile,world,shot,stage){
 const base=path.dirname(planFile),stateFile=path.join(base,'execution-state.json');
 const active=fs.existsSync(stateFile)?JSON.parse(fs.readFileSync(stateFile,'utf8')).repairRequest?.spatialAuthority:null;
 const declaration=plan.userSpatialAuthority;
 if(active&&!declaration)throw Error('Active user spatial authority must be consumed; old inferred blocking is rejected');
 if(!declaration)return null;
 const bound=(v)=>{if(!v?.file||!v.sha256)throw Error('User spatial authority needs actual file/SHA');let f=path.resolve(base,v.file);if(!fs.existsSync(f)||digest(f)!==v.sha256)throw Error('User spatial authority/source changed: '+f);return f;};
 const af=bound(declaration);if(active&&(bound(active)!==af||active.sha256!==declaration.sha256))throw Error('Actual user spatial authority differs from current project lock');
 const a=JSON.parse(fs.readFileSync(af,'utf8'));if(!a.authority?.startsWith('user-explicit-')||!a.userQuotes?.length)throw Error('Actual explicit user spatial instructions missing');
 const reference=bound(a.referenceImage??a.readableDerivative),planningDiagram=a.planningDiagram?bound(a.planningDiagram):null,c=world.userBlockingContract;
 if(!c||bound(c.authority)!==af||c.authority.sha256!==declaration.sha256)throw Error('World does not implement actual user spatial authority');
 const i=a.interpretation,assignments=[['Camera1',i.camera1],['Camera2',i.camera2],['Camera3',i.camera3]].filter(([,v])=>v);
 for(const [name,required] of assignments){const actual=c.cameraAssignments?.[name];if(!actual||actual.role!==required.role||actual.view!==required.view)throw Error('User camera/role/view mapping changed: '+name);}
 if(i.camera1?.priority?.includes('main')&&c.cameraAssignments.Camera1.main!==true)throw Error('User main camera identity lost');
 const core=i.camera1?.role;for(const other of [i.camera2?.role,i.camera3?.role].filter(Boolean)){
 const r=c.shoulderRelations?.find(r=>r.pair?.length===2&&r.pair.includes(core)&&r.pair.includes(other));
 if(!r||r.parallel!==true||r.facing!=='each-other'||r.feetFixed!==true)throw Error('User shoulder-axis/facing/fixed-feet relation missing');}
 if(i.frontView&&c.frontViewForegroundRequired!==true)throw Error('User frontal over-shoulder relation lost');
 if(i.backgrounds){const dirs=assignments.map(([,v])=>c.backgroundBindings?.[v.role]);if(dirs.some(v=>!v?.directionKey||!v?.anchors?.length||!v.roomReference))throw Error('Actual same-room background anchors missing');for(const d of dirs)bound(d.roomReference);if(dirs[0].directionKey===dirs[1].directionKey||dirs[1].directionKey!==dirs[2].directionKey)throw Error('User two-direction background ownership changed');if(new Set(dirs.map(v=>bound(v.roomReference))).size!==1)throw Error('Backgrounds must be derived from one actual isometric room');}
 if(shot?.speaker){const camera=world.cameras?.[shot.cameraId];const baseCamera=c.cameraAssignments[camera?.baseUserCameraId];if(!baseCamera||baseCamera.role!==shot.speaker)throw Error('Shot uses wrong user role camera');if(shot.faceView==='front'){const f=shot.relationshipForeground;if(!f||f.role!==shot.addressee||f.occludesSpeakerFeatures!==false||!f.fragment?.includes('shoulder'))throw Error('Frontal shot must include actual interlocutor shoulder foreground');}}
 return {file:af,sha256:digest(af),planningDiagram,referenceImage:reference,referenceSha256:digest(reference),userQuotes:a.userQuotes,contract:c,limits:'User input and camera/body/background consistency only; generated pixels still require independent review.'};
}
