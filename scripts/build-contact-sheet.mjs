#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const argv=process.argv.slice(2);const get=n=>{const i=argv.indexOf(n);return i>=0?argv[i+1]:null};
const video=get('--video'),scenesPath=get('--scenes'),output=get('--output');
if(!video||!scenesPath||!output){console.error('Usage: node build-contact-sheet.mjs --video <mp4> --scenes <scenes.json> --output <png> [--ffmpeg <path>]');process.exit(2)}
const candidates=[get('--ffmpeg'),process.env.FFMPEG,'ffmpeg'].filter(Boolean);
let ffmpeg=null;for(const c of candidates){if(spawnSync(c,['-version'],{stdio:'ignore'}).status===0){ffmpeg=c;break}}
if(!ffmpeg){console.error('ffmpeg not found; do not install automatically');process.exit(3)}
const scenes=JSON.parse(fs.readFileSync(scenesPath,'utf8'));
if(!Array.isArray(scenes)||!scenes.length) {console.error('scenes.json must be a non-empty array');process.exit(4)}
const times=[];for(const s of scenes){if(!(s.end>s.start)){console.error(`invalid scene: ${s.id||'unknown'}`);process.exit(4)}const pad=Math.min(.08,(s.end-s.start)/10);times.push(s.start+pad,(s.start+s.end)/2,s.end-pad)}
let fps=Number(get('--fps'));if(!(fps>0)){
 for(const probe of [process.env.FFPROBE,path.join(path.dirname(ffmpeg),'ffprobe'),'ffprobe'].filter(Boolean)){
  const r=spawnSync(probe,['-v','error','-select_streams','v:0','-show_entries','stream=avg_frame_rate','-of','default=nw=1:nk=1',video],{encoding:'utf8'});
  if(r.status===0){const bits=r.stdout.trim().split('/').map(Number);fps=bits.length===2?bits[0]/bits[1]:bits[0];if(fps>0)break}
 }
};if(!(fps>0)){throw new Error('Cannot probe actual fps; pass --fps from verified export metadata')};
const rows=scenes.length;const frameNumbers=times.map(t=>Math.round(t*fps));const select=frameNumbers.map(n=>`eq(n\\,${n})`).join('+');
const filter=`select='${select}',scale=320:-2,tile=3x${rows}:padding=8:margin=8`;
fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});
const r=spawnSync(ffmpeg,['-hide_banner','-loglevel','error','-y','-i',video,'-vf',filter,'-vsync','0','-frames:v','1',output],{encoding:'utf8'});
if(r.status!==0){console.error(r.stderr||'ffmpeg failed');process.exit(r.status||1)}
const manifest={fps,frameNumbers,video:path.resolve(video),scenes:scenes.map((s,i)=>({id:s.id||`scene-${i+1}`,first:times[i*3],middle:times[i*3+1],last:times[i*3+2]})),output:path.resolve(output),bytes:fs.statSync(output).size};
fs.writeFileSync(output+'.json',JSON.stringify(manifest,null,2)+'\n');
console.log(JSON.stringify({ok:true,frames:times.length,output:path.resolve(output)},null,2));
