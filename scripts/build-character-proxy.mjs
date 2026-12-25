#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const argv=process.argv.slice(2);const get=n=>{const i=argv.indexOf(n);return i>=0?argv[i+1]:null};
const input=get('--input'),output=get('--output');
if(!input||!output){console.error('Usage: node build-character-proxy.mjs --input <master> --output <proxy.jpg> [--ffmpeg <path>]');process.exit(2)}
const candidates=[get('--ffmpeg'),process.env.FFMPEG,'ffmpeg'].filter(Boolean);
let ffmpeg=null;for(const c of candidates){const r=spawnSync(c,['-version'],{stdio:'ignore'});if(r.status===0){ffmpeg=c;break}}
if(!ffmpeg){console.error('ffmpeg not found; do not install automatically');process.exit(3)}
fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});
const r=spawnSync(ffmpeg,['-hide_banner','-loglevel','error','-y','-i',input,'-vf',"scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)'",'-q:v','3',output],{encoding:'utf8'});
if(r.status!==0){console.error(r.stderr||'ffmpeg failed');process.exit(r.status||1)}
const bytes=fs.statSync(output).size;
if(bytes>700000) {console.error(`proxy too large: ${bytes} bytes`);process.exit(4)}
console.log(JSON.stringify({ok:true,output:path.resolve(output),bytes,targetRange:'200000-500000; visual identity decides final acceptance'},null,2));
