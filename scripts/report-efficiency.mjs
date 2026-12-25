#!/usr/bin/env node
import {requireNotesReportOutput} from './report-output-policy.mjs';
import fs from 'node:fs';
import path from 'node:path';
import {readClock,renderTimingReport} from './work-item-clock.mjs';
import {sequenceFor} from './production-workflow.mjs';
import {validateClock} from './work-item-clock.mjs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const args=Object.fromEntries(process.argv.slice(2).reduce((rows,value,index,all)=>{if(value.startsWith('--'))rows.push([value.slice(2),all[index+1]&&!all[index+1].startsWith('--')?all[index+1]:true]);return rows},[]));
if(!args.state||!args.output){console.error('Usage: node report-efficiency.mjs --state <execution-state.json> --output <efficiency-report.md>');process.exit(2)}
const statePath=path.resolve(args.state),output=requireNotesReportOutput(statePath,args.output),state=JSON.parse(fs.readFileSync(statePath,'utf8')),now=new Date();
const sequence=sequenceFor(state);
if(state.workflowMode!=='full-video'||state.activePhase!=='delivery'||JSON.stringify(state.completedPhases)!==JSON.stringify(sequence.slice(0,-1))){console.error('full-video must reach delivery before efficiency reporting');process.exit(1)}
if(!state.timing||state.timing.currentPause){console.error('resume timing before efficiency reporting');process.exit(1)}
const delta=(end,start)=>Object.fromEntries(Object.keys(end).map(key=>[key,(end[key]??0)-(start[key]??0)]));
if(state.timing.status==='running'){
  const visit=[...(state.timing.phaseVisits.delivery??[])].reverse().find(item=>!item.completedAt);
  if(!visit){console.error('no open delivery timing visit');process.exit(1)}
  visit.completedAt=now.toISOString();visit.wallSeconds=Math.max(0,(now-new Date(visit.startedAt))/1000);visit.activeSeconds=Math.max(0,visit.wallSeconds-(visit.pausedSeconds??0));visit.metricsEnd={...state.metrics};visit.metricsDelta=delta(visit.metricsEnd,visit.metricsStart??{});
  state.timing.status='completed';state.timing.completedAt=now.toISOString();state.updatedAt=now.toISOString();
}
if(state.workItemTiming?.required){
 for(const phase of sequence){const check=validateClock(state,statePath,phase);if(!check.passed){console.error(check.errors.join('\n'));process.exit(1);}}
 const result=spawnSync(process.execPath,[fileURLToPath(new URL('./work-item-clock.mjs',import.meta.url)),'report','--state',statePath,'--out',output],{encoding:'utf8'});
 if(result.status!==0){console.error(result.stderr);process.exit(1);}
 state.goal.efficiencyReport=path.relative(path.dirname(statePath),output);fs.writeFileSync(statePath,JSON.stringify(state,null,2)+'\n');console.log(result.stdout);process.exit(0);
}
const phases=[...sequence,...((state.timing.phaseVisits.repair??[]).length?['repair']:[])];
const rows=phases.map(phase=>{
  const visits=state.timing.phaseVisits[phase]??[];
  const sum=key=>visits.reduce((total,item)=>total+(item[key]??0),0);
  const metric=key=>visits.reduce((total,item)=>total+(item.metricsDelta?.[key]??0),0);
  return {phase,visits:visits.length,active:sum('activeSeconds'),paused:sum('pausedSeconds'),wall:sum('wallSeconds'),imagegen:metric('imagegenCalls'),retries:metric('sameClassRetries'),ruleChars:metric('ruleInputChars')};
});
const fmt=seconds=>`${(seconds/60).toFixed(2)}分钟`;
const maxBy=key=>rows.reduce((a,b)=>b[key]>a[key]?b:a,rows[0]);
const activeMax=maxBy('active'),waitMax=maxBy('paused'),retryMax=maxBy('retries'),callMax=maxBy('imagegen'),charsMax=maxBy('ruleChars');
const findings=[`- 活动时间最高：${activeMax.phase}（${fmt(activeMax.active)}），是本次首要效率复核候选。`];
if(retryMax.retries>0)findings.push(`- 同类重试最高：${retryMax.phase}（${retryMax.retries}次），存在返工证据。`);
if(callMax.imagegen>0)findings.push(`- ImageGen调用最高：${callMax.phase}（${callMax.imagegen}次），应核对镜头前检和母版复用。`);
if(waitMax.paused>0)findings.push(`- 等待时间最高：${waitMax.phase}（${fmt(waitMax.paused)}）。这是等待/人工辅助，不直接判为执行低效。`);
const recommendations=[];
if(retryMax.retries>0)recommendations.push(`- 针对${retryMax.phase}：把本次最高频失败类别前移到prompt编译或生产前检，目标是减少同类重复生成。`);
if(callMax.imagegen>1)recommendations.push(`- 针对${callMax.phase}：复核逐镜设计锁、可见角色白名单和固定世界母版是否在首次请求前完整消费。`);
if(charsMax.ruleChars>0)recommendations.push(`- 针对${charsMax.phase}：检查是否深读了未触发规则，优先收紧阶段胶囊路由，减少重复规则输入。`);
recommendations.push(`- 针对${activeMax.phase}：拆分其活动时间构成，优先自动化重复文件处理、校验或登记动作；不能仅因阶段本身工作量大就删减质量门槛。`);
const table=rows.map(row=>`| ${row.phase} | ${row.visits} | ${fmt(row.active)} | ${fmt(row.paused)} | ${fmt(row.wall)} | ${row.imagegen} | ${row.retries} | ${row.ruleChars} |`).join('\n');
const workFile=path.resolve(path.dirname(statePath),state.workItemTiming?.file??'work-item-clock.json');
const moduleReport=fs.existsSync(workFile)?renderTimingReport(readClock(workFile),workFile):'模块实测缺失：仅有阶段窗口，无法判断模块首次/返修净用时及并行；不得宣称统计完整。';
if(state.workItemTiming?.required&&!fs.existsSync(workFile))throw Error('Required work-item timing missing');
if(fs.existsSync(output))throw Error('Use a new versioned report output; preserve prior report');
const text=`# Motion Comic任务效率报告\n\n- 项目：${state.project}\n- Skill版本：${state.skillVersion}\n- 开始：${state.timing.startedAt}\n- 完成：${state.timing.completedAt}\n\n## 阶段窗口（辅助核对，不作为模块净工时）\n\n| 阶段 | 访问次数 | 活动用时 | 等待用时 | 总用时 | ImageGen调用 | 同类重试 | 规则输入字符 |\n|---|---:|---:|---:|---:|---:|---:|---:|\n${table}\n\n## 效率判断\n\n${findings.join('\n')}\n\n## Skill优化建议\n\n${recommendations.join('\n')}\n\n> 本报告依据execution-state中的阶段计时和计量生成。等待用户确认、人工QA或外部服务与执行效率分开呈现；自动统计不替代对真实产物的质量验收。\n`;
fs.mkdirSync(path.dirname(output),{recursive:true});fs.writeFileSync(output,text+'\n\n'+moduleReport);
state.goal.efficiencyReport=path.relative(path.dirname(statePath),output);state.goal.updatedAt=now.toISOString();fs.writeFileSync(statePath,JSON.stringify(state,null,2)+'\n');
console.log(JSON.stringify({ok:true,output,rows},null,2));
