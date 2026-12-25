#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const args=Object.fromEntries(process.argv.slice(2).reduce((rows,value,index,all)=>{if(value.startsWith('--'))rows.push([value.slice(2),all[index+1]&&!all[index+1].startsWith('--')?all[index+1]:true]);return rows},[]));
const reasons=new Set(['user-confirmation','human-qa','external-service','execution-blocked','other']);
if(!args.state || !['pause','resume'].includes(args.action) || (args.action==='pause'&&!reasons.has(args.reason))){
  console.error('Usage: node record-execution-pause.mjs --state <file> --action pause --reason <user-confirmation|human-qa|external-service|execution-blocked|other> | --action resume');
  process.exit(2);
}
const statePath=path.resolve(args.state),state=JSON.parse(fs.readFileSync(statePath,'utf8')),now=new Date();
if(state.workflowMode!=='full-video'||!state.timing){console.error('timing is only available for full-video');process.exit(1)}
const visits=state.timing.phaseVisits?.[state.activePhase]??[];
const visit=[...visits].reverse().find(item=>!item.completedAt);
if(!visit){console.error('no open visit for active phase');process.exit(1)}
if(args.action==='pause'){
  if(state.timing.status!=='running'||state.timing.currentPause){console.error('timing is not in resumable running state');process.exit(1)}
  state.timing.status='paused';state.timing.currentPause={reason:args.reason,startedAt:now.toISOString()};
}else{
  if(state.timing.status!=='paused'||!state.timing.currentPause){console.error('timing is not paused');process.exit(1)}
  const pause={...state.timing.currentPause,completedAt:now.toISOString()};
  pause.seconds=Math.max(0,(now-new Date(pause.startedAt))/1000);
  visit.pauses.push(pause);visit.pausedSeconds=(visit.pausedSeconds??0)+pause.seconds;
  state.timing.status='running';state.timing.currentPause=null;
}
state.updatedAt=now.toISOString();fs.writeFileSync(statePath,JSON.stringify(state,null,2)+'\n');
console.log(JSON.stringify({ok:true,status:state.timing.status,phase:state.activePhase,pause:state.timing.currentPause},null,2));
