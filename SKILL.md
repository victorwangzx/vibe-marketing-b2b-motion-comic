---
name: vibe-marketing-b2b-motion-comic
description: "v10.6.9。动态漫画：对话式 B2B 教育短片。台词严禁核对腔/AI味/空话铺垫，单一审《发言稿》且全稿同病一步改齐，概念与路径分流给信息图。整包复盘后清理中间态和缓存。需要用户确认时只提示一次并交出文件本身。Create dialogue-driven B2B education motion comics; use for 动态漫画、连续漫画视频 or motion-comic adaptations."
license: MIT
metadata:
  version: "10.6.9"
  author: "Victor"
---

# Vibe Marketing B2B Motion Comic

先读工作区要求、项目持久记录及[阶段路由](rules/phase-router.md)。新完整项目完整读取一次[制作主线](rules/production-workflow.md)，再只读取当前阶段胶囊；按真实触发条件深读专业规则，不递归预载全部规则。恢复时核对已读文件SHA，未变不重复展开。

故事必须经用户本人明确确认后才能写后续三稿及制作；QA不得代签故事。确认与下班后QA授权范围见[策划阶段门禁](rules/capsules/planning.md)。

新增/复用场景先执行[空间主人位与set固定机位](rules/set-camera-seating.md)：主人位和机位归set，访客按取景入座；主机位各有3/4副机位，新空间同样适用。出镜人物必须背靠实墙，用`scripts/plan_set_cameras.py`一次生成座次和机位，剖切侧不能坐人。现有元件库已声明 3/4 朝向时，3/4 机位放到该侧，不改库。用户所称 1/2 是正脸，1/4 与 3/4 是左右约 45 度的侧脸；侧脸两只眼睛都要完整露出，远眼被挡住就返工镜头。

配音只维护一份权威MD＋角色配置，按[角色Python入口](rules/character-python-speech.md)由共用Python自动编译JSON后录制；旧手工JSON不能进入新合成，取消配音QA。气口由稿里的标点留在录音里，录完用`restore-order`恢复对白顺序并删掉填充句，然后直接交本人审核。`calibrate-breaths`再插静音会被拒绝。Victor/李校长/郭老师已建py，陈经理实际出场时再建立。

Comic说话镜头使用腰以上关系镜头与胸以上近景，不生成整颗头特写；静态可用性只核相机→人物后方景物在原set存在，详见[镜头规则](rules/shot-images.md)。用户明确复用现有镜头时按实际授权记录，不为统一景别重生。

所有底图的嘴眼清除统一调用[自由选区＋平涂肤色Python](rules/flat-skin-base.md)，禁止渐变补肤。底图的嘴是正常闭合的梭子；张嘴的底图重生成，不拿去贴口型。日常镜头走 `shot_flat_lasso_register.py`：选区即锚点，底图两锚点定长度与倾角，元件同名两锚点对齐该长度与倾角后一次相似变换贴合。实际注册入口拒绝旧harmonic、整片羽化和`eyeSharedCompactness`。

## 核心流程

新闻正文＋已有角色母版 → 场景化故事与钩子 → 发言稿 → 配音稿＋字幕稿 → 声音 → Video Design锁定镜头规格和环境选择 → 复用或生成等轴测房间图 → 按[俯视规划](rules/top-view-blocking.md)确定人物站位及主机位 → 房间图＋俯视图＋全片出镜人物原母版生成全员关系Hero → 房间图＋Hero＋当前说话人母版生成后续镜头 → 根据声音与镜头图制作口型/眨眼及合成 → 验收并交付视频 → 交付发文及独立9:16/4:3封面 → 整包与效率复盘 → 清理中间态和缓存。

Hero是实际首镜，必须用正常透视的全景／关系建立镜头交代短片所有出镜人物（含不发言者）、彼此位置关系及所在场景；不能用单人近景、画外座位说明、画缘肩背或后续正反打代替整体介绍。首位发言人采用正脸或3/4侧脸，嘴眼清楚无遮挡，实际输出尺度足以制作口型；通过机位和站位兼顾全员关系，不以便于口型为由裁掉其他人物。可见发言人限现有库支持的正脸或3/4，靠机位实现。听众可侧背或裁切。先完成全部独立镜头图，再做嘴眼，不额外制作半身照或身份代理。

多人对话中的中景默认采用“关系型中景”：在画缘保留受话者少量肩背、袖口或手臂，形成可读的前景关系；近景收紧到说话人的脸/上胸，仍保留对面人物少量真实肩背；只有特写可以只露出说话人。中景不得只是近景的等比例缩小或同构图复刻，具体设计与请求门槛见[逐镜头图](rules/shot-images.md)。

制作要求规定用什么、如何制作；生产前检检查实际输入和交接；[QA](rules/qa-acceptance.md)验收真实作品的事实、故事、声音、身份、空间、自然性和声画效果，不能把制作方法移到QA才执行，或在验收时另造制作要求。用户明确委托下班后等无法人工审核的后续环节时，QA在该范围内验收与返工；不授予故事审批权。

完整制作从首项调研开始按[工作项计时](rules/goal-efficiency.md)记录初稿、逐次修改、检查和等待。新项目交接实际绑定计时台账，缺项不得以空泛占位报告放行。

新项目默认executionPolicyVersion:2，实际入口落实独立脸部外观证据、制作/检查共用当前输入、默认一份发文与实际双标题、Hero前可行性及词级配音风险；对应字段见当前阶段专业规则。旧批准资产不追改，不增加抽样帧或用户审批。

## 执行入口

完整视频按goal-efficiency读取既有目标，只有没有未完成目标时建立完整视频目标；纯Skill维护、策划或单阶段任务不自动建立视频目标。

```sh
node scripts/init-execution-state.mjs --project <项目> --phase planning --workflow full-video
node scripts/record-production-output.mjs --state <项目>/notes/execution-state.json --name <当前阶段产物> --file <实际文件>
node scripts/advance-execution-phase.mjs --state <项目>/notes/execution-state.json --next <下一阶段>
```

v5状态使用schemaVersion2，阶段为planning → script → audio → scene → animation → video-delivery → copy-cover → delivery。repair仅在实际缺陷时插入并返回。交接字段和责任边界见制作主线。已批准schemaVersion1旧项目保留原顺序，不追改旧片、文本、母版或音频。

用户明确给出站位／肩线／三机位手绘时，按environment-hero-sequence的用户空间权威分支将真实原图、交谈对关系、机位及两向背景一起送入实际生成；不得只在聊天复述。

场景请求使用统一编译入口，v5请求显式写workflowProfile:news-story-v5；输入计划格式见[场景制作](rules/capsules/scene.md)。旧请求仍按其已批准模式检查，不因新版增加参考范围。

```sh
node scripts/compile-generation-request.mjs --input <请求.json> --output <实际编译请求.json>
```

## feature QA 成本规则

调用现有库的制作与成片检查统一消费[feature-qa-policy.json](rules/feature-qa-policy.json)：取消逐镜18态图像检查；保留原图锚点、冻结库和配准参数核对。需检查镜头清单在逐镜规划时冻结：数量等于包含可见说话人的物理镜头数量，排除空镜、图文与仅画外音，不写死17。时间线、配准和QA核对同一清单。合成后每个需检查镜头只随机抽1帧，持久记录后不反复重抽，复核嘴眼缩放、倾角和偏移。实际入口使用`scripts/feature_qa_policy.py`验证抽样计划，不调用旧逐帧或18态闭环来补齐标志；没有执行的检查不宣称通过。

新生产先运行`required_reads.py`列当前真实读取差异，按`render-verification`的`production_preflight.py`接入前检后再渲染。原图观察、保护区和音频冻结分别由所属模块消费。外部听审及相应音频上传沿`audio-authority`的持续拒绝；实际听审不是默认交付硬门槛。

### 强制工序门禁（v10.6.0，2026-12-09）

渲染前与成片后必须实际运行共用套件`scripts/motion_comic_qa_suite.py`（权威副本亦在`tools/local-viseme-compositor/`）。只抽查首镜或只看配置文件不算通过：

```sh
# 改锚点/视角/选区后：级联同步 plan→layout-reviews→lock→guide→selection→registration SHA
python scripts/motion_comic_qa_suite.py sync-hashes --project <项目>
# 写入逐帧 frameSpeakers，防止 L-cut 跨话轮错误张嘴
python scripts/motion_comic_qa_suite.py sync-speakers --project <项目>
# 渲染前全镜体检：双向眼嘴镜像、眼框倾角/锚点覆盖、鼻区误伤、胡须残留、Film.tsx 说话人门禁
python scripts/motion_comic_qa_suite.py preflight --project <项目>
# 成片后：全部镜头说话中点 + 全部 L-cut 闭嘴点抽帧拼板（必须消费实际导出 MP4）
python scripts/motion_comic_qa_suite.py audit-export --project <项目> --mp4 <成片.mp4> --out <项目>/qa/export-audit-sheet.png
# 交付硬门：对照成片/底图像素与角色母版比例；禁止读配准锚点；不通过不得交付
python scripts/motion_comic_qa_suite.py accept-delivery --project <项目> --mp4 <成片.mp4>
```

`accept-delivery` 写出 `qa/delivery-acceptance/acceptance-report.json`。`passed` 不为 true 时 video-delivery 交接失败。该报告不得读取 `notes/registration` 或制作锚点。

`register_scene_features.py`已双向拒绝`eyePairHorizontalMirror`与`mouthPairHorizontalMirror`不一致；只翻眼不翻嘴、或只翻嘴不翻眼均失败。渲染器消费`frameSpeakers[f]`：仅当音频说话人等于当前画面`speaker`时驱动口型，否则强制`REST`。视角声明与元件库须一致：实际未达3/4侧脸角度、且眼已用正脸库时，嘴也必须用正脸库，不得假称3/4。

## 持续有效的边界

- 需要用户确认时只提示一次，并交出要确认的文件本身，不只给路径。同一确认、同一文件，不因目标续跑、阶段空转或后续回合再追问。确认项或文件变了，才重新提示一次。用户未回复时保持等待登记，不把沉默当成催促信号。
- 新闻事实先读原文，区分新闻核心、来源观点、原创对白和产品建议；不伪造现场、效果、背书或预算。
- 使用已有具体角色、原母版、角色卡及声音；配音稿和字幕稿共享轮次ID，生产与交付执行文本锁，不临时改写已定内容。
- 既有feature/角色元件库冻结，未经用户明确库级指令不改、不新增，不用项目临时库绕过。原图只确定替换元件尺寸、位置和倾角；实际替换效果另验收。
- 图片不合格时修改实际输入，完整重新生成项目图；不修复失败图，不修改共享set/prop/角色源。失败图保留并停用；同类失败不在相同输入下无限重试。
- 配音按实际角色参数、术语、重音和气口制作；已完成口型且用户限定局部修复时，优先按[audio-authority](rules/audio-authority.md)的后期分流处理，不能自动扩大成整轮重读。已接受冻结母带的声画验收不要求模型直接接收音频，不虚构新听审。
- 新视频默认使用已获授权的Remotion环境；字体、库、布局和QA本地消费。无用户授权不安装依赖、切换声源或启用前台操作。
- 封面完整通铺、独立双比例、本地字体排字，默认不加版权或制作署名；文字及图像样式沿用封面权威规则。

新环境先读[独立运行指南](references/standalone.md)，不把作者个人路径当安装依赖。适用的专业规则仍须落实到实际消费者和产物；文件/SHA或脚本通过只证明其检查范围。

制作开始前必须启用[模块计时与并行复盘](rules/module-timing.md)；首次制作、返修、等待与实际并行分别留证，复盘按模块汇总并对项目总用时去重。

复盘须按模块复盘规则完成资产梳理：验证可复用项后纳入工作区assets/tools对应权威位置，登记实际引用及归档后验证证据。

新建外部配音按同角色集中连续录制，配音稿须用符号呈现全部标点及无标点气口；执行当前语义气口规则的“同角色集中配音与完整气口呈现”。保留局部返修范围与H3原生声音选择。
