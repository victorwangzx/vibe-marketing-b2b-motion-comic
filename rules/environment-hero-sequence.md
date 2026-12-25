# 等轴测房间 → 俯视站位机位 → Camera1 Hero → 逐镜头

本文件拥有v5环境与镜头制作顺序。总体前置是已完成故事、三份文稿与实际声音，见production-workflow.md。既有项目沿其持久记录中的批准路线执行，不另加载历史规则。

## 制作

1. 根据故事选择现有set、prop，读取实际目录/manifest及原图。优先复用适合的等轴测房间图；需要调整时在项目生成新图，不改共享资产。
2. 房间规划与镜头共用SWIFT PM的固定世界：角色/物件、墙门窗家具设备、位置与所属关系、时间、光线和画风；每镜另写叙事用途及机位构图。世界不变，镜头实际可见背景随相机改变。
3. 等轴测房间先完成；再按独立[top-view-blocking.md](top-view-blocking.md)形成实际俯视人物站位/机位图并冻结Camera1。之后以原房间图＋俯视图＋全片出镜人物原母版直接生成Camera1正常透视Hero，不重新生成等轴测图，绑定实际首镜S01T01。Hero是实际首镜，必须用正常透视的全景／关系建立镜头交代短片所有出镜人物（含不发言者）、彼此位置关系及所在场景；不能用单人近景、画外座位说明、画缘肩背或后续正反打代替整体介绍。首位发言人采用正脸或3/4侧脸，嘴眼清楚无遮挡，实际输出尺度足以制作口型；通过机位和站位兼顾全员关系，不以便于口型为由裁掉其他人物。 权威要求见production-workflow.md；首镜人物不能只以肩背碎片或文字坐标代替。
4. 后续每镜使用房间图＋Hero＋当前说话人原母版。身份以原母版为准；Hero负责空间/光线/镜头连续性。无可见说话人的证据插镜不硬塞人物母版。
5. 身体朝向、受话视线、手/设备接触、物体支撑和前后遮挡在提示词及原图中做对；不把示意坐标当生成精度承诺，也不要求在近景展示全部环境。
6. 全部独立镜头图齐全并完成静态验收后，再根据声音制作嘴眼。镜头不适配时返工项目镜头或实际配准；既有feature库不改。

明确的站立/坐姿、指定set、工具和参考流程沿用用户决定。需要工程投影或特殊空间方案时按其已明确范围读取对应细则，不能将其默认叠加到所有镜头。

## 制作前检与QA

编译入口负责实际输入、说话人、母版、允许朝向、资源和版本对应；输出叫production-preflight，不给尚未生成的图片放行。实际图的身份、发言人可读性、空间/视线/接触、画幅和文字污染由QA验收；不以参数齐全替代看图，也不从图像风格差异推导新增库需求。

v5生产计划/请求格式在scene胶囊，统一编译器实际消费，首镜执行全员关系合同，后续执行房间图＋Hero＋当前说话人母版。场景实图放行使用source/scene-layout-lock.json的basis:story-scene-continuity-v5、productionPlan:{file,sha256}和sceneReviews:{镜头ID:{file,sha256}}。真实review为status:reviewed、imageSha256、productionPlanSha256、reviewer、unresolved:[]；observedRoles覆盖实际可见角色，发言人有faceView和mouthAndEyesReadable；checks的identity/spatialContinuity/contacts/framing分别保存passed和具体findings。此记录绑定实际验收，不要求QA复述生产过程或提交工程坐标。

## 全部首帧先行的生产交接

notes/first-frame-bank.json使用schemaVersion2、workflowProfile:news-story-v5、requireAllFramesBeforeFacialWork:true；productionWorkflow以file/SHA绑定制作主线，新流程sequence为[isometric-plan,top-view-blocking,first-speaker-hero,all-shot-images,mouth-eyes]，bank声明spatialPlanningPolicyVersion:2；旧已批准未改bank沿原序列。默认流程无需伪造一条用户批准原话。

designLock绑定真实逐镜设计锁，shots完整覆盖shotIds。每项实际image/review以file/SHA绑定，status:reviewed；review为status:first-frame-reviewed、shotId、imageSha256、reviewer、findings、unresolved:[]。全部齐备后bank.status为all-first-frames-reviewed。共享first_frame_bank_gate实际消费，缺图、复用、旧SHA或未完成验收均拒绝；bank只证明交接完整，不代替角色/嘴眼/声音或整片验收。

失败图保留SHA与原因并停用，依新的实际输入完整重新生成；不因保留文件而重新启用，不为凑齐bank填假审核。

## 用户空间权威分支（v6.3.0）

用户提供站位/肩线/三机位图并逐条定义时，以其真实原图及明确解释为权威，不用执行者重画的小插图替代。人物位置、身体肩线、头部对视、机位和背景方向同时规划；不得把桌边方向当成肩线方向，也不把肩线误认成目光线。仅在用户指定的交谈对中落实平行/相向等关系，不外推所有人物永远共用一条肩线。

用plan.userSpatialAuthority绑定既有项目权威记录。world.userBlockingContract消费其shoulderRelations、cameraAssignments、frontViewForegroundRequired和backgroundBindings；不同机位仍属于同一原等轴测空间。用户正脸过肩要求存在时，actual shot必须记录真实受话人肩部前景；角色脚点、图中约定与背景锚点共同决定前景画缘，不能沿旧默认。

用户图像独立于身份图像：Hero原房间＋全员原母版之外，增加真实用户图参考；后续原房间＋Hero＋说话人原母版之外，增加同一用户图。只因真实用户明确给出该调度权威启用，不增加未授权代理、候选眼源或其他人像。request的actualImageInputs必须与编译输出逐项一致，并实际用于工具调用。

当前显式三人/三机位接口由scripts/user-spatial-authority.mjs实施，真实story-scene-request入口调用；项目已有活动空间权威时，旧计划不得省略绑定。缺平行关系、机位角色互换、混成同一背景、漏上传用户图及正脸漏对视人肩膀均拒绝；其通过只证明真实输入与约束消费，不认证生成结果。实际原图仍核对相邻桌边、身体朝向、可用头部角度、肩膀遮挡和两向背景。

相机的3/4观察角须分别相对各自目标人物的身体／头部朝向计算，不以相机图标平行或同一世界方向代替。目标人物肩线不平行且要求相同有向观察角时，两条取景轴必须相应错开。用户指定某机位位于另一个机位与人物之间时，同时检查该位置关系与每人的实际观察角，不能只移动图标而保留错误取景轴；俯视图消费者须在写出前核对这些几何关系，并用已失败的旧机位做拒绝回归。具体坐标和角度属于项目规划，不作为所有项目通用默认。

空间权威记录可选绑定planningDiagram:{file,sha256}，用于用户明确纠正后已核查的俯视机位规划。实际编译器须同时上传原用户图与该规划，不替换原图；按实际输入数量分别标注身份图、原图和规划图编号，遗漏或SHA变化拒绝。规划通过不等于镜头背景或人物透视通过。
