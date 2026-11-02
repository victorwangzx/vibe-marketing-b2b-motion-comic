---
name: vibe-marketing-b2b-motion-comic
description: Adapt B2B education and business stories into motion-comic videos using sequential panels, character voiceover, restrained layer animation and readable dynamic captions. Use for 动态漫画、连续漫画视频 or motion-comic adaptations, including alternatives to unavailable video-generation services. Preserve approved scripts and deliver an editable design before production; not for plain subtitles or full character animation.
license: MIT
metadata:
  version: "3.9.0"
  author: "Victor"
---

# Vibe Marketing B2B Motion Comic

独立发行安装、运行入口与角色许可见[独立运行指南](references/standalone.md)，在新环境执行前必须读取。不要求安装基础 Vibe Marketing Skill；本地既有项目继续使用已批准的共享工具和角色目录。

## 强制执行入口

`rules/`中的文件是强制执行规范，不是可选参考。开始或恢复任务时，必须先完整阅读[rules/execution-contract.md](rules/execution-contract.md)和[rules/index.md](rules/index.md)，再完整阅读本次任务适用的规则及其强制依赖。未读取、未落实或缺少规定验收证据，禁止进入受影响的生产阶段或宣布交付通过；不得以“references只是参考”、模型变化、上下文压缩或旧项目记忆解释跳过规则。

[rules/workflow.md](rules/workflow.md)保存本Skill的业务定位、原有流程与批准边界，首次执行本Skill或恢复相关工作必须完整读取。按索引选择当前任务规则，不把不适用的制作阶段强加给纯文案、设计或资产任务。已有用户批准不因目录迁移而失效；规则冲突按执行合同处理。

- `rules/`：适用时必须读取、执行并核对实际产物的规范。文件内明确标为示例/建议的内容保留其原性质，不能冒充用户批准或普遍硬参数。
- `references/`：可选研究来源、案例或历史记录；不得作为生产规范的唯一出处，也不能覆盖强制规范。
- `scripts/`：执行检查工具。配置或脚本通过只证明它实际检查的项目，不能替代视觉检查或正常速度听审。

每项要求在项目持久记录中串联规则来源、批准值、实际消费配置、产物及验收证据。按执行合同运行规则台账检查，以及原有适用的文本锁、音频、H3、Remotion预检和导出审计；不新增一轮无必要的用户批准。

角色元件准备、镜头配准和嘴眼合成必须读取并执行[rules/facial-library-usage.md](rules/facial-library-usage.md)，实际读取几何/母版比例，并在渲染前校验消费者导出的嘴眼合同；文档存在不等于渲染器已消费。

## 调用与维护

当前本地版本为 **v3.9.0**。策划阶段必须先锁定本片角色总数、逐场出镜名单和画外在场者；多人发言节拍必须填写对话关系表并写入生图提示词。具体要求见[rules/scene-blocking-continuity.md](rules/scene-blocking-continuity.md)。

人物/场景生成前必须执行[母版提示词依赖](rules/character-design.md#母版提示词与场景补充)：通过角色卡的真实链接读取母版同目录的原始提示词，再补场景细节。发言人仅正面或3/4，景别独立按叙事需求选择，见[场景规则](rules/scene-continuity.md#发言视角与景别分别锁定)。

视频文字、字幕及底色/动效边界必须执行[rules/text-safe-area.md](rules/text-safe-area.md)，不得把封面裁切profile用作片内安全区。

多人场次从策划开始就必须执行[rules/scene-blocking-continuity.md](rules/scene-blocking-continuity.md)；没有已锁定人数/角色清单、逐场出镜清单、调度图和逐发言对话关系表，不得进入漫画场景生图。

静态肢体交流与每组3/4→正面动作承接由[rules/scene-continuity.md](rules/scene-continuity.md#静态姿态换画与发言镜头组的动作承接)维护；仅口型/眨眼模式也必须让场景姿态表达人物交流。不同3/4组可以变化，其配对正面镜头承接本组动作状态。

恢复、渲染和交付还须执行[rules/complete-delivery-checklist.md](rules/complete-delivery-checklist.md)：完整范围逐项对账，已批准动态小标题、来源卡及双封面/文案不得漏做；技术状态匹配不替代解剖与正常速度审看。

Comic片内小标题使用阿里妈妈数黑体，字幕使用普惠体3.0 75 SemiBold；字号沿项目批准值。具体字体与“只锁方案、不改成片”的边界见[rules/text-typography.md](rules/text-typography.md)。
