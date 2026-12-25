#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {ALL_PHASES,sequenceFor} from './production-workflow.mjs';

const flag = process.argv.indexOf('--state');
if (flag < 0 || !process.argv[flag+1]) {
  console.error('Usage: node validate-execution-state.mjs --state <execution-state.json>');
  process.exit(2);
}
const statePath = path.resolve(process.argv[flag+1]);
const state = JSON.parse(fs.readFileSync(statePath,'utf8'));
const skill = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const digest = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const errors=[];
const phases = ALL_PHASES;
const canonicalSequence = sequenceFor(state);
if(![1,2].includes(state.schemaVersion)) errors.push('schemaVersion must be 1 or 2');
if(!phases.has(state.activePhase)) errors.push('invalid activePhase');
if(state.skill!=='vibe-marketing-b2b-motion-comic') errors.push('skill mismatch');
if(!['single-phase','full-video'].includes(state.workflowMode)) errors.push('invalid workflowMode');
if(state.workflowMode==='full-video'){
  if(JSON.stringify(state.phaseSequence)!==JSON.stringify(canonicalSequence)) errors.push('full-video phaseSequence differs from its production workflow version');
  const active=state.activePhase==='repair' ? state.returnPhase : state.activePhase;
  const index=canonicalSequence.indexOf(active);
  if(index<0) errors.push('invalid full-video active/return phase');
  else if(JSON.stringify(state.completedPhases)!==JSON.stringify(canonicalSequence.slice(0,index))) errors.push('completedPhases must be the contiguous prefix before active phase');
  if(state.activePhase==='repair' && !canonicalSequence.includes(state.returnPhase)) errors.push('repair requires valid returnPhase');
  if(!state.goal || !['pending','active','conflict','needs-human-assistance','complete'].includes(state.goal.toolStatus)) errors.push('full-video requires valid goal state');
  if(!state.timing || !['running','paused','completed'].includes(state.timing.status)) errors.push('full-video requires timing state');
  else {
    const allVisits=Object.values(state.timing.phaseVisits??{}).flat();
    const open=allVisits.filter(item=>!item.completedAt);
    if(state.timing.status==='completed'){
      if(open.length) errors.push('completed timing cannot have open phase visits');
      if(state.activePhase!=='delivery'||!state.timing.completedAt) errors.push('completed timing requires delivery and completedAt');
    } else {
      if(open.length!==1||open[0]?.phase!==state.activePhase) errors.push('timing must have exactly one open visit for activePhase');
      if(state.timing.status==='paused'&&!state.timing.currentPause) errors.push('paused timing requires currentPause');
      if(state.timing.status==='running'&&state.timing.currentPause) errors.push('running timing cannot have currentPause');
    }
  }
}
const skillVersion=fs.readFileSync(path.join(skill,'SKILL.md'),'utf8').match(/version:\s*"([^"]+)"/)?.[1];
if(state.schemaVersion===2 && state.skillVersion!==skillVersion) errors.push(`skillVersion stale: ${state.skillVersion} != ${skillVersion}`);
const expected=`rules/capsules/${state.activePhase}.md`;
if(state.phaseCapsule?.path!==expected) errors.push(`capsule path must be ${expected}`);
const capsule=path.join(skill,expected);
if(!fs.existsSync(capsule)) errors.push('capsule missing');
else if(state.phaseCapsule?.sha256!==digest(capsule)) errors.push('capsule SHA stale');
if(state.remoteAssetPolicy?.visibleRolesOnly!==true) errors.push('visibleRolesOnly must be true');
if(state.schemaVersion===2 && (state.remoteAssetPolicy?.proxyRequired!==false||state.remoteAssetPolicy?.referenceMethod!=='speaker-master-story-v1')) errors.push('v5 uses original speaker masters without proxy generation');
for(const item of state.detailedRules||[]){
  const p=path.join(skill,item.path||'');
  if(!item.path?.startsWith('rules/') || !fs.existsSync(p)) errors.push(`invalid detailed rule: ${item.path}`);
  else if(item.sha256!==digest(p)) errors.push(`stale detailed rule SHA: ${item.path}`);
}
if(errors.length){console.error(errors.join('\n'));process.exit(1)}
console.log(JSON.stringify({ok:true,phase:state.activePhase,capsule:expected},null,2));
