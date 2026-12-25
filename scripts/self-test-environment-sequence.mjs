// Synthetic binding tests; never evidence of actual artwork quality.
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import crypto from 'node:crypto';import {spawnSync} from 'node:child_process';import {fileURLToPath} from 'node:url';import {spatialTestFixture} from './spatial-test-fixture.mjs';
const skill=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),root=fs.mkdtempSync(path.join(os.tmpdir(),'environment-sequence-'));
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');const write=(f,j)=>fs.writeFileSync(f,JSON.stringify(j));const cases=[];
try{
 const req=spatialTestFixture(root),mf=req.spatialMasters.file,good=JSON.parse(fs.readFileSync(mf));
 const run=(change,expected)=>{const m=structuredClone(good);change(m);write(mf,m);const request=path.join(root,'request.json');write(request,{...req,spatialMasters:{file:mf,sha256:sha(mf)}});const r=spawnSync('python3',[path.join(skill,'scripts/validate-spatial-masters.py'),'--request',request],{encoding:'utf8'});if((r.status===0)!==expected)throw Error(r.stdout+r.stderr);};
 run(()=>{},true);cases.push('actual-validator-isometric-pass');
 run(m=>m.layoutMaster.kind='top-down',false);cases.push('old-top-down-rejected');
 run(m=>delete m.environmentReferenceMode,false);cases.push('missing-sequence-rejected');
 run(m=>delete m.clearancePlan,false);cases.push('missing-clearance-rejected');
 run(m=>delete m.coreMaster.shotId,false);cases.push('missing-hero-shot-binding-rejected');
 run(m=>{const f=m.clearancePlan.file,j=JSON.parse(fs.readFileSync(f));j.states[0].equipment=[{id:'display',bounds:[1.2,1.2,1.8,1.8]}];const n=path.join(root,'collision.json');write(n,j);m.clearancePlan={file:n,sha256:sha(n)};},false);cases.push('actor-device-intersection-rejected');
 run(m=>{const f=m.coreMaster.review.file,j=JSON.parse(fs.readFileSync(f));delete j.bodyDeviceSeparation;const n=path.join(root,'missing-review.json');write(n,j);m.coreMaster.review={file:n,sha256:sha(n)};},false);cases.push('missing-actual-hero-review-rejected');
 const userTopDown=m=>{m.environmentReferenceMode='top-down-hero-v1';m.layoutMaster.kind='top-down';const f=path.join(root,'actual-user-selection.json');write(f,{selectedLayout:'top-down',userInstruction:'Test fixture: user explicitly selects top-down then hero',scope:'synthetic-test-only'});m.layoutSelectionAuthority={file:f,sha256:sha(f)};};
 run(userTopDown,true);cases.push('explicit-user-top-down-actual-entry-pass');
 run(m=>{userTopDown(m);delete m.layoutSelectionAuthority;},false);cases.push('top-down-without-user-authority-rejected');
 run(m=>{userTopDown(m);m.layoutSelectionAuthority.sha256='0'.repeat(64);},false);cases.push('stale-user-authority-rejected');
 console.log(JSON.stringify({passed:true,cases,scope:'Synthetic actual-entry regression, no visual approval'},null,2));
}finally{fs.rmSync(root,{recursive:true,force:true});}
