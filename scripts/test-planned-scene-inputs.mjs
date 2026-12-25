import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import assert from 'node:assert/strict';import {inspectPlannedScene} from './planned-scene-inputs.mjs';
const arg=n=>process.argv[process.argv.indexOf(n)+1],root=fs.mkdtempSync(path.join(path.resolve(arg('--workdir')),'scene-v660-')),checks=[];
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');const write=(n,d)=>{const f=path.join(root,n);fs.writeFileSync(f,JSON.stringify(d));return {file:f,sha256:sha(f)}};
const bound=b=>{assert(b?.file&&sha(b.file)===b.sha256);return b.file;};const test=(n,fn,negative=false)=>{if(negative)assert.throws(fn);else fn();checks.push({case:n,passed:true});};
try{
 const room=write('isometric.fixture',{synthetic:'accepted room identity, NOT artwork QA'}),image=write('top-view.fixture',{synthetic:'diagram identity'}),source=write('data-source.json',{value:3});
 const world={actors:{teacher:{}},cameras:{Camera1:{targetRole:'teacher',backgroundDirection:'A'}},backgroundDirections:{A:['window','table']}};const wf=write('world.json',world);
 const plan={world:wf,primaryCameraId:'Camera1',environmentStrategy:{mode:'reuse-existing-set',reason:'Existing compatible room',requiredElements:['table','window'],spatialRelationships:'table near window'},shots:[{id:'S01T01',speaker:'teacher',visibleRoles:['teacher'],visibleSpeaker:true,cameraId:'Camera1',shotSize:'wide',visualKind:'scene',visualPurpose:'establishing'}]};
 const design={planningPolicy:'scene-planning-v2',design:path.join(root,'design.md'),environmentDecision:{'环境选择':'reuse-existing-set','环境依据':'Existing compatible room','必要设施':'table、window','空间关系':'table near window','主机位':'Camera1','Camera1背景':'window、table','俯视规划图':image.file},shotPlanningSpecs:{S01T01:{visualPurpose:'establishing',cameraId:'Camera1',visibleSpeaker:'true'}},shotVisualKinds:{S01T01:'scene'}};
 const run=(p=plan,w=world,stage='hero',d=design)=>inspectPlannedScene(p,w,bound,root,d,stage,{image:room});
 test('isometric stage succeeds BEFORE top view and finalized Camera1',()=>{const p=structuredClone(plan);delete p.primaryCameraId;assert.equal(run(p,{...world,cameras:{}},'layout').topViewImage,null)});
 test('Hero cannot precede top-view planning',()=>run(),true);
 const review=write('diagram-review.json',{status:'reviewed',imageSha256:image.sha256,environmentImageSha256:room.sha256,worldSha256:wf.sha256,primaryCameraId:'Camera1',reviewer:'synthetic-interface-test-only',findings:'Not visual approval',unresolved:[]});plan.topViewPlanning={image,review};
 test('existing room -> top view -> Camera1 -> Hero',()=>assert.equal(run().isometricRoom,room.file));
 test('environment choice cannot be omitted',()=>{const p=structuredClone(plan);delete p.environmentStrategy;run(p)},true);
 test('new set requires real reference bindings',()=>{const p=structuredClone(plan),d=structuredClone(design);p.environmentStrategy.mode='new-project-set';d.environmentDecision['环境选择']='new-project-set';run(p,world,'layout',d)},true);
 test('new set with bound reference accepted before diagram',()=>{const p=structuredClone(plan),d=structuredClone(design);p.environmentStrategy.mode='new-project-set';p.environmentStrategy.sourceReferences=[room];d.environmentDecision['环境选择']='new-project-set';assert(run(p,world,'layout',d).environmentReferences.length)});
 test('changed room cannot reuse old diagram review',()=>{const changed=write('other-room.fixture',{different:true});inspectPlannedScene(plan,world,bound,root,design,'hero',{image:changed})},true);
 test('wrong Hero Camera1 rejected',()=>{const p=structuredClone(plan);p.shots[0].cameraId='Camera2';run(p)},true);
 test('shot specification cannot drift from design',()=>{const p=structuredClone(plan);p.shots[0].visualPurpose='data-display';run(p)},true);
 const p=structuredClone(plan),d=structuredClone(design);p.shots.push({id:'S01T02',speaker:null,visibleSpeaker:false,visibleRoles:[],cameraId:null,shotSize:'full-frame',visualKind:'graphic',visualPurpose:'data-display',dataDisplay:{content:'3 verified entries',readability:'one chart, local fonts',sourceBindings:[source]}});d.shotVisualKinds.S01T02='graphic';d.shotPlanningSpecs.S01T02={visualPurpose:'data-display',cameraId:'不适用',visibleSpeaker:'false',content:'3 verified entries',readability:'one chart, local fonts'};
 test('data-display specification and source bindings accepted',()=>run(p,world,'hero',d));
 test('data display without source rejected',()=>{const bad=structuredClone(p);bad.shots[1].dataDisplay.sourceBindings=[];run(bad,world,'hero',d)},true);
 fs.writeFileSync(arg('--report'),JSON.stringify({passed:true,checks,imagesViewed:0,generatedMedia:false,limits:'Synthetic bindings and real input consumer behavior, not artwork/diagram visual acceptance.'},null,2)+'\n');console.log(JSON.stringify({passed:true,tests:checks.length}));
}finally{fs.rmSync(root,{recursive:true,force:true});}
