import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {OUTPUTS,inspectStoryApproval,inspectVoiceoverScript} from './production-workflow.mjs';
const a=process.argv.slice(2),get=k=>a[a.indexOf(k)+1];
if(!a.includes('--state')||!a.includes('--name')||!a.includes('--file'))throw Error('Usage: --state FILE --name OUTPUT --file ACTUAL_ARTIFACT');
const sf=path.resolve(get('--state')),s=JSON.parse(fs.readFileSync(sf)),name=get('--name'),file=path.resolve(get('--file'));
if(s.schemaVersion!==2||!OUTPUTS[s.activePhase]?.includes(name))throw Error('Output must belong to the active v5 production phase');
if(s.activePhase!=='planning'){const r=inspectStoryApproval(s,sf);if(!r.passed)throw Error(r.errors.join('\n'));}
if(!fs.statSync(file).isFile()||!fs.statSync(file).size)throw Error('Actual nonempty production artifact required');
if(name==='voiceoverScript'){const r=inspectVoiceoverScript(file);if(!r.passed)throw Error(r.errors.join('\n'));}
s.productionOutputs??={};s.productionOutputs[s.activePhase]??={};
s.productionOutputs[s.activePhase][name]={file:path.relative(path.dirname(sf),file),sha256:crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex'),useStatus:'ready',recordedAt:new Date().toISOString()};
fs.writeFileSync(sf,JSON.stringify(s,null,2)+'\n');console.log(JSON.stringify({recorded:name,phase:s.activePhase,qaClaim:false}));
