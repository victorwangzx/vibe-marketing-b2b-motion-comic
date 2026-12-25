#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {shotIdentityErrors} from './shot-image-contract.mjs';

const sha256=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const normalize=s=>String(s??'').trim();
const invalid=v=>!normalize(v)||/^(待定|同上|略|tbd|todo|replace-me|<.*>)$/i.test(normalize(v));
const normalizeShotSize=value=>{
  const v=normalize(value).toLowerCase().replaceAll('_','-').replaceAll(' ','-');
  if(['中景','medium','medium-shot'].includes(v))return 'medium';
  if(['近景','medium-close','medium-close-up','close-shot'].includes(v))return 'close';
  if(['特写','close-up','closeup'].includes(v))return 'close-up';
  if(['大特写','extreme-close-up','extreme-closeup'].includes(v))return 'extreme-close-up';
  if(['全景','wide','wide-shot'].includes(v))return 'wide';
  if(['大全景','extreme-wide','extreme-wide-shot'].includes(v))return 'extreme-wide';
  return v;
};
const field=(block,label)=>{
  if(label==='Camera1背景'){const primary=field(block,'主机位背景');if(primary)return primary;}
  const escaped=label.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  const m=block.match(new RegExp(`^\\s*-\\s*${escaped}\\s*[：:]\\s*(.+)$`,'mi'));
  return m?.[1]?.trim()??'';
};
const requireFields=(block,labels,prefix,errors)=>{
  for(const label of labels) if(invalid(field(block,label))) errors.push(`${prefix}: missing or placeholder ${label}`);
};

export function inspectVideoDesign(file,{requiredShotIds=[]}={}){
  const design=path.resolve(file);const text=fs.readFileSync(design,'utf8');const errors=[];const storyV5=field(text,'制作流程')==='news-story-v5';const planningPolicy=field(text,'镜头规划规范');
  if(planningPolicy==='scene-planning-v2')requireFields(text,['环境选择','环境依据','必要设施','空间关系','主机位','Camera1背景','俯视规划图'],'environment decision',errors);
  if(!/^##\s+场景总锁\s*$/m.test(text)) errors.push('missing section: 场景总锁');
  if(!/^##\s+逐镜头设计\s*$/m.test(text)) errors.push('missing section: 逐镜头设计');
  const sceneRe=/^###\s+场景\s+([A-Za-z0-9_-]+)\s*$([\s\S]*?)(?=^###\s+(?:场景|镜头)\s+|(?![\s\S]))/gm;
  const scenes=new Map();let m;
  while((m=sceneRe.exec(text))){
    const id=m[1];if(scenes.has(id)) errors.push(`duplicate scene id: ${id}`);scenes.set(id,m[2]);
    requireFields(m[2],['场景ID','环境母版/世界ID','空间结构与固定锚点','人物初始位置','主轴/允许机位半区','时间/光线/画风'],`scene ${id}`,errors);
    const declared=field(m[2],'场景ID');if(declared&&declared!==id) errors.push(`scene ${id}: 场景ID differs: ${declared}`);
    if(!/^S\d{2,}$/.test(id)||Number(id.slice(1))<1) errors.push(`scene ${id}: scene ID must use S01 form`);
  }
  if(!scenes.size) errors.push('no scene blocks found');
  const shotRe=/^###\s+镜头\s+([A-Za-z0-9_-]+)\s*$([\s\S]*?)(?=^###\s+(?:场景|镜头)\s+|(?![\s\S]))/gm;
  const shots=new Map();
  const common=['方法','场景锁','叙事目的','时长','景别/机位','可见/画外角色','人物位置/视线','动作起点→变化→结束','环境锚点/禁止变化','前后镜承接','资产交接'];
  const swift=['SWIFT.S','SWIFT.W','SWIFT.I','SWIFT.F','SWIFT.T','SWIFT.P','SWIFT.M'];
  const pace=['PACE.P','PACE.A','PACE.C','PACE.E','LAMBS.L','LAMBS.A','LAMBS.M','LAMBS.B','LAMBS.S','TIMING','AUDIO AUTHORITY'];
  while((m=shotRe.exec(text))){
    const id=m[1],block=m[2];if(shots.has(id)) errors.push(`duplicate shot id: ${id}`);shots.set(id,block);
    requireFields(block,common,`shot ${id}`,errors);
    if(storyV5) requireFields(block,['景别','关系前景'],`shot ${id}`,errors);
    if(planningPolicy==='scene-planning-v2'){requireFields(block,['画面用途','机位编号','可见说话人','图像类型'],`shot ${id}`,errors);if(field(block,'画面用途')==='data-display')requireFields(block,['展示内容','信息来源','阅读设计'],`shot ${id}`,errors);}
    const scene=field(block,'场景锁');if(scene&&!scenes.has(scene)) errors.push(`shot ${id}: unknown scene lock ${scene}`);
    errors.push(...shotIdentityErrors(id,scene));
    const method=field(block,'方法');const hasSwift=/SWIFT\s*PM/i.test(method);const hasPace=/PACELAMBS/i.test(method);
    if(!hasSwift&&!hasPace) errors.push(`shot ${id}: 方法 must include SWIFT PM or PACELAMBS`);
    if(hasSwift) requireFields(block,swift,`shot ${id}`,errors);
    if(hasPace) requireFields(block,pace,`shot ${id}`,errors);
    if(storyV5){
      const speaker=field(block,'说话人'),size=normalizeShotSize(field(block,'景别')),relation=field(block,'关系前景');
      const visible=field(block,'出镜角色').split(/[,，、]/).map(x=>x.trim()).filter(Boolean);
      if(speaker&&['medium','close'].includes(size)&&!/^画外：/.test(relation)){
        const others=visible.filter(role=>role!==speaker);
        if(!others.length) errors.push(`shot ${id}: medium/close dialogue must include the addressee foreground role in 出镜角色`);
        if(/^(无|none|不适用)/i.test(relation)||!others.some(role=>relation.includes(role))) errors.push(`shot ${id}: medium/close dialogue 关系前景 must name a visible non-speaker role and its edge fragment`);
      }
    }
  }
  if(!shots.size) errors.push('no shot blocks found');
  let openingContract=null;
  if([...shots.keys()].some(id=>/^S\d{2,}T\d{2,}$/.test(id))){
    const roster=field(text,'全片发言角色').split(/[,，、]/).map(x=>x.trim()).filter(Boolean);
    const first=[...shots.entries()][0];
    openingContract={shotId:first?.[0],speakingRoles:roster,workflowProfile:storyV5?'news-story-v5':'legacy'};
    if(!roster.length) errors.push('opening: missing 全片发言角色');
    const plans={};
    const topDown=field(text,'空间规划方式')==='俯视图（用户明确指定）';
    if(topDown&&invalid(field(text,'空间规划用户指令'))) errors.push('top-down plan requires actual user instruction');
    for(const title of [topDown?'俯视房间规划':'等轴测房间规划','Hero shot规划']){
      const heading='### '+title;
      const start=text.indexOf(heading), end=start<0?-1:text.indexOf('\n### ',start+heading.length);
      if(start<0||start>text.indexOf('## 逐镜头设计')){errors.push('environment: missing pre-shot '+title);continue;}
      const block=text.slice(start,end<0?text.length:end);plans[title]=block;
      requireFields(block,swift.concat(['母版文件']),title,errors);
    }
    if(plans['Hero shot规划']&&field(plans['Hero shot规划'],'关联镜头')!==first?.[0]) errors.push('hero plan must bind actual first shot');
    if(plans['等轴测房间规划']&&!/等轴测/.test(field(plans['等轴测房间规划'],'SWIFT.F'))) errors.push('environment plan framing must be isometric');
    if(plans['俯视房间规划']&&!/俯视/.test(field(plans['俯视房间规划'],'SWIFT.F'))) errors.push('explicit top-down plan must use top-down framing');

    if(first){
      const visible=field(first[1],'出镜角色').split(/[,，、]/).map(x=>x.trim()).filter(Boolean);
      if(storyV5){
        const speaker=field(first[1],'说话人');
        const allRoles=field(text,'全片出镜角色').split(/[,，、]/).map(x=>x.trim()).filter(Boolean);
        const actualRoles=[...new Set([...shots.values()].flatMap(b=>field(b,'出镜角色').split(/[,，、]/).map(x=>x.trim()).filter(Boolean)))];
        if(!allRoles.length)errors.push('opening: missing 全片出镜角色 including silent cast');
        for(const role of new Set([...roster,...actualRoles]))if(!allRoles.includes(role))errors.push('opening: 全片出镜角色 omits '+role);
        for(const role of allRoles)if(!visible.includes(role))errors.push('opening: Hero omits visible cast '+role);
        requireFields(first[1],['人物关系','场景交代'],'opening',errors);
        if(!['wide','extreme-wide'].includes(normalizeShotSize(field(first[1],'景别'))))errors.push('opening: establishing wide shot required; single-person close shot cannot establish cast');
        openingContract.heroSpeaker=speaker;openingContract.visibleRoles=allRoles;openingContract.requiredVisibleRoles=allRoles;
        if(!roster.includes(speaker)||!visible.includes(speaker))errors.push('opening: Hero must contain the actual first speaker');
        if(!['front','three-quarter'].includes(field(first[1],'发言朝向')))errors.push('opening: first speaker must be front or three-quarter');
        if(!['正常透视Hero','正常透视人物关系母版'].includes(field(first[1],'母版类型')))errors.push('opening: normal-perspective Hero required');
      }else{
        if(field(first[1],'母版类型')!=='正常透视人物关系母版') errors.push('opening: first shot must be normal-perspective relationship core master');
        for(const role of roster) if(!visible.includes(role)) errors.push('opening: missing speaking role '+role);
      }
    }
  }

  for(const id of requiredShotIds) if(!shots.has(id)) errors.push(`required shot missing from design: ${id}`);
  const shotVisualKinds=Object.fromEntries([...shots].map(([id,block])=>[id,field(block,'图像类型')||'scene']));
  for(const [id,kind] of Object.entries(shotVisualKinds)) if(!['scene','graphic'].includes(kind)) errors.push(`${id}: 图像类型 must be scene or graphic`);
  return {passed:errors.length===0,planningPolicy,environmentDecision:Object.fromEntries(['环境选择','环境依据','必要设施','空间关系','主机位','Camera1背景','俯视规划图'].map(k=>[k,field(text,k)])),shotPlanningSpecs:Object.fromEntries([...shots].map(([id,b])=>[id,{visualPurpose:field(b,'画面用途'),cameraId:field(b,'机位编号'),visibleSpeaker:field(b,'可见说话人'),content:field(b,'展示内容'),readability:field(b,'阅读设计')} ])),workflowProfile:storyV5?'news-story-v5':'legacy',shotSpeakers:Object.fromEntries([...shots].map(([id,b])=>[id,field(b,'说话人')||null])),shotFaceViews:Object.fromEntries([...shots].map(([id,b])=>[id,field(b,'发言朝向')||null])),shotSizes:Object.fromEntries([...shots].map(([id,b])=>[id,normalizeShotSize(field(b,'景别')||field(b,'景别/机位'))])),shotRelationshipForegrounds:Object.fromEntries([...shots].map(([id,b])=>[id,field(b,'关系前景')||null])),shotVisibleRoles:Object.fromEntries([...shots].map(([id,b])=>[id,field(b,'出镜角色').split(/[,，、]/).map(x=>x.trim()).filter(Boolean)])),design,sha256:sha256(design),sceneIds:[...scenes.keys()],shotIds:[...shots.keys()],shotVisualKinds,openingContract,errors};
}

export function inspectVideoDesignLock(lockFile,{requiredShotIds=[]}={}){
  const lockPath=path.resolve(lockFile);const lock=JSON.parse(fs.readFileSync(lockPath,'utf8'));const design=path.resolve(path.dirname(lockPath),lock.designFile);
  const result=inspectVideoDesign(design,{requiredShotIds});
  if(lock.schemaVersion!==1) result.errors.push('design lock schemaVersion must be 1');
  if(lock.designSha256!==result.sha256) result.errors.push('design draft changed after lock');
  result.passed=result.errors.length===0;return {...result,lockPath};
}

const argv=process.argv.slice(2);const get=n=>{const i=argv.indexOf(n);return i>=0?argv[i+1]:null};
if(import.meta.url===new URL(`file://${path.resolve(process.argv[1]??'')}`).href){
  try{
    const required=(get('--shot')??'').split(',').filter(Boolean);let result;
    if(get('--binding')) result=inspectVideoDesignLock(get('--binding'),{requiredShotIds:required});
    else if(get('--design')){
      result=inspectVideoDesign(get('--design'),{requiredShotIds:required});
      if(get('--lock')&&result.passed){
        const lockPath=path.resolve(get('--lock'));fs.mkdirSync(path.dirname(lockPath),{recursive:true});
        const designRel=path.relative(path.dirname(lockPath),result.design);
        fs.writeFileSync(lockPath,JSON.stringify({schemaVersion:1,designFile:designRel,designSha256:result.sha256,sceneIds:result.sceneIds,shotIds:result.shotIds,lockedAt:new Date().toISOString()},null,2)+'\n');
      }
    } else throw new Error('Usage: --design FILE [--lock LOCK] [--shot id,...] or --binding LOCK [--shot id,...]');
    if(!result.passed){console.error(result.errors.join('\n'));process.exitCode=1}else console.log(JSON.stringify({passed:true,scenes:result.sceneIds.length,shots:result.shotIds.length,sha256:result.sha256},null,2));
  }catch(e){console.error(e.message);process.exitCode=2}
}
