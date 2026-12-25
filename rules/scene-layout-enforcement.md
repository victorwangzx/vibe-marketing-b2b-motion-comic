# 场景布局的实际消费与放行

当前首镜及输入参考以production-workflow.md为准：首镜全员关系与场景建立，房间图＋全片出镜人物原母版；后续对白为房间图＋Hero＋当前说话人原母版。本文旧v4两图合同仅用于已批准schema1历史项目，不覆盖当前生成入口。

用户明确指定空间图方式时，优先按environment-hero-sequence.md的绑定指令分支执行；下文等轴测/取消俯视描述仅为未另指定时的默认。俯视与Hero必须共用完整SWIFT总设定，不把俯视线稿的简化当作环境删减。


本模块用于多人、多机位或明确有场景布局要求的新建/返修制作，消费scene-blocking-continuity与scene-continuity的空间要求，不另设座位或机位默认。纯角色肖像/五官C0、未改的已批准历史影片不自动重做。用户锁定的角色、家具、座位、动作与声音保持原样。

## 布局不是提示词附件

必须执行environment-hero-sequence.md。manifest声明environmentReferenceMode:isometric-room-hero-v1及clearancePlan；实际入口先拒绝俯视母版、缺hero首镜绑定及人物/设备占地相交。正常透视hero看图后补bodyDeviceSeparation审查，不能凭占地数据代替实际穿插核验。

### 两张母版的实际消费

本规则消费scene-continuity的双母版顺序与样式选择，不另设场景。新建/返修多人、多机位请求绑定`spatialMasters:{file,sha256}`，指向项目`source/spatial-masters.json`（绑定路径相对请求文件）。布局图不再只是可跳过的文字附件。

manifest为`schemaVersion:1`，包含`world:{file,sha256}`、`layoutMaster`与`coreMaster`。world采用同一明确坐标系，包含：`walls`（各墙kind为solid/windowed/open、二维span与依据）、`wallElements`（门/窗/屏的kind、wallId、墙上span、heightDescription和依据；没有时在notApplicable明确原因）、`furniture`、`actors`（positionXY/bodyFacing/propOwnership）与`cameras`。相机逐一记录positionXY/targetXY/horizontalFovDegrees及positionDescription/viewDirectionDescription；长度单位可以是米、毫米或明确的归一化设计单位，不强求真实三维测绘。

- layoutMaster：kind只能为isometric-cutaway（俯视规划已取消），独立swiftPM.sections七项、image文件/SHA及review文件/SHA。
- coreMaster：kind为normal-perspective，shotId绑定实际首镜，独立swiftPM.sections七项、cameraId、image及review文件/SHA。
- review：status为reviewed，实际imageSha256/worldSha256、reviewer/findings和unresolved数组。第一张额外记录relationshipCoverage，按世界记录列全墙、固定元素与人物ID；第二张额外记录layoutConsistency:passed和第一张layoutImageSha256。只能在实际看图核对后填写，机器不会认证观察内容。
- 请求：spatialStage为layout-master/core-master/shot，cameraId对应同一世界的机位；backgroundVisibility逐项记录固定元素的state（visible/out-of-frame/occluded）和reason，遮挡另填occluder。actualImageInputs保存实际传给工具的图片路径：第二张包含第一张；后续镜头同时包含两张和本镜可见角色身份图。

运行`scripts/validate-spatial-masters.py --request <实际请求.json>`；`compile-generation-request.mjs`已在写输出前调用它，完整保留两张图、机位与背景绑定、将固定世界/机位/可见背景写入实际prompt，并计算实际全部上传量。**生图工具必须消费编译输出的prompt和actualImageInputs**，不能编译检查后又读取未经编译的旧prompt调用。生成台账绑定真正提交的编译请求SHA及结果SHA；编译输出保留sourceRequest便于追溯。准备两张母版本身时可用LAYOUT-MASTER/CORE-MASTER编号，不计作正片新镜头；正片仍用S01T01。布局图阶段不要求未来的核心图，核心图阶段要求已完成的布局图，逐镜阶段要求二者，避免循环依赖。

权威实现为工作区tools/scene-layout/spatial_master_contract.py，发行包带runtime快照。prepare_scene_request的新多人请求也调用同一实现；启用spatialMastersRequired的布局在注册/空间放行前再次检查。旧冻结影片不追改，新请求不能借旧锁缺字段跳过。自有包装器必须经过同一门禁，禁止另开不检查的直接生图分支。

门禁核对真实文件/SHA、两图职责、七项设计、前置审查、实际参考输入和二维取景范围；它能拒绝“相机背后的西窗被声明为人物身后可见背景”等已发生错误，不能证明生成图真的遵守布局。高度/遮挡、桌边/人物/道具及观感继续实际逐图检查。自测`python3 runtime/scene-layout/test_spatial_masters.py`覆盖缺第一张、缺第二张、同图改名、过期SHA、未上传参考及背景冲突；技术正例不等于视觉母版合格。

场景默认重新生成。沿用宿主的图片修改授权偏好；修复/编辑旧图片仅在用户明确指定时执行，不能从“修正画面”自行推导修图授权。`prepare_scene_request --operation edit`须绑定含准确用户原话、operation及shotIds的指令文件；默认generate。角色母版是身份参考，不是旧场景编辑目标。用户禁止修图时不再提交编辑请求。此编辑入口只适用于并非“不合格图返修”的单独创意编辑任务；一旦候选图未通过验收，必须执行[ImageGen失败图重新生成规则](image-regeneration-policy.md)，即使用户笼统说“修正/改好”也不得把失败图送入编辑、局部重绘或扩图。

首次建立Hero的含角色请求读取项目`source/character-master-bindings.json`，以roles对象绑定原母版及SHA；Hero通过以后原母版仅在本地核对，后续镜头按下述两图参考合同执行，不再要求远程逐角色上传。`--identity-references-only`用于文字空间设定+角色母版的新场景生成，禁止混入旧场景/布局图。`--text-only`仅适用于无可见角色的场景，不能为避开修图而丢失角色母版约束。原有带布局图路径仍适用于用户允许的参考生图，不表示编辑已获授权。

`room_visibility.py`从同一相机裁剪真实世界墙面和已定位固定物，projection/请求入口拒绝与计算矛盾的背景标签；不能直接把“西窗”写成“画面左窗”。未知固定物位置不得假称精确投影。室外显式使用environment.type:open-air及backgroundGeometry，保留同一角色/家具尺度体系，不能把室内墙壳带入外景。有限背景几何是设计包络，不证明真实地理或实际遮挡；输出仍须独立看图核对。新增机位重新锁定，不将错误生成图反向解释成原机位。

项目建立`source/scene-layout-lock.json`，唯一保存坐标系/单位、房间与桌子、角色世界座位/桌边、逐镜机位/取景、画内角色和视线、背景投影及场景验收索引。近端/远端、左/右均从当前机位计算，不能把世界的西/东直接当画面的左/右。新增配对镜头不改变旧镜头的世界/机位哈希。

人物身高、桌面/椅面高度、坐姿眼位依据与机位属于同一锁。站立身高不能冒称已测坐姿眼高；代理头高如为设计近似必须明示，生产尺度仍须对原母版/真实场景核对。camera显式使用`mode:locked-extrinsics-and-intrinsics`，固定position/target/focalPixels/principalPoint/canvas；不能因生成图难看而擅改机位或挪人。发言镜头在`speakingFaceConstraints`绑定现有front或three-quarter库/朝向及manifest SHA；实际纯侧脸或强俯仰不以已有两套库强贴。源尺寸/库改变会阻止旧请求继续使用。

工作区工具在`tools/scene-layout/`，独立包在`runtime/scene-layout/`：

1. `render_projection.py --lock <布局> --shot <镜头> --output <投影.png> --font <实际字体>`生成当前机位投影与同名JSON。使用已有Pillow/NumPy；代理物按逐像素深度遮挡，不把桌沿辅助线覆盖到前景躯干。源坐标先检查代理躯干与桌体无相交；这不是对生成图人体的自动碰撞识别。图中代理几何/坐姿头高是明确设计示意，不是成片人物、图像实测或可用场景。 用作生图参考时可加`--clean-generation-guide`：同一机位/坐标生成带深度的房间墙顶地面，不带标签/视线/彩色边线；技术标注版留作审查，避免辅助线被画进成片。房间壳不代替门窗陈设布局或真实图的尺度验收。
2. `prepare_scene_request.py --root <项目> --shot <镜头> --identity-action <身份动作.txt> --projection-image <投影.png> --references <母版/场景...> --output <请求.json>`直接读取锁定布局，计算角色画面顺序、桌角和背景方向。身份/画风/动作另写，禁止另写冲突的座位/屏幕方向默认。真实图像调用消费该请求的prompt及references，保存请求SHA与真实结果SHA；生成成功仍是candidate。
3. B镜头的shot记录`requiresAcceptedA:{shotId,scene}`；准备请求时先核对A的实际布局放行，并要求本次图像参考确实包含该A。A尚未通过，不生成B，不用另一张“相似构图”替代。

锁的主要字段为`room,worldAxes,table:{center,size,corners:{NW,NE,SE,SW}},actors:{角色:{seatXY,seatSide,schematicHeadCenterZ,name,color}},shots:{镜头:{camera:{position,target,canvas,focalPixels,principalPoint},visibleRoles,gaze,backgroundProjection}},sceneReviews`。完整4人关系镜头的visibleRoles指实际可见头部；局部/画外镜头须按真实可见范围建立对应机位与证据，不能删掉应出镜的人以绕过检查。未支持的投影/遮挡先标待核，不伪填观察点。

## 真实图片逐项审查

先看实际原图，再在同一张图上标注角色位置、桌边/端部与关键背景，逐项核对身份、座位、身体朝向、视线、桌沿/桌头、持物、尺度与接触。不能只看“画了四个人”“门窗没换边”，也不能在错误图上反向重写布局。失败图片按用户清退要求删除并保存SHA/失败原因等非素材记录；返工必须执行[ImageGen失败图重新生成规则](image-regeneration-policy.md)，修改prompt或布局/机位输入后生成完整新图，禁止编辑、修图或局部重绘失败图。

每镜review绑定实际场景SHA、机位设计SHA、生成请求文件/SHA、标注图/SHA、真实reviewer与method:`actual-image-and-locked-projection-review`，记录`observedRoles`（headCenterPixels/seatSide/facing/gazeTarget/propState）、`observedBackground`、`spatialChecks`（longSideSeats/tableEnds/handsAndProps/bodyOrientation/scaleAndContact，各有status/findings）及unresolved。只有真实审查完成且无未决问题时可写passed；没有统一像素残差能自动证明空间自然。sceneReviews以镜头ID绑定review路径/SHA。

## 实际入口阻断

`layout_contract.py --root <项目> --shot <镜头> --scene <原场景> --report <QA>`检查实际文件/请求/布局绑定、角色顺序、桌边、视线与背景记录及全部审查状态。它校验观察记录，不会识别人脸或自动判断图片；真实标注不能凭空填写。缺记录、拒绝、旧图/旧机位、未决项均非零退出。

共享`register_scene_features.py`在创建/覆盖任何注册文件前自动查找源场景所属项目的上述锁；存在锁时即强制检查`sceneLayoutShotId`和真实放行，不能靠漏填/关闭配置字段跳过。本工作区当前项目的静态渲染、C0及声画证明入口也在真实渲染前调用同一门禁。其他项目/工具须将门禁接入自己的实际入口；安装Skill不会自动接管任意第三方渲染器。新适用项目必须先建立布局锁，不能以“尚未创建锁”回避流程。

回归至少包含实际注册入口缺审查/旧配置漏字段时拒绝且不改现有文件；用已发生的桌头错位/角色顺序错误作明确数值夹具。夹具、文件SHA和入口通过都不等于真实场景获批。首次真实图片通过前只可声明已验证拦截范围，不能声明全制作链已完成或生成器已保证遵守布局。

## 可选坐姿支点代理

原座位中心方块不足以证明前臂支桌可实现。需检验此姿态时，actor可显式提供`schematicHeadOffsetXY`和`proxyPose`，描述髋/肩中心、躯干宽深、两臂肩肘腕/手中心与腿/鞋落点；只支持明确的seated-supported-forearms代理，不把其他手势强套成支桌。保持相机、桌椅与座位不动，头/躯干前倾作为姿态设计另记，坐姿头位仍为近似值。

render_projection实际消费该代理：检查躯干与桌体不相交、肘腕/手在桌面范围及高度、鞋底落地，再写图；prepare_scene_request将同一投影支点写入请求。上肢单段不超过设定身高¼是该粗代理的限幅，不是人体学标准。技术碰撞/落点通过仍不能替代实际生成图的身份、尺度、姿态和接触审查。

## 独立固定世界锁与逐镜表演的消费

新建或本次返修布局须建立独立`fixed-world.json`，记录`fixed.worldAxes/table/actors/chairs/props`及原决定依据；`scene-layout-lock.json`用`fixedWorld:{file,sha256}`和`fixedWorldRequired:true`引用。现有接口中的对应字段是消费展开值，必须与固定源一致，不能另行手改。actors冻结姓名、seatXY、seatSide、身高等身份/座位数据；镜头的`performanceByRole`只存原位旋转、视线与明确道具动作，禁止seatXY/position等平移覆盖。

共享`fixed_world_contract.py`由实际`layout_contract.projection`调用，生成请求、投影和空间门禁都继承它；错误世界SHA、座位交换、家具尺寸/固定道具漂移及镜头级位置覆盖均在输出前拒绝。它检查数据，不自动识别图片。独立包同工具位于`runtime/scene-layout/`。

`render_projection.py`按同一世界渲染所有角色的几何，允许人物头部在画外而肩背仍进入取景；近景按实际相机近裁面裁几何，落在相机后的桌角记null，不移动桌子以硬塞完整桌角。原位上半身旋转保留椅子/脚底及手肘支点，重新检查肢段和桌体接触。持纸姿态显式绑定双手/腕的抓握点与纸张尺寸；这些代理只证明具体设计检查范围，不能冒充真人解剖或最终画面。

每次镜头请求保存固定世界SHA、当前投影、实际母版与道具数据；逐镜叠加图不得反写固定源。实际原图验收仍按上节执行，缺对应投影、可见桌角/道具/座位核对或发生已知世界矛盾时，门禁必须保留未通过。

固定世界新流程中的多人关系图（至少三位可见头部，或显式`projectionAuditRequired`）须绑定`projectionAudit:{file,sha256}`。使用`projection_anchor_audit.py <实际标注输入.json> --report <报告.json>`，从未改的实际输出图标注同名可见桌角、固定道具或椅面锚点，按预先记录的像素容差重投影测量；不得把设计投影抄成观察值，也不编造被遮挡的角点。容差和标注误差属于项目及源分辨率，不把某项目数字当通用标准；证据不足保持pending。

空间消费者读取实际报告及输入SHA，并重算当前世界/相机投影；缺报告、失败、不同图/世界/机位或观察漂移均拒绝。近景裁掉锚点时，绑定已合格配对关系图、实际裁切/遮挡与剩余可见参照单独审查，不声称隐藏家具已经实测。本门禁测可见点的一致性，不自动识别人和家具，也不恢复真实3D尺寸。

镜头还须消费已批准逐轮对话关系，不能只按角色ID复用一张永远看向同一人的场景。可绑定`conversationPlan:{file,sha256}`及shot.turnId，实际请求入口核对primarySpeaker、primaryAddressee和发言者gaze；改变对象但仍沿用旧朝向时拒绝。固定世界校验允许原位转向，逐轮关系校验则要求这次转向符合本轮对白，二者分别执行。

## 连续镜头的SWIFT PM消费

新建或本次返修的连续场景必须执行[swift-pm-continuity](swift-pm-continuity.md)，将shared时间/光线/画风与逐镜意图绑定到真实请求入口；完整/compact请求均实际消费七项，不能只在文档中罗列。固定世界与逐轮对白仍为权威，不增加换座或编辑旧图的授权。

## 用户指示重选既有图片的来源复核（v3.25.0）

用户明确要求从已生成的合格图重选、且项目已明确采用可见连续性而非精确像素标准时，原生成请求保留原文与原SHA。当前review可绑定existingImageReselection，包含真实用户指令及精确选图SHA的decision、原generationLedger和generationRequest；不得改写旧请求冒充本轮生成。

共享existing_scene_reselection.py由layout_contract实际调用，核对原生成记录未拒绝、图像/请求真实对应，同一角色世界头位/桌边/身高、同一机位、固定道具与动作、桌面足迹及顶高不变。旧实心代理改成薄桌面的建模表示，不替换实际原图审核；旧来源或当前实际空间不符合则拒绝。当前原图仍须完整核对身份、桌沿、持物、身体/道具遮挡、尺度、接触、环境及未决项，不能把已检查脸部推广成整图通过。

受影响镜头必须从选回的未改原图重新标注、注册与C1，不沿用另一张图的锚点。错图SHA与未通过状态须被实际生产入口拒绝；正例及错图/换机位/改写旧请求负例分别留证。数值和静态证据不替代正常速度声画验收。


## 用户已选完整空间母版的镜头标识（v3.26.2）

采用用户已选完整图片作为空间依据时，`image_master_contract.py`读取项目当前锁的唯一全景`shotIds`，不在共享消费者中写死某个项目的S02。合法编号迁移不改变原图、身份、空间或真实视觉审查，也不豁免同场景的可见发言/嘴眼/C1。空、重复或多个全景ID仍拒绝；原母版用于别的机位、场景/世界/请求/审查SHA不符仍按原门槛阻断。实际整片还须消费批准设计及唯一全景约束，不能以字段命名替代内容检查。

独立包须包含`layout_contract.py`真实导入的`image_master_contract.py`；仅入口`--help`通过不能证明条件分支所需模块齐全。验证当前完整图的实际空间入口，并保存旧硬编码错误及零/多全景、错机位负例；不会据此取得口型或整片通过。

## Hero确立后的两图参考合同（v4.5.1）

后续镜头只上传已通过的Hero与环境设计图。`spatial-masters.json`绑定`generationReferencePolicy:{file,sha256}`（项目真实决定，mode为hero-environment-only）及`localCharacterMasters:{file,sha256}`。Hero审查实际记录`identityRoles`完整角色清单；身份仍以本地原角色母版核对，不把参考选择变更当作视觉通过。

实际`prepare_scene_request.py --hero-environment-only`从同一manifest取得两图，拒绝附加references。`compile-generation-request.mjs`调用`validate-generation-references.py`，`layout_contract.py`在实际场景放行时再次调用共享`hero_environment_references.py`。两图缺失/替换、加入逐角色代理/QA、缺Hero身份审查、本地母版漂移均拒绝。数据与图像审查、固定世界、投影审计、C0/C1及冻结声音门槛不变。用户只纠正参考图流程时，不得擅改这些质量要求。

回归须在实际编译入口验证两图技术正例及原多角色上传失败例；测试夹具明确不代表真实Hero通过。首次Hero初始化保留既有原角色母版输入，不以制作代理为前置，不自动生成半身照。只有用户明确要求建立/评估代理时，才进入独立身份代理测试任务。

## 已确认裁切图与实际请求来源（v4.6.3）

用户已明确选择当前实际图片及可见连续性标准时，允许把同一完整生成原图等比cover缩放并裁成目标画幅；前景倾听者可裁切，说话人和必要关系仍须清楚。源图比例不同不自动构成失败。不得把构图许可解释为取消其他空间、解剖或声画QA。

既有重选门禁的decision可绑定normalization:{operation:uniform-cover-crop,sourceFile,sourceSha256,targetSize}。实际消费者核对原始生成台账输出SHA，逐像素重算ImageOps.fit(LANCZOS)，拒绝变形、改图或替换来源。generationRequest保留实际编译请求原文，沿sourceRequest及layoutPreparation的SHA链读取原始几何，不改写旧请求。原机位、桌面、角色世界点/座位、固定道具与动作仍须一致。

prepare_scene_request.py的hero-environment-only输出真实referencePolicy绑定，不得被旧layout-and-references字符串覆盖。空间锁未重复记录上传路径时，require_from_lock可从当前镜头经SHA绑定的review→generationRequest读取实际输入，不为重复路径而在生成后修改机位设计锁；缺失、错SHA与缺母版仍拒绝。

实际回归须包括已确认裁切正例、旧错误裁切假设、缺用户选择、错误原始SHA、裁切改像素、编译来源漂移、世界点变化及旧参考合同字符串负例。通过只证明来源/数据检查，不证明画面自然或C1完成。


## Explicit existing identity-master authorization (v4.8.0)

The default remains exactly Hero+environment. Only an explicit user decision may add an EXISTING original role master for specified role/shot IDs. Bind `identityReferenceException:{file,sha256}` to a `user-authorized-existing-identity-master` record with userInstruction, role, shotIds, master file/SHA and inputRevision. The master must match the current localCharacterMasters authority. New portraits, proxies, failed images, unlisted roles and unlisted shots remain forbidden. Use the real prepare entry `--identity-reference-exception`; both compiler and scene-consumer preflight recheck actual input files. Never patch compiled output to evade the gate.

A substantive new input round may list previousFailures with real id/errorClass and old compiledRequest file/SHA. The old receipts must prove the former two-image input. Keep those failures unresolved in history; exclude only this bound prior-input set from the new-round circuit count. Two same-class failures in the new input round still block. Merely renaming errors/inputRevision does not reset the gate. This exception changes reference selection only: actual original-master identity comparison, spatial, anatomy, C0 and C1 acceptance remain mandatory. Clothes, glasses or facial hair alone do not establish identity.


## 仅本地五官注释元数据的严格依赖刷新（v4.8.3）

原PNG、母版、geometry、视角与世界/机位均未改变，只有原母版来源别名或有独立原图证据的源锚点注释更正时，可保留既有实际静态空间记录。它不是重选图片，也不能借用`existingImageReselection`或伪造用户选图；原生成请求、编译请求、生成原图及原review保持原字节和SHA。

`sceneReviews`可另绑`localFeatureMetadataRefresh:{file,sha256}`。权威消费者`local_feature_metadata_refresh.py`由`layout_contract.require_scene`实际调用：绑定完整old/new锁快照、可精确重建原SHA的before/after角色manifest、原状态PNG与geometry/比例/母版、独立源点纠正记录及标注图；old/new锁唯一材料差异只能是指定角色/视角约束的manifestSha。新增的来源别名须与旧master/masterSha完全相同，源点注释只能新增其证据绑定及本地patch元数据，不能修改状态、图像、geometry或源资格。

逐镜继续校验原场景与生成台账、原raw输出、原review、实际compiled→sourceRequest→layoutPreparation链；保留固定世界、视线、原图观察和原SWIFT检查。旧空间证据仅在这些精确相等检查通过后继续使用，不能把“新hash已填写”视为刷新成功。相机1px、view、任何源PNG/生成原图/scene/geometry或旧请求变动、缺receipt均须拒绝。实现只支持上述两种已验证的元数据模式，其他改变沿原返修流程处理。

记录必须显式`scope:existing-static-space-evidence-only,C0Passed:false,C1Passed:false`。源点、元件形状兼容、裸脸、完整C0/C1与正常速度声画仍逐项检查；源资格或形状失败继续在生产PNG前退出。未改历史影片不因此追改。独立包对应`runtime/scene-layout/`，用`test_local_feature_metadata_refresh.py --report <QA.json>`做隔离协议/文件负例；项目可另加`--project <项目>`验证真实入口，不能把夹具当作视觉通过。

## 机位中的受话人方向（v4.10.0本地候选）

“看向Victor”等身份字符串不能证明实际左右关系。新请求由`camera_actor_relations.py`读取同一`camera_basis`和固定世界，输出发言者看向受话人的带符号水平角度、画面左右及各角色头中心前后深度；`prepare_scene_request.py`将其加入真实prompt与请求记录。头中心在相机后方不自动证明整个身体不可见，也不能据此自动添加前景肩部；局部身体是否入镜仍须原图与空间检查。

新请求显式`cameraActorRelationsRequired:true`时，实际图像review须在发言角色中记录独立观察的`gazeScreenSide:image-left/image-right/camera-axis`。`layout_contract.require_scene`重算同一机位关系，缺观察、反向或旧机位记录均拒绝。新建review也可显式启用此检查；不重写未改变的历史认可。头部正面/3/4选择不等于要求头部转角精确等于视线角，眼神、身体朝向、部分遮挡仍实际看图，不能拿几何记录代替视觉。

失败例须包含东北机位看西南侧人物、同排东侧受话人却被画成右侧的真实反向输入；检查必须在实际空间消费者中拒绝反向观察，保留正确观察正例。修改机位须沿设计QA更新，不镜像既有角色/五官库迁就错误画面。源图身份通过不自动保留其错误空间通过结论。此模块未完成发行打包前，不宣称旧ZIP已包含修复。
