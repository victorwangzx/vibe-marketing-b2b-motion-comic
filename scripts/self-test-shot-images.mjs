#!/usr/bin/env node
import {spatialTestFixture} from './spatial-test-fixture.mjs';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {deflateSync} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import {pathToFileURL} from 'node:url';
import {inspectVideoDesign,inspectVideoDesignLock} from './validate-video-design-shots.mjs';
import {inspectShotImages} from './shot-image-contract.mjs';
const skill=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'comic-shot-images-'));
const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const write=(file,obj)=>fs.writeFileSync(file,typeof obj==='string'?obj:JSON.stringify(obj,null,2)+'\n');
const cases=[];
try {
  const fields={'方法':'SWIFT PM','场景锁':'S01','叙事目的':'展示不同的作品细节','时长':'3秒','景别/机位':'作品桌中景','可见/画外角色':'人物均在画外','人物位置/视线':'无人物，作品是主体','动作起点→变化→结束':'稳定陈列，切到下一件作品','环境锚点/禁止变化':'木桌和窗光固定','前后镜承接':'前镜作品概览，后镜另一作品','资产交接':'本镜完整生成并按镜头ID保存','SWIFT.S':'作品','SWIFT.W':'同一美术教室','SWIFT.I':'看清作品设计','SWIFT.F':'独立取景构图','SWIFT.T':'同一下午','SWIFT.P':'温暖窗光','SWIFT.M':'日漫水彩'};
  const shot=id=>'### 镜头 '+id+'\n- 出镜角色：victor\n- 母版类型：正常透视人物关系母版\n'+Object.entries(fields).map(([k,v])=>'- '+k+'：'+v).join('\n')+'\n';
  const design=path.join(root,'design.md'),lock=path.join(root,'lock.json');
  const text='# 测试\n- 全片发言角色：victor\n## 场景总锁\n### 场景 S01\n- 场景ID：S01\n- 环境母版/世界ID：room\n- 空间结构与固定锚点：木桌和窗\n- 人物初始位置：人物画外\n- 主轴/允许机位半区：桌面同侧\n- 时间/光线/画风：下午暖光水彩\n### 等轴测房间规划\n- 母版文件：source/isometric.png\n- SWIFT.S：Synthetic planning fixture S\n- SWIFT.W：Synthetic planning fixture W\n- SWIFT.I：Synthetic planning fixture I\n- SWIFT.F：等轴测剖视\n- SWIFT.T：Synthetic planning fixture T\n- SWIFT.P：Synthetic planning fixture P\n- SWIFT.M：Synthetic planning fixture M\n\n### Hero shot规划\n- 母版文件：assets/scenes/S01T01.png\n- 关联镜头：S01T01\n- SWIFT.S：Synthetic planning fixture S\n- SWIFT.W：Synthetic planning fixture W\n- SWIFT.I：Synthetic planning fixture I\n- SWIFT.F：Synthetic planning fixture F\n- SWIFT.T：Synthetic planning fixture T\n- SWIFT.P：Synthetic planning fixture P\n- SWIFT.M：Synthetic planning fixture M\n\n## 逐镜头设计\n'+shot('S01T01')+shot('S01T02');
  write(design,text);const d=inspectVideoDesign(design);if(!d.passed)throw Error(d.errors.join('\n'));
  write(lock,{schemaVersion:1,designFile:'design.md',designSha256:d.sha256,sceneIds:d.sceneIds,shotIds:d.shotIds});
  if(!inspectVideoDesignLock(lock).passed)throw Error('Good design lock rejected');
  write(design,text.replaceAll('S01T01','GUO-B'));if(inspectVideoDesign(design).passed)throw Error('Role ID naming accepted');cases.push('role-name-as-shot-rejected');write(design,text);
  // Actual valid one-pixel PNGs with different pixels; no image/model dependency.
  const crc=bytes=>{let c=0xffffffff;for(const b of bytes){c^=b;for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0);}return (c^0xffffffff)>>>0;};
  const chunk=(name,data)=>{const type=Buffer.from(name),size=Buffer.alloc(4),checksum=Buffer.alloc(4);size.writeUInt32BE(data.length);checksum.writeUInt32BE(crc(Buffer.concat([type,data])));return Buffer.concat([size,type,data,checksum]);};
  const png=rgb=>{const h=Buffer.alloc(13);h.writeUInt32BE(1,0);h.writeUInt32BE(1,4);h[8]=8;h[9]=2;return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',h),chunk('IDAT',deflateSync(Buffer.from([0,...rgb]))),chunk('IEND',Buffer.alloc(0))]);};
  fs.mkdirSync(path.join(root,'assets/scenes'),{recursive:true});const records=[];
  for(const [i,id] of ['S01T01','S01T02'].entries()){
    const request=path.join(root,id+'-request.json'),compiled=path.join(root,id+'-compiled.json');
    const proxy=path.join(root,'synthetic-proxy.png');fs.writeFileSync(proxy,png([90,90,90]));
    const raw={...spatialTestFixture(root),shotId:id,videoDesignLock:'lock.json',canvas:'1080x1920',camera:{view:'tabletop'},visibleRoles:['victor'],references:[{role:'victor',path:proxy,kind:'proxy'}],prompt:'Generate a complete new vertical hand-painted scene of a school art exhibition table. This shot has its own distinct subject and framing, fixed warm window light, no text or people, and remains consistent with the approved world. No editing or cropped replay of a different shot.'};write(request,raw);
    const result=spawnSync(process.execPath,[path.join(skill,'scripts/compile-generation-request.mjs'),'--input',request,'--output',compiled],{encoding:'utf8'});if(result.status)throw Error(result.stderr);
    if(JSON.parse(fs.readFileSync(compiled)).sceneImage!==`assets/scenes/${id}.png`)throw Error('Compiler omitted canonical image');
    const image=`assets/scenes/${id}.png`;fs.writeFileSync(path.join(root,image),png(i?[0,160,80]:[220,80,20]));
    records.push({id,sceneId:'S01',image,imageSha256:sha(path.join(root,image)),generation:{id:'actual-generation-'+i,kind:'imagegen-full-generation',requestFile:path.basename(compiled),requestSha256:sha(compiled)}});
  }
  const manifest=path.join(root,'shot-images.json'),timeline=path.join(root,'timeline.json');
  const good={schemaVersion:1,videoDesignLock:'lock.json',shots:records};const spec={openingContract:{speakingRoles:['victor']},shots:records.map(r=>({id:r.id,visibleRoles:['victor'],masterType:'relationship-core',image:`scenes/${r.id}.png`}))};
  const run=async(m=good,t=spec)=>{write(manifest,m);write(timeline,t);return inspectShotImages({manifest,timeline,publicDir:path.join(root,'assets')});};
  if(!(await run()).passed)throw Error('Good independent images rejected');cases.push('design-requests-images-timeline-pass');
  if((await run({...good,shots:records.slice(0,1)})).passed)throw Error('Missing planned image accepted');cases.push('missing-image-rejected');
  if((await run({...good,shots:[records[0],{...records[1],image:records[0].image,imageSha256:records[0].imageSha256}]})).passed)throw Error('Shared filename accepted');cases.push('shared-file-rejected');
  const second=path.join(root,records[1].image),original=fs.readFileSync(second);fs.copyFileSync(path.join(root,records[0].image),second);
  if((await run({...good,shots:[records[0],{...records[1],imageSha256:sha(second)}]})).passed)throw Error('Renamed copied image accepted');cases.push('renamed-copy-rejected');fs.writeFileSync(second,original);
  if((await run({...good,shots:[records[0],{...records[1],generation:{...records[1].generation,id:records[0].generation.id}}]})).passed)throw Error('Same generation reused');cases.push('shared-generation-rejected');
  if((await run(good,{shots:[spec.shots[0],{...spec.shots[1],image:spec.shots[0].image}]})).passed)throw Error('Wrong actual timeline image accepted');cases.push('consumer-mismatch-rejected');
  await run();const cli=spawnSync(process.execPath,[path.join(skill,'scripts/validate-shot-images.mjs'),'--manifest',manifest,'--timeline',timeline,'--public-dir',path.join(root,'assets')],{encoding:'utf8'});if(cli.status)throw Error(cli.stdout+cli.stderr);cases.push('actual-preflight-entry-pass');
  const index=process.argv.indexOf('--template');
  const template=index>=0?path.resolve(process.argv[index+1]):path.join(skill,'examples/remotion');
  let rendererChecked=false;
  if(index>=0 || fs.existsSync(template)) {
    const {assertShotImages}=await import(pathToFileURL(path.join(template,'shot-image-runtime.mjs')).href);
    assertShotImages(spec);
    for(const bad of [{...spec,openingContract:undefined},{...spec,shots:spec.shots.map((s,i)=>i?s:{...s,visibleRoles:[]})},{...spec,shots:spec.shots.map((s,i)=>i?s:{...s,masterType:'layout'})}]){
      let denied=false;try{assertShotImages(bad)}catch{denied=true}if(!denied)throw Error('Bad opening accepted by actual renderer');
    }
    cases.push('renderer-rejects-missing-opening-contract-omitted-speaker-layout-master');
    let rejected=false;try{assertShotImages({technicalProbe:true,shots:spec.shots,audio:null,fonts:[],captions:[],duration:90,fps:30})}catch{rejected=true}
    if(!rejected)throw Error('Production film relabeled technical probe accepted');cases.push('technical-label-cannot-bypass-production');
    const wrapper=(expect)=>{const r=spawnSync(process.execPath,[path.join(template,'render.mjs'),'--preflight-only','--timeline',timeline,'--manifest',manifest,'--public-dir',path.join(root,'assets')],{encoding:'utf8',env:{...process.env,COMIC_SKILL_ROOT:skill}});if(r.status!==expect)throw Error('Actual render wrapper: '+r.stdout+r.stderr);};
    await run();wrapper(0);cases.push('actual-render-wrapper-pass');
    fs.copyFileSync(path.join(root,records[0].image),second);
    write(manifest,{...good,shots:[records[0],{...records[1],imageSha256:sha(second)}]});
    wrapper(1);cases.push('actual-render-wrapper-rejects-renamed-copy');
    fs.writeFileSync(second,original);rendererChecked=true;
  }
  console.log(JSON.stringify({passed:true,cases,rendererChecked},null,2));
} finally {fs.rmSync(root,{recursive:true,force:true});}
