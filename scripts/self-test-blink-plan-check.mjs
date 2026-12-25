#!/usr/bin/env node
import {readFileSync,writeFileSync} from 'node:fs';
import {blinkPlanErrors} from './blink-plan-check.mjs';
const [input,output]=process.argv.slice(2);const plan=JSON.parse(readFileSync(input));
if(blinkPlanErrors(plan).length)throw Error('Actual current plan rejected');
const cases=[];
for(const [name,change] of [
 ['old-sparse-count',p=>{p.events=p.events.slice(0,1);p.targetVisibleCount=1;p.plannedVisibleCount=1}],
 ['late-first-blink',p=>{p.events[0].startGlobalSeconds=p.timelineOriginSeconds+3.5;for(const span of Object.values(p.events[0].phaseFrames)){span[0]+=90;span[1]+=90}}],
 ['ignored-policy',p=>{p.effectiveBlinkPolicy.meanIntervalSeconds=5.5}],
 ['synchronized-actors',p=>{if(!p.otherRoleBlinkPlans.length)throw Error('Use actual multi-actor second-role plan');const other=JSON.parse(readFileSync(p.otherRoleBlinkPlans[0].file));p.events[1].startGlobalSeconds=other.events[1].startGlobalSeconds}]
]){const p=structuredClone(plan);change(p);const errors=blinkPlanErrors(p);if(!errors.length)throw Error('Negative wrongly accepted: '+name);cases.push({name,rejected:true,errors});}
writeFileSync(output,JSON.stringify({passed:true,currentActualPlanPassed:true,cases,scope:'Actual exported plan numerical consumer checks; not human audiovisual approval'},null,2)+'\n');console.log(JSON.stringify({passed:true,negativeCases:cases.length}));
