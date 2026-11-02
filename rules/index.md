# 强制规则索引

先读[执行合同](execution-contract.md)，再按实际范围完整读适用规则及requires依赖。以下均为执行规范，不能当作可选参考；任务类型只是入口，文件内适用条件继续有效。未适用的特殊操作不因索引列出而自动授权。机器目录见[registry.json](registry.json)。

| 任务范围 | 必须读取 |
|---|---|
| 所有任务 | [decision-lock](decision-lock.md)、[execution-contract](execution-contract.md)、[module-contract](module-contract.md)、[workflow](workflow.md)、[complete-delivery-checklist](complete-delivery-checklist.md) |
| 设计/故事 | [design-template](design-template.md)、[scene-blocking-continuity](scene-blocking-continuity.md)、[hook-design](hook-design.md)、[story-design](story-design.md)、[xiaohongshu-taboo](xiaohongshu-taboo.md) |
| 文案 | [cover-publishing](cover-publishing.md)、[hook-design](hook-design.md)、[xiaohongshu-taboo](xiaohongshu-taboo.md) |
| 封面 | [cover-delivery](cover-delivery.md)、[cover-publishing](cover-publishing.md)、[text-typography](text-typography.md)、[xiaohongshu-taboo](xiaohongshu-taboo.md) |
| 人物/资产 | [facial-library-usage](facial-library-usage.md)、[character-design](character-design.md)、[character-viseme-eyeline-standard](character-viseme-eyeline-standard.md)、[local-viseme-shortfilm](local-viseme-shortfilm.md) |
| 场景/镜头 | [scene-blocking-continuity](scene-blocking-continuity.md)、 [facial-library-usage](facial-library-usage.md)、[character-design](character-design.md)、[character-viseme-eyeline-standard](character-viseme-eyeline-standard.md)、[scene-continuity](scene-continuity.md)、[story-design](story-design.md) |
| 配音/时间轴 | [audio-authority](audio-authority.md)、[kokoro-english-policy](kokoro-english-policy.md)、[pronunciation-standard](pronunciation-standard.md)、[speech-breath-design](speech-breath-design.md) |
| 字幕/剪辑/动效 | [facial-library-usage](facial-library-usage.md)、[caption-panel-geometry](caption-panel-geometry.md)、[caption-segmentation](caption-segmentation.md)、[character-viseme-eyeline-standard](character-viseme-eyeline-standard.md)、[comic-layout-and-delivery](comic-layout-and-delivery.md)、[editing-motion](editing-motion.md)、[local-viseme-shortfilm](local-viseme-shortfilm.md)、[scene-continuity](scene-continuity.md)、[text-typography](text-typography.md) |
| 渲染 | [render-verification](render-verification.md) |
| 交付 | [render-verification](render-verification.md) |

读取依赖与生产依赖须区分：角色C0先约束场景，实际场景和冻结音频后才完成C1；发音目标P0先于试听P1，不循环要求尚未生成的WAV。文案依赖xiaohongshu-taboo，封面/发布标题分字段；1080P画布前置约束资产、锚点、排版与导出。纯封面/文案不重开已批准影片。

## 视频文字安全区

设计、字幕、文字叠加、渲染与交付必须读[text-safe-area](text-safe-area.md)：制作文字区、内部缓冲、平台排除区分别记录；完整组合及动效最外缘核验。

## 口语化前置交接

角色拟配音的唯一口语化规则为[dialogue-oralization](dialogue-oralization.md)，写稿/改稿/锁文前必须全文读取并执行。设计初稿先逐轮诊断与重述，不能只填pending就把书面台词当成完成稿；正常读出与文字审阅分开记录。发音、气口只消费已确定文字，不临时修稿。用户直接修改的台词是当前基线，旧机器输入须同步后才能生产。
