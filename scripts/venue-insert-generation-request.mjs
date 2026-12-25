import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {inspectVideoDesignLock} from './validate-video-design-shots.mjs';
import {sceneImagePath,shotIdentityErrors} from './shot-image-contract.mjs';

const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const bound=(base,row)=>{if(!row?.file||!row.sha256)throw Error('Venue insert: missing file/SHA');const f=path.resolve(base,row.file);if(!fs.existsSync(f)||sha(f)!==row.sha256)throw Error('Venue insert: changed/missing binding '+f);return f;};

export function compileVenueInsert(req,input){
 const base=path.dirname(path.resolve(input));
 if(req.kind!=='venue-insert'||req.spatialStage!=='venue-insert'||req.mode!=='reference-guided-generation')throw Error('Venue insert: independent full-generation mode required');
 const errors=shotIdentityErrors(req.shotId);if(errors.length)throw Error(errors.join('; '));
 if(req.sceneImage!==sceneImagePath(req.shotId)||!/^[0-9]+x[0-9]+$/.test(req.canvas??''))throw Error('Venue insert: exact scene image/canvas required');
 const lock=path.resolve(base,req.videoDesignLock??'');const check=inspectVideoDesignLock(lock,{requiredShotIds:[req.shotId]});
 if(!check.passed)throw Error('Venue insert: invalid design '+check.errors.join('; '));
 const ld=read(lock);const design=fs.readFileSync(path.resolve(path.dirname(lock),ld.designFile),'utf8');
 const section=design.split('### 镜头 '+req.shotId+'\n')[1]?.split('\n### 镜头 ')[0];
 if(!section?.includes('- 母版类型：独立场地插镜')||!section.includes('- 出镜角色：无可见人物'))throw Error('Venue insert: actual design is not an unpeopled location insert');
 const plan=read(bound(base,req.shotPlan));const shot=plan.shots.find(x=>x.id===req.shotId);
 if(!shot?.kind?.startsWith('venue-')||!shot.camera?.startsWith('E-venue-')||shot.visibleRoles?.length||shot.visibleHeadRoles?.length||shot.visibleSpeakingRole)throw Error('Venue insert: planned role/location scope mismatch');
 if(req.visibleRoles?.length!==0||req.references?.length!==0)throw Error('Venue insert: no character references or visible roles allowed');
 const ledgerFile=bound(base,req.venueLedger),ledger=read(ledgerFile);const venue=ledger.references.find(x=>x.venue===req.venue);
 if(!venue||venue.status!=='independent-QA-reviewed-historical-shape-reference-only')throw Error('Venue insert: verified historical venue source required');
 if(!section.includes(req.venue))throw Error('Venue insert: named location differs from actual design');
 const photo=path.resolve(path.dirname(ledgerFile),venue.file);if(sha(photo)!==venue.sha256)throw Error('Venue insert: source image changed');
 const review=read(bound(path.dirname(ledgerFile),venue.independentReview));
 if(!review.references?.some(x=>x.venue===req.venue&&x.sha256===venue.sha256&&x.status==='accepted-historical-shape-reference-only'))throw Error('Venue insert: actual historical source review missing');
 const style=bound(base,req.styleReference),styleReview=read(bound(base,req.styleReview));
 if(styleReview.status!=='reviewed'||styleReview.imageSha256!==sha(style)||styleReview.artisticLayoutPassed!==true||styleReview.unresolved?.length)throw Error('Venue insert: style reference is not actually reviewed');
 const hero=bound(base,req.heroMilestone?.image),heroReview=read(bound(base,req.heroMilestone?.review));
 if(heroReview.status!=='reviewed'||heroReview.imageSha256!==sha(hero)||heroReview.layoutImageSha256!==sha(style)||heroReview.unresolved?.length)throw Error('Venue insert: actual Hero milestone missing/stale');
 const generations=read(path.resolve(base,req.generationLedger));
 for(const f of [style,hero])if(!generations.attempts?.some(x=>x.outputSha256===sha(f)&&x.status==='accepted'))throw Error('Venue insert: retained rejected reference is not an accepted production master');
 const inputs=(req.actualImageInputs??[]).map(x=>path.resolve(x));
 if(inputs.length!==2||inputs[0]!==photo||inputs[1]!==style)throw Error('Venue insert: use only venue shape photo then approved style, no scene relabelling');
 if(req.historicalReferenceOnly!==true||req.reenactment!==false||req.peopleAllowed!==false||req.photoRepublication!==false)throw Error('Venue insert: source/use boundary missing');
 const sections=req.swiftPM?.sections;if(!sections||Object.keys(sections).sort().join('')!=='FIMPSTW'||Object.values(sections).some(x=>typeof x!=='string'||!x.trim()))throw Error('Venue insert: complete SWIFT PM required');
 if((req.prompt??'').length<100)throw Error('Venue insert: complete new-image prompt required');
 const prompt='INDEPENDENT VERIFIED HISTORICAL LOCATION ILLUSTRATION: '+req.venue+'. No people, no news-event reenactment, not festival-day footage, no copied photo. Photo1 is shape/location only; image2 is style only.\n\n'+req.prompt.trim();
 return {schemaVersion:1,kind:'venue-insert',shotId:req.shotId,sceneImage:req.sceneImage,spatialStage:'venue-insert',canvas:req.canvas,visibleRoles:[],visibleHeadRoles:[],visibleSpeakingRole:null,references:[],actualImageInputs:inputs,generationMode:'new-full-generation',requestId:crypto.randomUUID(),sourceRequest:{file:path.resolve(input),sha256:sha(input)},videoDesignLock:{file:lock,sha256:sha(lock)},venue:req.venue,venueSource:{file:photo,sha256:sha(photo),sourcePage:venue.sourcePage,historicalReference:venue.historicalReference},swiftPM:req.swiftPM,referenceAudit:{passed:true,mode:'verified-venue-shape-plus-reviewed-style',scope:'Source and typed-input checks only, output still requires actual visual QA.'},prompt,promptSha256:crypto.createHash('sha256').update(prompt).digest('hex'),uploadBytes:inputs.reduce((n,p)=>n+fs.statSync(p).size,0),compiledAt:new Date().toISOString()};
}
