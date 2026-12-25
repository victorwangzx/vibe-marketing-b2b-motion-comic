#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const skill=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
const registryPath=path.join(skill,'rules','registry.json');
const data=JSON.parse(fs.readFileSync(registryPath,'utf8'));
const version=fs.readFileSync(path.join(skill,'SKILL.md'),'utf8').match(/version:\s*"([^"]+)"/)?.[1];
const phases=['planning','script','audio','scene','animation','video-delivery','copy-cover','delivery','repair'];
const phaseScopes=phases.map(x=>`phase-${x}`);
data.version=version;
data.scopes=[...new Set([...data.scopes.filter(x=>!x.startsWith('phase-')&&x!=='planning'&&x!=='copy-cover'&&x!=='animation'&&x!=='repair'),...phaseScopes])];
const remap={
  'decision-lock':['design','copy','repair'],
  'execution-contract':['recovery','delivery'],
  'module-contract':['recovery'],
  'workflow':['recovery'],
  'complete-delivery-checklist':['delivery']
};
for(const rule of data.rules) if(remap[rule.id]) rule.scopes=remap[rule.id];
const additions=[
  {id:'production-workflow',file:'rules/production-workflow.md',scopes:phaseScopes,requires:[]},
  {id:'qa-acceptance',file:'rules/qa-acceptance.md',scopes:['scene','audio','animation','delivery','phase-video-delivery','phase-copy-cover'],requires:['production-workflow']},
  {id:'phase-router',file:'rules/phase-router.md',scopes:['all'],requires:[]},
  {id:'goal-efficiency',file:'rules/goal-efficiency.md',scopes:['phase-planning','phase-delivery'],requires:['phase-router']},
  ...phases.map(id=>({id:`capsule-${id}`,file:`rules/capsules/${id}.md`,scopes:[`phase-${id}`],requires:['phase-router']}))
];
for(const add of additions){
  const old=data.rules.find(x=>x.id===add.id);
  if(old) Object.assign(old,add,{owner:'vibe-marketing-b2b-motion-comic'});
  else data.rules.push({...add,owner:'vibe-marketing-b2b-motion-comic',sha256:''});
}
for(const id of ['capsule-planning','capsule-delivery']){
  const rule=data.rules.find(item=>item.id===id);
  if(rule) rule.requires=[...new Set([...(rule.requires??[]),'goal-efficiency'])];
}
for(const rule of data.rules){
  const p=path.join(skill,rule.file);
  if(!fs.existsSync(p)) throw new Error(`Missing registry file: ${rule.file}`);
  rule.sha256=crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
}
const scriptIds=['production-workflow','record-production-output','story-scene-request','self-test-story-production','self-test-story-scene'];
for(const id of scriptIds){const file=`scripts/${id}.${id==='self-test-story-scene'?'py':'mjs'}`;if(!data.scripts.find(x=>x.id===id))data.scripts.push({id,file,scopes:['phase-scene','phase-delivery']});}
for(const row of [...data.scripts,...(data.sharedToolSnapshots??[])]){const file=path.join(skill,row.file);if(fs.existsSync(file))row.sha256=crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');}
const workspace=process.argv.includes('--workspace')?path.resolve(process.argv[process.argv.indexOf('--workspace')+1]):process.cwd();
for(const row of data.sharedRuntimeSources??[]){const file=path.join(workspace,row.source);if(fs.existsSync(file))row.sha256=crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');}
data.rules.sort((a,b)=>a.id.localeCompare(b.id));
fs.writeFileSync(registryPath,JSON.stringify(data,null,2)+'\n');
console.log(JSON.stringify({ok:true,version,rules:data.rules.length,scopes:data.scopes},null,2));
