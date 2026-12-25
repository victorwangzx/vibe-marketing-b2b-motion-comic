import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {cameraForShot} from './camera-background-visibility.mjs';
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const WALL_BEHIND_MAX_GAP=4;
function raySegment(origin,direction,a,b){
 const edge=[b[0]-a[0],b[1]-a[1]],offset=[a[0]-origin[0],a[1]-origin[1]];
 const den=direction[0]*edge[1]-direction[1]*edge[0];
 if(Math.abs(den)<1e-9)return null;
 const t=(offset[0]*edge[1]-offset[1]*edge[0])/den,u=(offset[0]*direction[1]-offset[1]*direction[0])/den;
 return t>1e-4&&u>=0&&u<=1?t:null;
}
function wallBehindSeat(seat,walls,maxGap=WALL_BEHIND_MAX_GAP){
 const h=seat?.bodyDirection,len=Math.hypot(...(h??[]));
 if(!seat?.position||!(len>1e-6))return null;
 const dir=[-h[0]/len,-h[1]/len];let best=null;
 for(const [name,w] of Object.entries(walls??{})){
  if(!w?.start||!w?.end)continue;
  const t=raySegment(seat.position,dir,w.start,w.end);
  if(t!=null&&t<=maxGap&&(best==null||t<best.t))best={name,t};
 }
 return best;
}
export function inspectSetCameraSeating(plan,world,bound,base){
 if(!plan.setStagingRequired&&plan.cameraPolicy!=='set-fixed-camera-v1')return null;
 if(plan.cameraPolicy!=='set-fixed-camera-v1')throw Error('Use set-fixed camera policy for required owner/guest staging');
 const f=bound(plan.setStaging,base),set=JSON.parse(fs.readFileSync(f)),sb=path.dirname(f);
 const source=bound(set.sourceImage,sb);
 if(set.useStatus?.startsWith('rejected')||set.useStatus?.startsWith('withdrawn'))throw Error('Set staging is withdrawn');
 const observationFile=bound(set.sourceObservationBinding,sb),observation=JSON.parse(fs.readFileSync(observationFile));
 if(observation.productionUseAllowed===false)throw Error('Room source identity is unresolved or withdrawn; no new scene generation is allowed');
 bound(observation.sourceImage,path.dirname(observationFile));
 if(observation.sourceImage.sha256!==set.sourceImage.sha256)throw Error('Independent room observation binds another source image');
 for(const [id,w]of Object.entries(observation.walls??{}))if(!equal(w,set.walls?.[id]))throw Error('Set wall topology differs from source observation: '+id);
 if(!equal(Object.keys(observation.walls??{}).sort(),Object.keys(set.walls??{}).sort()))throw Error('Set wall topology differs from source observation: wall ids');
 if(!equal(observation.openSides,set.openSides))throw Error('Set open side differs from source observation');
 for(const [id,opening] of Object.entries(observation.fixedOpenings??{})){
  if(!equal(set.fixedOpeningLocks?.[id],opening))throw Error('Fixed opening source lock differs: '+id);
  if(world.fixedElements?.[id]?.wall!==opening.wall||!equal(world.fixedElements?.[id]?.extent,opening.extent))throw Error('Door/window moved from its source wall segment: '+id);
  if(opening.closerToOpenSideThan){
   const table=world.fixedElements[opening.closerToOpenSideThan],side=opening.openSide,wall=world.backgroundWalls[opening.wall];
   if(!table?.size||!['north','south','east','west'].includes(side))throw Error('Missing furniture/open-side relation: '+id);
   const axis=['east','west'].includes(side)?0:1,vertical=wall.start[0]===wall.end[0];
   const values=opening.extent.map(t=>(vertical?[wall.start[0],t]:[t,wall.start[1]])[axis]);
   const lower=['south','west'].includes(side),edge=table.position[axis]+(lower?-1:1)*table.size[axis]/2;
   if(lower?Math.max(...values)>=edge:Math.min(...values)<=edge)throw Error('Opening must be entirely closer to the open side than the table near edge: '+id);
  }
 }
 const resourcesFile=bound(plan.resourceSelection,base),resources=JSON.parse(fs.readFileSync(resourcesFile)),catalogFile=bound(resources.set?.catalog,path.dirname(resourcesFile)),catalog=JSON.parse(fs.readFileSync(catalogFile));
 const selected=catalog.scenes?.find(x=>x.id===resources.set.id);
 if(!selected?.staging||path.resolve(path.dirname(catalogFile),selected.staging.file)!==f||selected.staging.sha256!==sha(f)||selected.sha256!==sha(source))throw Error('Set staging must be the selected catalog authority');
 if(!selected.spatialObservation||path.resolve(path.dirname(catalogFile),selected.spatialObservation.file)!==observationFile||selected.spatialObservation.sha256!==sha(observationFile))throw Error('Use the independently bound source topology from the set catalog');
 if(set.schemaVersion!==1||!set.ownerSeat||!set.seats?.[set.ownerSeat]?.fixed)throw Error('Set needs a fixed owner seat');
 for(const [id,c]of Object.entries(set.cameras??{})){
  const seat=set.seats[c.targetSeat];if(!seat||!Array.isArray(c.position))throw Error('Camera target seat missing');
  const behind=wallBehindSeat(seat,set.walls);
  if(!behind)throw Error('Seated person has no solid wall behind them: '+id);
  if(!(c.requiredBackgroundWalls??[]).includes(behind.name))throw Error('Camera background is not the wall behind this seat: '+id+'/'+behind.name);
  for(const o of Object.values(set.fixedElements??{})){if(!o.position||!o.size)continue;if(Math.abs(c.position[0]-o.position[0])<o.size[0]/2&&Math.abs(c.position[1]-o.position[1])<o.size[1]/2){const above=c.mount==='above-table-virtual-camera'&&Number.isFinite(o.height)&&c.height>o.height+.1;if(!above)throw Error('Camera is inside fixed furniture: '+id);}}
  const v=[c.position[0]-seat.position[0],c.position[1]-seat.position[1]],h=seat.bodyDirection;
  const cosine=(v[0]*h[0]+v[1]*h[1])/(Math.hypot(...v)*Math.hypot(...h));const angle=Math.acos(Math.max(-1,Math.min(1,cosine)))*180/Math.PI;
  if(c.viewType==='front'&&angle>5)throw Error('Main camera is not in front of its target seat: '+id);
  if(c.viewType==='three-quarter'&&(angle<15||angle>60))throw Error('Derived camera does not give the planned quarter direction: '+id);
 }
 const intent=plan.spatialIntent;
 if(!intent?.ownerRole||!set.allowedSituations?.includes(intent.situation))throw Error('Story situation does not match the selected set');
 const assignments=plan.seatAssignments??{};
 const ownerSeat=set.situations?.[intent.situation]?.ownerSeat??set.ownerSeat;
 if(set.seats[ownerSeat]?.purpose!==observation.activityOwnerPurposes?.[intent.situation])throw Error('Owner seat function differs from actual source activity: reception cannot use work desk');
 if(assignments[ownerSeat]!==intent.ownerRole)throw Error('Owner role must occupy the fixed owner seat');
 const roles=new Set();
 for(const [seatId,role]of Object.entries(assignments)){
  const seat=set.seats[seatId],actor=world.actors?.[role];
  if(!seat||!actor||roles.has(role))throw Error('Missing/duplicate assigned seat or role');roles.add(role);
  if(!equal(actor.position,seat.position)||!equal(actor.bodyDirection,seat.bodyDirection))throw Error('Fixed seat/body direction changed: '+role);
 }
 for(const [key,item]of Object.entries(set.fixedElements??{}))if(!equal(item,world.fixedElements?.[key]))throw Error('Fixed set furniture changed: '+key);
 for(const [group,g]of Object.entries(set.cameraGroups??{})){
  const main=set.cameras[g.main],quarter=set.cameras[g.quarter];
  if(!main||!quarter||main.viewType!=='front'||quarter.viewType!=='three-quarter'||quarter.parentCamera!==g.main||main.targetSeat!==quarter.targetSeat)throw Error('Main/quarter camera pairing invalid: '+group);
 }
 for(const shot of(plan.shots??[]).filter(s=>s.visualKind==='scene')){
  const declared=set.cameras?.[shot.cameraId],actual=world.cameras?.[shot.cameraId];
  if(!declared||!actual)throw Error('Choose a camera from the actual set: '+shot.id);
  for(const key of ['position','height','viewType','targetSeat'])if(!equal(declared[key],actual[key]))throw Error('Fixed set camera changed: '+shot.cameraId+'/'+key);
  if(shot.speaker&&assignments[declared.targetSeat]!==shot.speaker)throw Error('Speaking role is not in this camera target seat: '+shot.id);
  if(shot.speaker&&shot.faceView!==declared.viewType)throw Error('Shot view differs from fixed main/quarter camera');
  const required=shot.cameraFraming?.requiredBackgroundWalls??actual.viewCone?.requiredBackgroundWalls;
  if(shot.id===plan.heroShotId){
   if(shot.cameraId===set.establishingCameraId){
    if((set.establishingRequiredBackgroundWalls??[]).some(w=>!required?.includes(w)))throw Error('Opening must preserve the set establishing background walls');
   }else{
    const guestSeats=set.situations?.[intent.situation]?.guestSeats??[];
    const isGuestMain=guestSeats.includes(declared.targetSeat)&&declared.viewType==='front'&&Object.values(set.cameraGroups??{}).some(g=>g.main===shot.cameraId);
    if(!isGuestMain||!shot.speaker||!(plan.spatialPlanningPolicyVersion>=3))throw Error('Guest-first opening must use the existing set main camera for the assigned guest');
    const v=cameraForShot(world,shot).viewCone,point=v?.aimPoint,fov=v?.horizontalFovDegrees;
    if(!Array.isArray(point)||!point.every(Number.isFinite)||point.length!==2||point.every((x,i)=>x===actual.position[i])||!(fov>0&&fov<150))throw Error('Guest-first opening needs an actual view cone');
    const bearing=p=>Math.atan2(p[1]-actual.position[1],p[0]-actual.position[0]),center=bearing(point);
    for(const [seatId,role] of Object.entries(assignments)){
     const p=set.seats[seatId].position,a=bearing(p)-center;
     if(!shot.visibleRoles?.includes(role)||p.every((x,i)=>x===actual.position[i])||Math.abs(Math.atan2(Math.sin(a),Math.cos(a)))>=fov*Math.PI/360)throw Error('Guest-first opening does not frame assigned role: '+role);
    }
   }
  }
  if(!Array.isArray(required)||declared.requiredBackgroundWalls.some(w=>!required.includes(w)))throw Error('Do not drop set background walls to accommodate wrong camera');
 }
 return {setStaging:{file:f,sha256:sha(f)},ownerSeat,ownerRole:intent.ownerRole,assignments,cameraGroups:Object.keys(set.cameraGroups),fixedOpeningLocks:observation.fixedOpenings??{},scope:'Fixed set use, owner/guest positions and cameras only; actual image/feature QA remains separate'};
}
