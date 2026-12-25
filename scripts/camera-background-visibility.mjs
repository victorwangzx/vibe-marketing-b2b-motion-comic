// Schematic horizontal visibility only. Actual artwork, heights and occlusion need review.
import fs from 'node:fs';
import crypto from 'node:crypto';
const cross=(a,b)=>a[0]*b[1]-a[1]*b[0];
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const point=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite);
export function cameraForShot(world,shot){
 const c=world.cameras?.[shot?.cameraId];if(!c)return c;
 const f=shot.cameraFraming;if(!f)return c;
 const allowed=['horizontalFovDegrees','aimPoint','backgroundDirection','requiredBackgroundWalls','forbiddenVisibleOpenings','purpose'];
 if(Object.keys(f).some(k=>!allowed.includes(k)))throw Error('Shot framing cannot change camera position, actor or view type');
 return {...c,...(f.backgroundDirection?{backgroundDirection:f.backgroundDirection}:{}),...(f.purpose?{purpose:f.purpose}:{}),viewCone:{...c.viewCone,...Object.fromEntries(['horizontalFovDegrees','aimPoint','requiredBackgroundWalls','forbiddenVisibleOpenings'].filter(k=>f[k]!==undefined).map(k=>[k,f[k]]))}};
}
export function inspectCameraBackgroundVisibility(plan,world){
 if(plan.spatialPlanningStatus?.startsWith('rejected')||world.useStatus?.startsWith('rejected'))throw Error('Rejected spatial plan cannot enter generation');
 if(world.cameraOnlyRevision){
  const b=world.cameraOnlyRevision.baselineWorld;
  if(!b?.file||!b.sha256)throw Error('Camera-only revision requires original world binding');
  const raw=fs.readFileSync(b.file);if(crypto.createHash('sha256').update(raw).digest('hex')!==b.sha256)throw Error('Camera-only baseline changed');
  const original=JSON.parse(raw);
  for(const key of ['actors','fixedElements'])if(JSON.stringify(world[key])!==JSON.stringify(original[key]))throw Error('Camera-only revision changed protected '+key);
 }
 if((plan.spatialPlanningPolicyVersion??0)<3)return {scope:'Legacy visibility contract unchanged'};
 const walls=world.backgroundWalls;
 if(!walls||!Object.keys(walls).length)throw Error('Background wall segments required');
 for(const [id,w] of Object.entries(walls))if(!point(w.start)||!point(w.end)||Math.hypot(...sub(w.end,w.start))<1e-6)throw Error('Invalid wall segment: '+id);
 const reports=[];
 for(const shot of (plan.shots??[]).filter(s=>s.visualKind==='scene')){
  const id=shot.cameraId,c=cameraForShot(world,shot),v=c?.viewCone;
  if(!point(c?.position)||!point(v?.aimPoint)||!(v.horizontalFovDegrees>0&&v.horizontalFovDegrees<150)||!Array.isArray(v.requiredBackgroundWalls)||(!v.requiredBackgroundWalls.length&&!v.openBackgroundReason?.trim()))throw Error('Camera needs actual view cone and required backgrounds: '+id);
  const delta=sub(v.aimPoint,c.position),length=Math.hypot(...delta);
  if(length<1e-6)throw Error('Camera cannot aim at itself: '+id);
  const center=Math.atan2(delta[1],delta[0]),half=v.horizontalFovDegrees*Math.PI/360,visible=new Set();
  for(let i=0;i<=120;i++){
   const angle=center-half+2*half*i/120,ray=[Math.cos(angle),Math.sin(angle)];let nearest=Infinity,hit=null;
   for(const [name,w] of Object.entries(walls)){
    const edge=sub(w.end,w.start),offset=sub(w.start,c.position),den=cross(ray,edge);
    if(Math.abs(den)<1e-9)continue;
    const t=cross(offset,edge)/den,u=cross(offset,ray)/den;
    if(t>1e-6&&u>=0&&u<=1&&t<nearest){nearest=t;hit=name;}
   }
   if(hit)visible.add(hit);
  }
  for(const name of v.requiredBackgroundWalls)if(!walls[name]||!visible.has(name))throw Error('Camera '+id+' cannot see declared background wall: '+name);
  for(const name of(v.forbiddenVisibleOpenings??world.forbiddenVisibleOpenings??[])){
   const opening=world.fixedElements[name],wall=walls[opening?.wall];
   if(!wall||!opening.extent)throw Error('Missing fixed opening to exclude: '+name);
   const vertical=Math.abs(wall.end[1]-wall.start[1])>Math.abs(wall.end[0]-wall.start[0]);
   const pts=opening.extent.map(t=>vertical?[wall.start[0],t]:[t,wall.start[1]]);
   const angles=pts.map(p=>Math.atan2(Math.sin(Math.atan2(p[1]-c.position[1],p[0]-c.position[0])-center),Math.cos(Math.atan2(p[1]-c.position[1],p[0]-c.position[0])-center)));
   if(Math.abs(angles[0]-angles[1])>Math.PI)angles[1]+=angles[1]<angles[0]?2*Math.PI:-2*Math.PI;
   const lo=Math.min(...angles),hi=Math.max(...angles);
   for(const shift of[-2*Math.PI,0,2*Math.PI])if(Math.max(lo,-half+shift)<=Math.min(hi,half+shift))throw Error('Forbidden opening intersects actual shot field of view: '+shot.id+'/'+name);
  }
  const role=world.actors?.[c.targetRole];
  if(!point(role?.position))throw Error('Camera target actor missing: '+id);
  const frontShots=(plan.shots??[]).filter(s=>s.cameraId===id&&s.faceView==='front');
  if(frontShots.length){
   const facing=role.speakingHeadDirection??role.headDirection??role.bodyDirection;
   if(!point(facing)||Math.hypot(...facing)<1e-6)throw Error('Frontal camera needs actual head/facing direction: '+id);
   const towardCamera=sub(c.position,role.position),cos=towardCamera.reduce((n,x,i)=>n+x*facing[i],0)/(Math.hypot(...towardCamera)*Math.hypot(...facing));
   const angle=Math.acos(Math.max(-1,Math.min(1,cos)))*180/Math.PI;
   if(angle>(c.frontalAlignmentToleranceDegrees??5))throw Error('Frontal camera is not in front of the speaking head: '+id);
  }
  const direction=sub(role.position,c.position),a=Math.atan2(direction[1],direction[0]),diff=Math.abs(Math.atan2(Math.sin(a-center),Math.cos(a-center)));
  if(diff>half)throw Error('Speaking target outside view cone: '+id);
  reports.push({shotId:shot.id,cameraId:id,visibleWalls:[...visible],requiredWalls:v.requiredBackgroundWalls});
 }
 return {scope:'2D schematic wall rays and speaking target only; not artwork/foreground/vertical framing QA',cameras:reports};
}
