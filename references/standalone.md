# 独立运行指南

本 Skill 的独立发行包包含完整规则、校验器、Kokoro气口处理与原生音素时钟工具、便携嘴眼处理工具、Remotion起步工程和四角色素材。不要求安装基础 Vibe Marketing Skill。

## 安装与配置

解压 Release ZIP，将顶层 `vibe-marketing-b2b-motion-comic` 放入客户端的技能目录。Codex 通常使用 `~/.codex/skills/`，其他客户端按其说明配置。克隆 GitHub 仓库时，仓库根目录本身就是技能目录。

先运行 `python3 runtime/doctor.py` 查看已有能力。该命令不安装软件、不下载模型、不修改系统。Python选择已有环境；Node、FFmpeg和字体均由使用者配置。不要复制作者电脑的绝对路径。

核心Python工具使用 numpy、soundfile、Pillow；中文Kokoro另需 kokoro、jieba、pypinyin及模型自身要求的依赖。建议使用Python 3.10或更新的兼容环境。Node建议20或更新兼容版本。Remotion示例的具体版本见 examples/remotion/package.json。第三方依赖没有打包或自动安装；安装前按用户环境的批准规则处理。

Kokoro模型取自 https://huggingface.co/hexgrad/Kokoro-82M ，配置其完整缓存后设置 `KOKORO_LOCAL_MODEL_DIR`；同时保留Hugging Face所需缓存。本包不含模型和音色文件。模型、第三方代码和字体各遵守其自身许可；Remotion的使用许可和付费条件须按 https://www.remotion.dev/license 核对，不能把Skill的MIT许可当作第三方许可。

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
