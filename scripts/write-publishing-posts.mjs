#!/usr/bin/env node
import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {requirePostScope} from './publishing-package.mjs';
const argv=process.argv.slice(2),get=k=>{const i=argv.indexOf(k);return i<0?null:argv[i+1];};
try{
 const draft=get('--draft'),out=get('--out-dir');if(!draft||!out)throw Error('--draft and --out-dir required');const d=JSON.parse(fs.readFileSync(draft)),posts=d.posts??[];requirePostScope(posts,d.scope);
 const tf=path.resolve(path.dirname(draft),d.titlePlan.file);if(crypto.createHash('sha256').update(fs.readFileSync(tf)).digest('hex')!==d.titlePlan.sha256)throw Error('Title plan changed');const t=JSON.parse(fs.readFileSync(tf));
 const names=new Set();for(const p of posts){if(typeof p.filename!=='string'||path.basename(p.filename)!==p.filename||!p.filename.endsWith('.md')||names.has(p.filename))throw Error('Unique simple Markdown filenames required');names.add(p.filename);if(typeof p.body!=='string'||!p.body.trim()||(p.body.match(/(?:^|\s)#[^#\s]+/g)??[]).length!==5)throw Error('Complete body and five tags required');}
 // Validate the entire draft BEFORE any file is created. Never overwrite a previous formal delivery.
 const files=posts.map(p=>path.resolve(out,p.filename));if(files.some(f=>fs.existsSync(f)))throw Error('Use a new version; existing file must not be silently overwritten');
 fs.mkdirSync(out,{recursive:true});for(const [i,p] of posts.entries())fs.writeFileSync(files[i],'# '+t.postTitle+'\n\n'+p.body.trim()+'\n');console.log(JSON.stringify({written:files.length,files}));
}catch(e){console.error(e.message);process.exitCode=1;}
