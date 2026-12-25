#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const args=Object.fromEntries(process.argv.slice(2).reduce((rows,value,index,all)=>{if(value.startsWith('--'))rows.push([value.slice(2),all[index+1]&&!all[index+1].startsWith('--')?all[index+1]:true]);return rows},[]));
const statuses=new Set(['pending','active','conflict','needs-human-assistance','complete']);
if(!args.state||!statuses.has(args.status)){console.error('Usage: node record-goal-status.mjs --state <file> --status <pending|active|conflict|needs-human-assistance|complete> [--goal-id <id>]');process.exit(2)}
const statePath=path.resolve(args.state),state=JSON.parse(fs.readFileSync(statePath,'utf8'));
if(state.workflowMode!=='full-video'||!state.goal){console.error('goal state is only available for full-video');process.exit(1)}
state.goal.toolStatus=args.status;if(args['goal-id'])state.goal.toolGoalId=args['goal-id'];state.goal.updatedAt=new Date().toISOString();state.updatedAt=state.goal.updatedAt;
fs.writeFileSync(statePath,JSON.stringify(state,null,2)+'\n');console.log(JSON.stringify({ok:true,goal:state.goal},null,2));
