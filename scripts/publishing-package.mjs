import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {spawnSync} from 'node:child_process';import {fileURLToPath} from 'node:url';
const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const norm=s=>(s??'').normalize('NFKC').replace(/[\p{P}\p{S}\s]/gu,'').toLowerCase();
export function requirePostScope(posts,scope={}){
 const count=scope.postCount??1;
 if(!Number.isInteger(count)||count<1||posts.length!==count)throw Error('Actual post count differs from scope (default one post)');
 if(count>1&&(!scope.multiPlatformAuthorization?.userQuote||scope.multiPlatformAuthorization.actor!=='user'))throw Error('Multiple posts require explicit user scope, not a platform capability list');
 return count;
}
export function requirePublishingPackage(file){
 const base=path.dirname(path.resolve(file)),d=JSON.parse(fs.readFileSync(file));
 const bound=b=>{if(!b?.file||!b.sha256)throw Error('Publishing input requires file/SHA');const f=path.resolve(base,b.file);if(hash(f)!==b.sha256)throw Error('Publishing input changed: '+f);return f;};
 const posts=d.posts??[],count=requirePostScope(posts,d.scope);
 const tf=bound(d.titlePlan),t=JSON.parse(fs.readFileSync(tf));
 const validation=spawnSync(process.execPath,[fileURLToPath(new URL('./validate-xiaohongshu-titles.mjs',import.meta.url)),'--manifest',tf],{encoding:'utf8'});if(validation.status!==0)throw Error(validation.stderr);
 if(!d.titleSelection?.basis||!d.titleSelection?.payoff)throw Error('Record actual title choice and body payoff');
 if(d.titleSelection.storyTitle&&norm(d.titleSelection.storyTitle)===norm(t.coverTitle)&&d.titleSelection.actor!=='user')throw Error('Story title is not automatically an approved cover title');
 if(['news','policy','hotspot'].includes(t.contentType)&&!d.titleSelection.preferredAnchor&&!d.titleSelection.anchorExceptionReason)throw Error('Record the important source anchor or why none applies');
 if(['news','policy','hotspot'].includes(t.contentType)&&d.titleSelection.preferredAnchor&&!t.coverTitle.includes(d.titleSelection.preferredAnchor)&&!d.titleSelection.anchorExceptionReason)throw Error('Relevant primary anchor omitted without editorial reason');
 for(const p of posts){const text=fs.readFileSync(bound(p),'utf8'),heading=text.match(/^# ([^\n]+)\n/);if(heading?.[1]!==t.postTitle)throw Error('Actual post heading differs from paired title');if((text.match(/(?:^|\s)#[^#\s]+/g)??[]).length!==5)throw Error('Actual post requires exactly five tags');}
 if(!d.covers?.length)throw Error('Actual cover typesetting metadata required');
 for(const c of d.covers){bound(c.image);const layout=JSON.parse(fs.readFileSync(bound(c.layout)));const lines=c.rowId?layout.rows?.find(r=>r.name===c.rowId)?.titleLines:layout.titleLines;if(norm(lines?.join(''))!==norm(t.coverTitle))throw Error('Actual cover lettering differs from paired title');}
 if(d.editorialReview?.status!=='reviewed'||!d.editorialReview.reviewer||!d.editorialReview.findings)throw Error('Actual title semantics and full-size/thumbnail review required; field validation is insufficient');
 return {passed:true,postCount:count,postTitle:t.postTitle,coverTitle:t.coverTitle,scope:'Actual file/title/count identity plus recorded editorial review, not automatic truth or visual acceptance'};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){try{console.log(JSON.stringify(requirePublishingPackage(process.argv[2])));}catch(e){console.error(e.message);process.exitCode=1;}}
