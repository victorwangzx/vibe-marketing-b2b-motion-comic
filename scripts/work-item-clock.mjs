#!/usr/bin/env node
import {requireNotesReportOutput} from './report-output-policy.mjs';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
export function unionMs(ranges){let total=0,end=-Infinity;for(const [a,b] of [...ranges].sort((x,y)=>x[0]-y[0])){if(b<a)throw Error('Invalid interval');total+=Math.max(0,b-Math.max(a,end));end=Math.max(end,b);}return total;}
export function readClock(file){return fs.existsSync(file)?JSON.parse(fs.readFileSync(file)):{schemaVersion:1,items:[],events:[]};}
export function summarize(clock){
 const rows=clock.items.map(i=>{let active=0,wait=0,last=i.startedAtMs,mode='active';const intervals=[];
 for(const e of clock.events.filter(e=>e.item===i.id&&e.type!=='start')){if(e.atMs<last)throw Error('Clock moved backwards');if(mode==='active'){active+=e.atMs-last;intervals.push([last,e.atMs]);}else wait+=e.atMs-last;last=e.atMs;if(e.type==='pause')mode='wait';if(e.type==='resume')mode='active';}
 return {...i,activeMinutes:active/60000,waitMinutes:wait/60000,intervals};});
 return {rows,projectActiveMinutes:unionMs(rows.flatMap(r=>r.intervals))/60000,effortMinutes:rows.reduce((v,r)=>v+r.activeMinutes,0),waitMinutes:rows.reduce((v,r)=>v+r.waitMinutes,0)};
}
export function renderTimingReport(clock,source='work-item-clock.json'){
 if(!clock.items.length||clock.items.some(i=>i.status!=='closed'))throw Error('Complete work-item timing required; phase windows cannot substitute');
 const r=summarize(clock),fmt=n=>n.toFixed(2),modules=new Map();
 const overlaps=(a,b)=>unionMs(a.intervals.flatMap(([x,y])=>b.intervals.map(([u,v])=>[Math.max(x,u),Math.min(y,v)]).filter(([u,v])=>v>u)));
 for(const i of r.rows){const k=i.module??i.phase;const g=modules.get(k)??{initial:0,revision:0,count:0,qa:0,ranges:[],peers:new Set()};
 if(i.kind==='initial')g.initial+=i.activeMinutes;
 if(i.kind==='revision'){g.revision+=i.activeMinutes;g.count++;}
 if(['qa','maintenance'].includes(i.kind))g.qa+=i.activeMinutes;
 g.ranges.push(...i.intervals);for(const j of r.rows)if(j.id!==i.id&&overlaps(i,j)>0)g.peers.add(`${j.module??j.phase}/${j.id}`);modules.set(k,g);}
 const wall=(Math.max(...r.rows.map(i=>i.completedAtMs))-Math.min(...r.rows.map(i=>i.startedAtMs)))/60000;
 const table=[...modules].map(([k,g])=>`| ${k} | ${fmt(g.initial)} | ${g.count} | ${fmt(g.revision)} | ${fmt(g.qa)} | ${fmt(unionMs(g.ranges)/60000)} | ${[...g.peers].join('、')||'无'} |`).join('\n');
 const detail=r.rows.map(i=>`| ${i.module??i.phase} | ${i.id} | ${i.kind} | ${fmt(i.activeMinutes)} | ${fmt(i.waitMinutes)} | ${i.parallelGroup??'无'} | ${i.reason||'首次制作或检查'} | ${i.result??''} |`).join('\n');
 return `# 工作项用时复盘

项目去重执行：${fmt(r.projectActiveMinutes)}分钟；工作量合计：${fmt(r.effortMinutes)}分钟；并行重叠抵扣：${fmt(r.effortMinutes-r.projectActiveMinutes)}分钟。首项开始至末项结束的经过时间：${fmt(wall)}分钟（包含等待及离线间隙，不等于净工时）。各项等待工作量：${fmt(r.waitMinutes)}分钟。

| 模块 | 首次制作（分钟） | 返修次数 | 返修合计（分钟） | 检查/维护（分钟） | 模块去重执行（分钟） | 实际并行对象 |
|---|---:|---:|---:|---:|---:|---|
${table}

| 模块 | 工作项 | 类型 | 执行（分钟） | 等待（分钟） | 并行组 | 工作/返修原因 | 结果 |
|---|---|---|---:|---:|---|---|---|
${detail}

## 效率与设备评估

执行者须据台账补充每个模块做了什么、费时原因与优化空间。实际重叠支持流程并行效率判断；不要把工作量合计当项目总耗时。结合真实CPU/GPU/显存/内存、队列及依赖证据，分析哪些独立任务可并行、当前受何限制、设备升级可支持的任务组合；未测提速仅列假设，不虚构收益或自动采购/安装。

## 资产梳理

执行者须盘点本次新增、改进及复用资源，完成实际归档后填下表；当前自动报告仅提供结构，未填写/未验证不得宣称资产梳理完成。无新增可复用项时说明检查范围及结论。

| 名称 | 类别（资产/工具） | 新增/改进/复用 | 原位置 | 权威位置 | 用途与适用边界 | 来源/权限与依赖 | 归档后验证证据 | 状态 |
|---|---|---|---|---|---|---|---|---|

可复用资产归工作区assets对应文件夹，工具归tools对应文件夹；已有权威位置只登记复用，项目中间原件与旧版本按当前清理规则处理，计时台账保存清理前SHA与原因，不要求保留废稿。须补充检查范围、项目专用/失败项与原因、待完善或需库级授权项、引用更新及实际加载/调用结果。不得自动改动冻结角色/feature库。资产归档检查与效率统计分别给出完成结论。

统计依据：${source}；原始时间戳保留毫秒，展示统一为分钟。首次制作与返修分开；模块内多个首次工作项求和，模块及项目去重列取执行区间并集。模块行和明细不得再累加到项目总耗时。旧记录缺少module时仅按phase汇总，不伪称细分模块计时。产出SHA只证明文件绑定，不证明工作内容及计时完整性。
`;
}
export function validateClock(state,stateFile,phase){
 if(!state.workItemTiming?.required)return {passed:true,legacy:true,errors:[]};
 const errors=[],f=path.resolve(path.dirname(stateFile),state.workItemTiming.file);if(!fs.existsSync(f))return {passed:false,errors:['Work-item clock missing; start before production.']};
 const c=readClock(f),rows=c.items.filter(i=>i.phase===phase);
 if(!rows.length)errors.push(`No timed work items for ${phase}`);
 if(c.items.some(i=>i.status!=='closed'))errors.push('Close or pause/resume/finish all work items before handoff.');
 for(const [name,b] of Object.entries(state.productionOutputs?.[phase]??{})){
 const actual=path.resolve(path.dirname(stateFile),b.file);
 // A completed phase may later be repaired in the explicit repair branch.
 // Preserve the actual work item's phase instead of relabelling its timer.
 if(!c.items.some(i=>i.status==='closed'&&i.outputs?.some(o=>o.file===actual&&o.sha256===b.sha256&&o.lifecycle!=='superseded-by-timed-revision')))errors.push(`Untimed production output: ${phase}.${name}`);
 }
 for(const i of rows){if(i.kind==='revision'&&!i.reason)errors.push('Revision reason required');for(const o of i.outputs??[]){
 if(o.lifecycle==='cleaned-intermediate'){
  const active=Object.values(state.productionOutputs??{}).some(outputs=>Object.values(outputs).some(b=>b?.file&&path.resolve(path.dirname(stateFile),b.file)===path.resolve(o.file)));
  if(active||fs.existsSync(o.file)||o.cleanup?.sha256!==o.sha256||!o.cleanup?.at||!o.cleanup?.reason)errors.push(`Invalid intermediate cleanup record: ${o.file}`);
 }else if(o.lifecycle==='superseded-by-timed-revision'){
  const next=o.supersededBy;
  const replacement=c.items.find(j=>j.id===next?.workItemId&&j.status==='closed'&&j.completedAtMs>=i.completedAtMs&&j.outputs?.some(n=>n.file===o.file&&n.sha256===next.sha256&&n.lifecycle!=='superseded-by-timed-revision'));
  if(!next?.reason||!next?.at||!replacement||next.sha256===o.sha256||!fs.existsSync(o.file)||hash(o.file)!==next.sha256)errors.push(`Invalid timed revision successor: ${o.file}`);
 }else if(!fs.existsSync(o.file)||hash(o.file)!==o.sha256)errors.push(`Timed output changed: ${o.file}`);
 }}
 return {passed:errors.length===0,errors};
}
function main(){
 const args=process.argv.slice(2),cmd=args.shift(),get=k=>{const n=args.indexOf('--'+k);return n<0?undefined:args[n+1];},sf=path.resolve(get('state')??'');if(!get('state'))throw Error('--state required');
 const state=JSON.parse(fs.readFileSync(sf)),f=path.resolve(path.dirname(sf),state.workItemTiming?.file??'work-item-clock.json'),c=readClock(f),now=Date.now();
 if(cmd==='start'){
 const id=get('id'),kind=get('kind'),reason=get('reason'),group=get('parallel-group');if(!id||!['initial','revision','qa','maintenance'].includes(kind)||c.items.some(i=>i.id===id))throw Error('Unique --id and valid --kind required');if(kind==='revision'&&!reason)throw Error('--reason required for revision');
 const open=c.items.filter(i=>i.status==='active');if(open.length&&(!group||open.some(i=>i.parallelGroup!==group)))throw Error('Pause current work or explicitly use the same parallel group');
 c.items.push({id,module:get('module')??get('phase')??state.activePhase,phase:get('phase')??state.activePhase,kind,reason:reason??'',parallelGroup:group??null,status:'active',startedAtMs:now,outputs:[]});c.events.push({type:'start',item:id,atMs:now});
 }else if(['pause','resume','stop'].includes(cmd)){
 const i=c.items.find(i=>i.id===get('id'));if(!i||i.status==='closed')throw Error('Open item required');if(cmd==='pause'&&i.status!=='active'||cmd==='resume'&&i.status!=='paused')throw Error('Invalid clock transition');if(cmd==='pause'&&!get('reason'))throw Error('Pause --reason required');
 if(cmd==='resume'){const other=c.items.filter(j=>j.id!==i.id&&j.status==='active');if(other.length&&(!i.parallelGroup||other.some(j=>j.parallelGroup!==i.parallelGroup)))throw Error('Concurrent foreground work must share a parallel group');}
 if(cmd==='stop'){if(!get('output')||!get('result'))throw Error('--output and --result required');for(const name of get('output').split(',')){const file=path.resolve(name);if(file===sf||file===path.resolve(f))throw Error('Mutable execution-state/clock cannot be an immutable work output; bind an actual artifact or a truthful stopped-run report');if(!fs.statSync(file).isFile())throw Error('Actual file required');i.outputs.push({file,sha256:hash(file)});}i.result=get('result');i.completedAtMs=now;}
 c.events.push({type:cmd,item:i.id,atMs:now,reason:get('reason')??null});i.status=cmd==='pause'?'paused':cmd==='resume'?'active':'closed';
 }else if(cmd==='check'){
 const r=validateClock(state,sf,get('phase')??state.activePhase);console.log(JSON.stringify(r));if(!r.passed)process.exitCode=1;return;
 }else if(cmd==='report'){
 if(c.items.some(i=>i.status!=='closed'))throw Error('Open timing item');const r=summarize(c),out=requireNotesReportOutput(sf,get('out')??'');if(!get('out')||fs.existsSync(out))throw Error('New --out required');const groups=new Map();for(const i of r.rows){const key=i.phase+' / '+i.kind;const g=groups.get(key)??{ranges:[],wait:0,count:0};g.ranges.push(...i.intervals);g.wait+=i.waitMinutes;g.count++;groups.set(key,g);}
 fs.writeFileSync(out,renderTimingReport(c,f));console.log(JSON.stringify({out,...r}));return;
 }else throw Error('start/pause/resume/stop/check/report required');
 fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,JSON.stringify(c,null,2)+'\n');console.log(JSON.stringify({file:f,event:c.events.at(-1)}));
}
if(process.argv[1]&&fileURLToPath(import.meta.url)===path.resolve(process.argv[1])){try{main();}catch(e){console.error(e.message);process.exitCode=1;}}
