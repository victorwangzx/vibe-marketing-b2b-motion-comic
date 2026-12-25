#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {sequenceFor,inspectProductionOutputs} from './production-workflow.mjs';

const args = Object.fromEntries(process.argv.slice(2).reduce((rows,value,index,all)=>{
  if(value.startsWith('--')) rows.push([value.slice(2), all[index+1] && !all[index+1].startsWith('--') ? all[index+1] : true]);
  return rows;
},[]));
if(!args.state || !args.next){
  console.error('Usage: node advance-execution-phase.mjs --state <execution-state.json> --next <phase>');
  process.exit(2);
}
const statePath=path.resolve(args.state);
const state=JSON.parse(fs.readFileSync(statePath,'utf8'));
const skill=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
const sequence=sequenceFor(state);
const digest=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const now=new Date();
const metricSnapshot=()=>({...state.metrics});
const metricDelta=(end,start)=>Object.fromEntries(Object.keys(end).map(key=>[key,(end[key]??0)-(start[key]??0)]));
const visits=phase=>(state.timing.phaseVisits[phase]??=[]);
const startVisit=phase=>visits(phase).push({phase,startedAt:now.toISOString(),completedAt:null,wallSeconds:null,pausedSeconds:0,activeSeconds:null,pauses:[],metricsStart:metricSnapshot(),metricsEnd:null,metricsDelta:null});
const closeVisit=phase=>{
  const visit=[...visits(phase)].reverse().find(item=>!item.completedAt);
  if(!visit) throw new Error(`no open timing visit for ${phase}`);
  visit.completedAt=now.toISOString();
  visit.wallSeconds=Math.max(0,(now-new Date(visit.startedAt))/1000);
  visit.activeSeconds=Math.max(0,visit.wallSeconds-(visit.pausedSeconds??0));
  visit.metricsEnd=metricSnapshot();
  visit.metricsDelta=metricDelta(visit.metricsEnd,visit.metricsStart??{});
};
if(state.workflowMode!=='full-video'){
  console.error('phase advancement is only defined for workflowMode full-video');
  process.exit(1);
}
if(!state.timing || state.timing.status!=='running' || state.timing.currentPause){
  console.error('timing must be running and resumed before phase advancement');
  process.exit(1);
}
const current=state.activePhase;
if(args.next==='repair'){
  if(current==='repair' || !sequence.includes(current)){
    console.error('repair can only branch from a main full-video phase');
    process.exit(1);
  }
  closeVisit(current);
  state.returnPhase=current;
  state.activePhase='repair';
  startVisit('repair');
}else if(current==='repair'){
  if(args.next!==state.returnPhase){
    console.error(`repair must return to ${state.returnPhase}`);
    process.exit(1);
  }
  closeVisit('repair');
  state.activePhase=state.returnPhase;
  startVisit(state.returnPhase);
  delete state.returnPhase;
}else{
  const index=sequence.indexOf(current);
  const expected=sequence[index+1];
  if(!expected || args.next!==expected){
    console.error(`next phase must be ${expected ?? 'none'}`);
    process.exit(1);
  }
  const readiness=inspectProductionOutputs(state,current,statePath);
  if(!readiness.passed){console.error(readiness.errors.join('\n'));process.exit(1)}
  closeVisit(current);
  state.completedPhases=[...sequence.slice(0,index),current];
  state.activePhase=args.next;
  startVisit(args.next);
}
const capsuleRel=`rules/capsules/${state.activePhase}.md`;
state.phaseCapsule={path:capsuleRel,sha256:digest(path.join(skill,capsuleRel)),readAt:null};
state.updatedAt=now.toISOString();
fs.writeFileSync(statePath,JSON.stringify(state,null,2)+'\n');
console.log(JSON.stringify({ok:true,activePhase:state.activePhase,completedPhases:state.completedPhases,returnPhase:state.returnPhase??null},null,2));
