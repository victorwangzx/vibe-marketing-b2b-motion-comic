# 强制规则索引

本索引为旧scope和详细规则定位表。新任务先读[阶段化低消耗路由](phase-router.md)和唯一当前阶段胶囊；只有胶囊触发条件命中时才从本表定位详细规则。禁止恢复旧的“所有任务一次读完”方式。机器目录见[registry.json](registry.json)。

| 任务范围 | 必须读取 |
|---|---|
| 所有任务 | [phase-router](phase-router.md)与一个当前阶段胶囊；完整视频另读[goal-efficiency](goal-efficiency.md) |
| 设计/故事 | [environment-hero-sequence](environment-hero-sequence.md)、[design-template](design-template.md)、[scene-blocking-continuity](scene-blocking-continuity.md)、[hook-design](hook-design.md)、[story-design](story-design.md)、[xiaohongshu-taboo](xiaohongshu-taboo.md) |
| 文案 | [cover-publishing](cover-publishing.md)、[hook-design](hook-design.md)、[xiaohongshu-taboo](xiaohongshu-taboo.md) |
| 封面 | [cover-delivery](cover-delivery.md)、[cover-publishing](cover-publishing.md)、[image-regeneration-policy](image-regeneration-policy.md)、[text-typography](text-typography.md)、[xiaohongshu-taboo](xiaohongshu-taboo.md) |
| 人物/资产 | [facial-library-usage](facial-library-usage.md)、[character-design](character-design.md)、[character-viseme-eyeline-standard](character-viseme-eyeline-standard.md)、[image-regeneration-policy](image-regeneration-policy.md)、[local-viseme-shortfilm](local-viseme-shortfilm.md) |
| 场景/镜头 | [environment-hero-sequence](environment-hero-sequence.md)、[scene-blocking-continuity](scene-blocking-continuity.md)、 [facial-library-usage](facial-library-usage.md)、[character-design](character-design.md)、[character-viseme-eyeline-standard](character-viseme-eyeline-standard.md)、[image-regeneration-policy](image-regeneration-policy.md)、[scene-continuity](scene-continuity.md)、[story-design](story-design.md) |
| 配音/时间轴 | [audio-authority](audio-authority.md)、[kokoro-english-policy](kokoro-english-policy.md)、[pronunciation-standard](pronunciation-standard.md)、[speech-breath-design](speech-breath-design.md)、[kokoro-acoustic-padding](kokoro-acoustic-padding.md)（Kokoro无安全静音/试听交接） |
| 字幕/剪辑/动效 | [facial-library-usage](facial-library-usage.md)、[caption-panel-geometry](caption-panel-geometry.md)、[caption-segmentation](caption-segmentation.md)、[character-viseme-eyeline-standard](character-viseme-eyeline-standard.md)、[comic-layout-and-delivery](comic-layout-and-delivery.md)、[editing-motion](editing-motion.md)、[local-viseme-shortfilm](local-viseme-shortfilm.md)、[scene-continuity](scene-continuity.md)、[text-typography](text-typography.md) |
| 渲染 | [render-verification](render-verification.md) |
| 交付 | [render-verification](render-verification.md) |

读取依赖与生产依赖须区分：角色C0先约束场景，实际场景和冻结音频后才完成C1；发音目标P0先于试听P1，不循环要求尚未生成的WAV。文案依赖xiaohongshu-taboo，封面/发布标题分字段；1080P画布前置约束资产、锚点、排版与导出。纯封面/文案不重开已批准影片。

多人、多机位或明确有场景布局的制作还必须读取[scene-layout-enforcement](scene-layout-enforcement.md)，将锁定布局、当前机位投影、真实生成请求与原图审查接到实际注册/渲染入口。

## 视频文字安全区

设计、字幕、文字叠加、渲染与交付必须读[text-safe-area](text-safe-area.md)：制作文字区、内部缓冲、平台排除区分别记录；完整组合及动效最外缘核验。

## 口语化前置交接

角色拟配音的唯一口语化规则为[dialogue-oralization](dialogue-oralization.md)，写稿/改稿/锁文前必须全文读取并执行。设计初稿先逐轮诊断与重述，不能只填pending就把书面台词当成完成稿；正常读出与文字审阅分开记录。发音、气口只消费已确定文字，不临时修稿。用户直接修改的台词是当前基线，旧机器输入须同步后才能生产。

## 角色对白与声音表演

初稿、台词润色、锁文与配音指导必须读取[natural-dialogue-template](natural-dialogue-template.md)。纯文字阶段完成文字与表演意图，真实音频听审单独记录，不强制生成音频来交付模板。

连续镜头生图（新建或本次返修）必须读取[swift-pm-continuity](swift-pm-continuity.md)，作为场景提示词的统一组织与实际消费入口；不追改未变的历史批准图。

角色声音、参考和输出语速复用：[角色语音参数与实际语速锁](role-voice-profile.md)。

所有实际制作/返修启动前与复盘时必读[module-timing](module-timing.md)。
