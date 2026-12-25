import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
export function inspectKnownFeatureFacing(master,view,actor,camera){
 const file=path.join(path.dirname(master),'facial-features',view,'manifest.json');
 if(view!=='three-quarter'||!fs.existsSync(file))return {scope:'No known quarter-facing assertion; actual source and target observation still required'};
 const data=JSON.parse(fs.readFileSync(file)),label=data.canonicalOrientation??'';
 const source=label.includes('toward image right')?'image-right':label.includes('toward image left')?'image-left':null;
 if(!source)return {scope:'Manifest does not declare a known facing; actual observation still required'};
 const a=actor.position,c=camera.position,h=actor.speakingHeadDirection??actor.headDirection??actor.bodyDirection;
 if(!a||!c||!h)throw Error('Known source facing needs actual actor/camera directions');
 const dx=a[0]-c[0],dy=a[1]-c[1],screen=h[0]*dy-h[1]*dx;
 const target=screen>0?'image-right':screen<0?'image-left':'front';
 if(source!==target)throw Error('Existing feature source faces '+source+' but planned quarter target faces '+target+'; repair shot, never mirror/rebuild frozen eyes');
 return {manifest:{file,sha256:crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')},source,target,scope:'Known declared facing only; not anatomy, source fit or C1 acceptance'};
}
