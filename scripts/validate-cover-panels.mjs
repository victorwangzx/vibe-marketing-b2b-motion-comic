#!/usr/bin/env node
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
export function inspectPanels(data){
 const errors=[],pairs=[];const width=data.canvas?.[0];
 if(!Number.isFinite(width)||width<=0)errors.push('positive canvas width required');
 const min=data.minPanelGapPx??24*width/1080;
 if(!Number.isFinite(min)||min<=0)errors.push('positive minPanelGapPx required');
 const panels=data.panels??[];
 if(!Array.isArray(panels))return {passed:false,errors:['panels must be an array']};
 for(const p of panels)if(!Array.isArray(p.bounds)||p.bounds.length!==4||!p.bounds.every(Number.isFinite)||p.bounds[2]<=p.bounds[0]||p.bounds[3]<=p.bounds[1])errors.push(`${p.id}: invalid bounds`);
 if(errors.length)return {passed:false,errors};
 for(const a of panels.filter(p=>p.role==='title'))for(const b of panels.filter(p=>p.role==='support')){
  const dx=Math.max(0,a.bounds[0]-b.bounds[2],b.bounds[0]-a.bounds[2]);
  const dy=Math.max(0,a.bounds[1]-b.bounds[3],b.bounds[1]-a.bounds[3]);
  const gap=Math.hypot(dx,dy);pairs.push({title:a.id,support:b.id,gapPx:gap,minPanelGapPx:min});
  if(gap<min)errors.push(`${a.id}/${b.id}: gap ${gap}px is below ${min}px`);
 }
 return {passed:!errors.length,errors,pairs,limits:'Submitted actual panel geometry only; inspect exported alpha/pixels and phone-size readability separately.'};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
 const i=process.argv.indexOf('--layout');if(i<0)throw Error('Usage: validate-cover-panels.mjs --layout file');
 const result=inspectPanels(JSON.parse(readFileSync(process.argv[i+1],'utf8')));console.log(JSON.stringify(result,null,2));process.exitCode=result.passed?0:1;
}
