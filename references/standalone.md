# 独立运行指南

用户明确指定空间图方式时，优先按environment-hero-sequence.md的绑定指令分支执行；下文等轴测/取消俯视描述仅为未另指定时的默认。俯视与Hero必须共用完整SWIFT总设定，不把俯视线稿的简化当作环境删减。


本 Skill 的独立发行包包含完整规则、校验器、Kokoro气口处理与原生音素时钟工具、便携嘴眼处理工具、Remotion起步工程和四角色素材。不要求安装基础 Vibe Marketing Skill。

## 安装与配置

解压 Release ZIP，将顶层 `vibe-marketing-b2b-motion-comic` 放入客户端的技能目录。Codex 通常使用 `~/.codex/skills/`，其他客户端按其说明配置。克隆 GitHub 仓库时，仓库根目录本身就是技能目录。

先运行 `python3 runtime/doctor.py` 查看已有能力。该命令不安装软件、不下载模型、不修改系统。Python选择已有环境；Node、FFmpeg和字体均由使用者配置。不要复制作者电脑的绝对路径。

核心Python工具使用 numpy、soundfile、Pillow；中文Kokoro另需 kokoro、jieba、pypinyin及模型自身要求的依赖。建议使用Python 3.10或更新的兼容环境。Node建议20或更新兼容版本。Remotion示例的具体版本见 examples/remotion/package.json。第三方依赖没有打包或自动安装；安装前按用户环境的批准规则处理。

连续动作缺失背景时按`rules/independent-clean-plate.md`增加独立空景，原完整人物镜头仍保留。`runtime/local-viseme-compositor/supporting_background.py`使用既有Node校验当前生成请求与真实输出来源；项目manifest路径、skill_dir和图像输出须填写自己的实际目录。可选`vision_instance_masks.swift`仅在已具备macOS14+与Swift/Vision环境时后台执行`swift <工具> <原图> <输出目录>`，没有跨平台自动安装或模型下载；输出只是待核验alpha候选，可能漏脸、漏桌子，不能直接当可用角色/道具层。其他系统使用已有且获授权的分离方法，不因安装Skill取得新工具安装授权。

Kokoro模型取自 https://huggingface.co/hexgrad/Kokoro-82M ，配置其完整缓存后设置 `KOKORO_LOCAL_MODEL_DIR`；同时保留Hugging Face所需缓存。本包不含模型和音色文件。模型、第三方代码和字体各遵守其自身许可；Remotion的使用许可和付费条件须按 https://www.remotion.dev/license 核对，不能把Skill的MIT许可当作第三方许可。

## 备注字体与注释生成

注释工具位于`runtime/video-typography/`。已有Pillow环境运行`render_annotation_layers.py --contract <文字配置> --plan <注释计划> --output <项目输出目录>`；此入口在输出图片前读取实际字体SHA、内部名称与OS/2字重。字体需自行提供合法可用的静态OTF/TTF，路径相对文字配置文件或显式绝对路径，不使用作者个人路径。默认备注Regular400且透明背景，独立于字幕SemiBold；工具不安装字体/依赖。

渲染现有注释图片前运行`font_contract.py --contract <同一文字配置> --plan <同一计划> --manifest <实际注释manifest> --report <项目QA.json>`，绑定真实PNG及字体消费证据。检查只证明声明的字体/文件与消费者一致，不认证位置、可读性、版权归属或正常速度声画；这些仍须按规则实际检查。未使用本生成器的渲染路径须接入等价前检，不因安装Skill自动获得门禁。

## 配音、气口与口型

1. 按 rules/index.md 读取适用规则，准备并锁定台词、发音P0与segmented-v2气口计划。示例计划不能冒充真实审查。
2. `node scripts/validate-dialogue-breath.mjs --profile segmented-v2 --plan <计划.json>`。
3. `python3 runtime/video-generation/kokoro_breath_master.py --plan <计划.json> --root <项目>`。计划须启用 `pronunciationReviewRequired:true` 并填写真实审查路径；可用 `python3 runtime/run_audio.py ...` 入口强制检查该字段。输出为待听审音频，不能直接标为冻结。
4. 真实听审、气口测量通过后按原规则冻结WAV。`python3 runtime/local-viseme-compositor/native_audio_timeline.py --review <审查.json> --output <时序.json> --fps 30` 从原生音素和实际静音编辑映射口型，模型配置读取上述环境变量。
5. 读取 assets/characters/catalog.json、各视角manifest及geometry。使用当前嘴眼元件，不独立重新居中；将人物贴入新场景后仍须完成C0/C1、裸脸、锚点、遮挡和声画检查。示例工程是合成起点，不代替生产门禁或生成场景图。
6. examples/remotion 提供JSON驱动的画面/音频/字幕/局部图层入口。在该工程目录中，用户按批准的依赖安装方式准备其package.json后，通过Remotion CLI渲染。新项目使用实际字体文件、批准的样式和片内安全区，不靠字体族名替代。渲染后执行规则要求的技术、视觉和正常速度听审。

环境检查、脚本自测和示例工程渲染仅证明各自检查范围；不证明新故事的发音、角色几何、气口或成片已经通过。

## 本地与公开版本维护

作者现有工作区保持原工具、运行环境与角色目录；发行过程只生成快照。工具源目录由打包参数指定，发行包内保存来源哈希。规则的owner仍是唯一维护来源，不在发行快照中另起一套默认。版本从SKILL.md读取，同步README、registry、ZIP、Git tag与Release；兼容性功能增加使用minor版本，不重置为1.0。

## 角色与示例

四个日漫角色及其元件使用 assets/characters/CHARACTER-LICENSE.md 的独立许可：允许免费商用，禁止违法内容和恶意抹黑Victor形象。Victor角色参考本人照片生成，其余三人为虚构角色；不含真人原照、外部研究材料、写实角色或模型。角色可用状态详见catalog，不将历史认可当作新镜头通过。

作者近期成片可在小红书搜索账号 `doremi_grocery`，或抖音搜索 `VictorWangWZX`；作者说明近期作品均使用Comic Skill制作。工作流强调语义气口、Kokoro本地配音与口型库复用，减少按镜头购买视频生成服务的需要。实际成本依设备、图像生成额度和第三方许可而变。

### 独立包完整性门槛

维护发行包必须使用工作区权威`tools/comic-release/build.py`或等价完整构建链，组装Skill规则、共享运行工具、Remotion示例与角色资产；安装目录本身不含全部发行依赖，不能仅遍历安装目录，或过滤旧ZIP中当前不存在的路径，来生成自称完整的新包。先验证`runtime/doctor.py`、`runtime/run_audio.py`、音频与嘴眼工具、`examples/remotion`、四角色catalog/geometry/素材及distribution-manifest的实际文件与哈希。完整包验证可用后切换当前引用，旧包及源码快照继续保留，不删除或覆盖；ZIP解压成功、规则SHA一致或新增MD存在，不足以证明替代包可独立使用。


### 旧schema1项目的多人布局入口

多人/多机位先按scene-continuity用SWIFT PM设计两张母版：等轴测房间参考（取消俯视模式）→正常透视核心镜头。准备自己的spatial-masters.json、世界记录和真实图片审查，再运行`python3 scripts/validate-spatial-masters.py --request <本机请求.json>`及原编译器；后续请求实际包含两张参考图。新包自带runtime/scene-layout/spatial_master_contract.py，作者已有工作区由脚本从请求所在工作区寻找tools/scene-layout，无个人路径默认，不安装新依赖。规则、绑定和二维取景自测不能替代图像空间核对或完整声画审看。

新生成含人物场景时，在项目`source/character-master-bindings.json`填写`{"roles":{"角色ID":{"master":"本机原母版绝对路径","masterSha256":"该文件实际SHA256"}}}`，可选`identityAnchor/identityAnchorSha256`。使用者替换为自己的文件或包内获授权角色路径，不沿用作者个人路径。`prepare_scene_request.py --root <项目> --shot <镜头> --identity-action <文字设定> --identity-references-only --references <本次全部角色原母版> --output <请求.json>`读取文字布局并核对真实输入；生成服务由使用者已有工具调用，工具不会自动安装或调用外部服务。母版参考的新图生成不等于修复旧场景，默认不授权edit。数学背景检查与实际图片、解剖、空间检查分开记录。

多人/多机位任务先读rules/scene-layout-enforcement.md，建立项目自己的布局锁，再用runtime/scene-layout中的投影/请求/放行工具。布局门禁只需Python标准库；技术投影图使用已有NumPy/Pillow及用户实际字体。没有这些依赖时按宿主安装授权处理，不能自动安装。共享注册器在源项目启用布局锁后自动执行放行；自有渲染器仍须接入同一CLI门禁，Skill安装不自动接管任意软件。示意坐姿头高与代理盒碰撞不证明生成图人体或实际镜头已经合格。

### 旧schema1项目的SWIFT PM连续镜头

连续场景按rules/swift-pm-continuity.md配置项目自己的source/scene-swift-pm.json和布局绑定；runtime/scene-layout/prepare_scene_request.py自动编译七项，最终请求由使用者已有图像服务执行。运行python3 runtime/scene-layout/test_swift_pm.py检查结构与连续性输入门禁；无需新增依赖或付费调用。人工/助手仍须阅读真实原图，检查视线、接触、背景和风格，不把自测当成生图通过。

## 角色语音参数复用

先读各自角色卡的 `role-voice-profile` 块，再用 `runtime/video-generation/bind_role_voice_profiles.py --plan <计划.json> --bindings <角色卡路径清单.json> --output <绑定后的计划.json>` 接入已有Kokoro环境。路径清单格式为 `{ "roleVoiceProfiles": { "角色ID": { "file": "角色卡绝对路径", "sha256": "实际角色卡SHA" } } }`；新用户填写自己的解压目录，不照抄作者路径。JSON块仅作为数据读取。角色基准WAV是语速参考，不是将旧台词拼进新片的素材。

包中三位已有开头语速参考，郭老师目前只有音色绑定、缺参考与语速基准；首次启用须补自己的基准，工具会明确拒绝缺测。新文本的原生时长预检、倍率校准及实际输出率核验仍须完成；角色配置不保证任意文本一次生成即合格。依赖沿用现有Kokoro环境，无新增安装项；模型、voice pack、字体不随包提供，不自动安装。真实新WAV须绑定气口与语速测量后通过试听入口，完整正常速度听审后才冻结。

角色复用必需的最小验收记录与已有短证明随角色资产分发，均绑定实际SHA并改为解压目录内的相对路径；不依赖作者项目目录。它们只保留原测试镜头的接受范围，不代替新场景C0、C1或正常速度听审。模型、字体和第三方运行时仍不包含在包内，也不自动安装。


## v5现有场景与道具配置

新项目按rules/production-workflow.md执行：声音先于场景制作，视频先于发文/封面交付。使用者需提供已有set和PROP目录；本包不宣称附带作者的私人场景/道具库，也不自动下载或安装它们。项目resourceSelection通过catalog.file及SHA引用各自manifest.json：set清单为scenes数组（id、image、sha256），PROP清单为assets数组（id、file、sha256），文件路径相对各自清单目录。选择实际存在且使用权清楚的条目，别照抄作者路径。

角色母版绑定使用原始文件及SHA。productionPlan采用相对路径或使用者配置的实际路径，保持锁定不变；生成环境与Hero后，在下一次请求中另行绑定实际图片和检查记录。默认编译入口为scripts/compile-generation-request.mjs，workflowProfile为news-story-v5；旧prepare_scene_request.py的几何协议只处理原有已批准项目，不替代新主线。没有现成目录时先明确资源缺口，不把新造资源冒充既有set/PROP。

脚本前检只核对输入和方法，验收仍须检查实际图像、声音和完整视频。用户委托QA时由QA执行，不默认逐条等待人工；不具备的感知检查如实保留待完成。
