// Actual compiler regression using synthetic bindings, never artwork acceptance.
import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {spawnSync} from 'node:child_process';import {fileURLToPath} from 'node:url';import {spatialTestFixture} from './spatial-test-fixture.mjs';
const args=process.argv.slice(2),get=k=>args[args.indexOf(k)+1];
const design=get('--design-lock'),report=get('--report'),work=get('--workdir');
if(!design||!report||!work)throw Error('Need --design-lock --report --workdir');
fs.mkdirSync(work,{recursive:true});const root=fs.mkdtempSync(path.join(path.resolve(work),'reference-fixture-')),skill=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex'),put=(n,j)=>{const f=path.join(root,n);fs.writeFileSync(f,JSON.stringify(j));return f},bind=file=>({file,sha256:sha(file)});const rows=[];
try{
 let req=spatialTestFixture(root),mf=req.spatialMasters.file,m=JSON.parse(fs.readFileSync(mf));
 const master=path.join(root,'synthetic-master.txt'),card=path.join(root,'synthetic-card.txt');fs.writeFileSync(master,'SYNTHETIC master identity binding only');fs.writeFileSync(card,'SYNTHETIC role card binding only');
 const local=put('local-masters.json',{roles:{victor:{master,masterSha256:sha(master),roleCard:card,roleCardSha256:sha(card)}}});
 const policy=put('policy.json',{mode:'hero-environment-only',userInstruction:'Synthetic test of explicit project two-reference decision; not user approval or artwork QA'});
 m.generationReferencePolicy=bind(policy);m.localCharacterMasters=bind(local);
 const cr=m.coreMaster.review.file,review=JSON.parse(fs.readFileSync(cr));review.identityRoles=['victor'];fs.writeFileSync(cr,JSON.stringify(review));m.coreMaster.review=bind(cr);fs.writeFileSync(mf,JSON.stringify(m));
 req={...req,shotId:'S01T02',sceneImage:'assets/scenes/S01T02.png',canvas:'1080x1920',camera:{},visibleRoles:['victor'],references:[],referencePolicy:m.generationReferencePolicy,actualImageInputs:[m.coreMaster.image.file,m.layoutMaster.image.file],videoDesignLock:path.resolve(design),prompt:'Generate one independent complete narrative scene from the reviewed Hero and environment images. Preserve the same fixed world, actual camera and existing character identity. No extra role references.'};
 const originals=new Map([mf,cr,master,local].map(f=>[f,fs.readFileSync(f)]));
 function run(name,mutate,expect){for(const [f,b]of originals)fs.writeFileSync(f,b);const q=structuredClone(req);mutate(q);q.spatialMasters=bind(mf);const input=put('request.json',q),output=path.join(root,'compiled.json');fs.rmSync(output,{force:true});const r=spawnSync('node',[path.join(skill,'scripts/compile-generation-request.mjs'),'--input',input,'--output',output],{encoding:'utf8'});if((r.status===0)!==expect)throw Error(name+': '+r.stdout+r.stderr);if(!expect&&fs.existsSync(output))throw Error('Rejected input wrote compiled output');if(expect){const c=JSON.parse(fs.readFileSync(output));if(c.actualImageInputs.length!==2||c.references.length||c.referenceAudit.mode!=='hero-environment-only')throw Error('Actual compiler lost two-reference selection')};rows.push({name,passed:true,accepted:expect,detail:expect?'Actual compiled output contains exactly two images and no role references':r.stderr.trim()})}
 run('Hero+environment technical positive',()=>{},true);
 run('old extra role upload rejected',q=>{q.references=[{role:'victor',kind:'proxy',path:master}];q.actualImageInputs.push(master)},false);
 run('missing Hero rejected',q=>q.actualImageInputs=q.actualImageInputs.slice(1),false);
 run('missing selected policy rejected',q=>delete q.referencePolicy,false);
 run('Hero review identity coverage missing rejected',()=>{const r=JSON.parse(fs.readFileSync(cr));delete r.identityRoles;fs.writeFileSync(cr,JSON.stringify(r));const j=JSON.parse(fs.readFileSync(mf));j.coreMaster.review=bind(cr);fs.writeFileSync(mf,JSON.stringify(j))},false);
 run('rejected Hero cannot be referenced',()=>{const r=JSON.parse(fs.readFileSync(cr));r.status='rejected';fs.writeFileSync(cr,JSON.stringify(r));const j=JSON.parse(fs.readFileSync(mf));j.coreMaster.review=bind(cr);fs.writeFileSync(mf,JSON.stringify(j))},false);
 run('local original authority drift rejected',()=>fs.writeFileSync(master,'CHANGED'),false);
 run('different Hero image rejected',q=>q.actualImageInputs[0]=master,false);
 const result={passed:true,scope:'Synthetic actual compiler/input/output regression only; no actual Hero, image geometry, audio or C1 acceptance',cases:rows};fs.mkdirSync(path.dirname(report),{recursive:true});fs.writeFileSync(report,JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({passed:true,cases:rows.length,report}));
}finally{fs.rmSync(root,{recursive:true,force:true})}
