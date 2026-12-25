# Scene 阶段胶囊

场景选择及空间规划先读并执行[空间主人位与set固定机位](../set-camera-seating.md)：先判断场景动机，固定主人位和set主/副机位，再按取景安排访客。出镜人物用`scripts/plan_set_cameras.py`安排到背靠实墙的座位，剖切侧不坐人。新项目setStagingRequired=true；既有set读取其catalog中的staging绑定，新set在房间图完成后建立同样配置。

消费实际声音、三份文稿和故事策划。先完成专业制作，再由QA验收输出；不把原图参数存在称为视觉通过。

## 制作顺序

0. Comic人物说话镜头只使用腰以上medium与胸以上close，禁止头部close-up/extreme-close-up；本人明确尽用现有镜头时按shot-images的授权复用分支，不再为景别细节重生。静态可用性只核相机→人物后的景物在原set是否存在。
1. Video Design先锁定逐镜规格：景别、画面用途、可见说话人/受话者、机位需求、scene或graphic；数据展示镜头另列展示内容、来源、阅读设计。结合冻结声音落实时长，不等生图时临时决定。
2. Video Design明确环境方案：复用哪个现有set，或为何需要新项目set；必要设施、空间关系、参考依据及禁止改变项。复用时核对实际目录/ID/原图；新set使用实际查看的具体参考，不改共享源。
3. 先复用合适的等轴测房间图，或据环境方案完整新生成项目房间图并实际检查。这一步先于俯视人物/机位规划，不受尚未确定的Camera1驱动。
4. 先读独立[机位与取景成像原则](../camera-placement-and-framing-principles.md)，再读取并落实[俯视站位与机位规划](../top-view-blocking.md)，完成取景范围、人物关系与实际背景检查后冻结Camera1；镜头规划逻辑只在该文件维护。
5. 生成前实际读取当前发言人对应角度的认证元件/朝向信息，核原图计划近远侧；已知向右的固定源不能套向左镜头。发现不匹配返工镜头，不改库。直接用原房间＋俯视规划＋全员原角色母版生成Camera1正常透视Hero，交代全员与场景；Camera1确定后不再生成等轴测图。后续镜头沿用房间＋Hero＋俯视规划＋当前说话人母版。正脸/3/4由机位实现。
6. 每镜独立生成并检查；纯图文/数据图按graphic用本地字体确定性制作，不让ImageGen生成最终数字和文字。说话人底图的嘴是正常闭合的梭子，不露牙齿、不画开口；张嘴的底图不合格，整张重生成。全部独立镜头图齐且完成实际验收后再做嘴眼，元件库冻结。

## v5真实请求入口

统一compile-generation-request.mjs接收workflowProfile:news-story-v5，stage为layout/hero/shot，productionPlan为file/SHA绑定，shot阶段另有shotId。hero/shot请求传入environment:{image,review}，shot再传入hero:{image,review}。可指定actualImageInputs，编译器会核对其与实际应上传图片逐项一致；不指定时由计划确定，实际调用必须消费编译结果。

productionPlan JSON包含：workflowProfile、canvas、videoDesignLock、dialogueScript、voiceoverScript、captionScript、speechMaster、speechTiming、resourceSelection、characterMasters、world、heroShotId、environment、shots。设计必须声明全片出镜角色，包含不发言者；首镜补充人物关系和场景交代，visibleRoles覆盖全片实际名册。所有文件用{file,sha256}绑定，路径相对各自记录。resourceSelection为{set:{id,catalog},props:[{id,catalog}]}；catalog读取既有set.scenes/PROP.assets，不编造可用资源。

world声明fixedElements、actors、cameras，实际关系和机位描述清楚即可，不强制三维测绘。environment含swiftPM.sections七项。实际环境图/审核和Hero图/审核通过请求environment/hero的image、review绑定传入，不覆盖不可变制作计划；如此建立Hero不会让此前请求的计划SHA漂移。shots逐项有id、kind:dialogue|evidence、visibleRoles、speaker（证据图为null）、addressee、faceView:front|three-quarter、cameraId、swiftPM.sections。Hero绑定shots第一项。

layout请求不要求尚未生成的环境图；hero要求已验收环境图；后续shot要求已验收Hero。review记录status:reviewed、imageSha256、reviewer、findings、unresolved:[]，不得伪填。编译输出只叫生产输入检查，不给新图QA通过。

原schemaVersion1项目继续使用其已批准的旧请求/空间锁；不能用升级扩大它的参考范围。

触发深读：environment-hero-sequence.md、video-design-shot-language.md、shot-images.md；角色身份character-design.md；复杂关系scene-continuity.md；失败image-regeneration-policy.md；后续嘴眼触发facial-library-usage.md。QA实际验收按qa-acceptance.md。

## 镜头规划冻结检查范围（v6.5）

逐镜规划时确定可见说话人，不等成片再统计。每镜记录speaker、visibleRoles；画外音明确visibleSpeaker:false。以实际物理镜头为单位形成需检查的镜头ID清单，数量等于包含可见说话人的镜头数量；空镜、图文及仅画外音不计入，不能固定为某个项目的17镜。

使用`scripts/speaking_shot_scope.py --plan <已锁镜头规划.json> --output <项目notes/planned-feature-scope.json>`冻结原规划SHA、全镜头身份和检查清单。时间线、配准表和抽样计划消费同一清单；只核对一致性，不重新定义范围。规划新增、删减或改变说话人时先修订规划及其范围，再传播受影响依赖；不得以漏做配准或缺库为由缩小检查清单。

新计划声明`镜头规划规范：scene-planning-v2`。Video Design顶部必填环境选择（reuse-existing-set/new-project-set）、环境依据、必要设施、空间关系、主机位、Camera1背景、俯视规划图路径；每镜必填画面用途、机位编号、可见说话人true/false、图像类型scene/graphic，数据展示另填展示内容、信息来源、阅读设计。环境图生成前可声明待制作的俯视图文件，不能冒称已完成；只有进入Hero时才要求实际图及检查。

生产计划新增environmentStrategy:{mode,reason,requiredElements,spatialRelationships,sourceReferences:[file/SHA]}、primaryCameraId及topViewPlanning，字段与已锁Video Design一致。新set必须绑定实际参考；复用set从resourceSelection读取实际catalog。俯视绑定细则只在独立MD维护。旧未改批准合同仅显式spatialPlanningPolicyVersion:1和legacySpatialPlanningReason兼容，不将旧输入冒称新流程。

## 生图前可行性（v6.9）
新executionPolicyVersion:2项目在Hero前绑定productionPlan.preImageReadiness:{file,sha256}，实际compileStoryScene调用preimage-readiness.mjs；layout阶段仍先做房间，不要求不存在的Hero。该JSON绑定timeline、blinkPlans数组及featureSources。每个实际说话role/view列当前manifest与openEye文件SHA、observation.reviewer/findings；不上传嘴眼源。

先用冻结声音完成合法切镜与眨眼窗口，再生图。检查timeline与逐镜frame边界相同、blink角色齐全且planned/同母带、每个说话方向有实际当前源、相机targetRole/viewType匹配。每人只用front和three-quarter两个方向，每方向一个机位位置；全景/中景/近景是同方向的取景覆盖，不另造方向。真实原生源方向与可用尺度须实际看过，再记录findings；生成结果的脸部尺度仍在原图测量阶段核验，不能预先认证未生成图片。缺可行窗口先改规划，不到出图后才修改切镜，也不改冻结库或声音来绕过。

新的v5 Hero/shot编译请求默认策略2，恢复旧项目后重新生成的图同样先做可行性检查；只复用未改已批准图时不重编译、不追改旧图。

用户明确要求声音稍后听、先制作视觉时，绑定真实`visualOnlyAuthorization`及当前状态相同SHA；实际入口仅推迟音轨冻结/最终切点/眨眼窗口，仍检查原角色源、set、机位、座位及静态画面。输出保持静态视觉资格，不因此批准声音、动画或最终成片。默认无该明确指令时保持原顺序。当前角色源读取支持权威library.json的views/eyes层级和已有manifest格式，不为通过检查重建库。
