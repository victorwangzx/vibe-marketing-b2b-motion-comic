# Vibe Marketing B2B Motion Comic

Create a business story whose sequential artwork carries the action and whose sound and typography carry pacing. Motion Comic is the preferred English label; Animated Comic is a broader alternative. This is a standalone, local visual-production workflow in the vibe-marketing series.

For new rendered films, decide and lock the delivery canvas before scene generation and facial-feature registration. A vertical 9:16 final MP4 must be at least **1080×1920** (landscape 16:9: at least **1920×1080**); compose scenes, anchors, mouth/eye placement, typography and motion against that final-size canvas. Probe the exported file and inspect representative frames at output size before delivery. Enlarging a finished 720×1280 video at export does not establish native 1080P visual quality. Do not retroactively remake an approved or published film; only an explicit user choice may set a smaller future delivery.

## Start with continuity

Identify the actual project, approved script, audience, business pain, character/style masters, audio, immutable evidence clips and delivery scope. Read its durable notes before changing anything. If “the current story” is ambiguous, ask a targeted question while researching the medium; do not pick the most recently modified folder as fact.

**出镜角色一律是用户已明确指定、已有身份/母版/项目上下文的具体角色，不是可由执行者为补叙事而泛化或新造的“老师”“校长”“顾问”“家长”等角色类型。** 设计稿先逐一写出具体角色ID、现有母版路径与授权范围；缺少其中任一项时，保留该角色位为“待用户指定”，或改用无人物证据/画外叙述，不得擅自命名、设定职业或建立新角色。此限制同样适用于拟人化的“默认客户”“采购方”等叙事替身。

若用户、项目记录或工作区角色目录已明确给出可用的**发言角色名册**及其母版，该名册即构成对这些具体角色的项目级指定；策划时应优先在名册内分配讲述、事实引述、教育视角或服务商分析职责，不要求用户在每条片中重复点名，也不得无故退回为纯无人物旁白。名册授权角色使用，不授权角色冒充新闻当事人、政府人员、真实受访者，或说出来源未支持的经历与判断；新闻事实仍须按来源边界表达。

Keep approved title, roles, voices and meaning. A medium change authorizes adaptation of panel grammar, not a new product promise or silent script rewrite. Distinguish approval to research, approval of the design and approval to render. Never claim old approvals cover a changed audio master or render contract.

## Project directory continuity

Preserve an existing project’s directory semantics; do not relocate an established design merely because this skill does not prescribe a folder name. For new motion-comic projects in this workspace, use the shared project convention unless the user chooses otherwise:

- `video_design/`: editable design drafts, storyboards, approved design versions and their decision-facing companion documents.
- `notes/`: progress logs, decision history, research notes and QA evidence; never use it as the sole home for an editable video design.
- `source/`: text locks, narration/caption inputs, reproducible manifests and source references consumed by production.
- `assets/`, `audio/`, `renders/`, `qa/`: create only when their corresponding production work actually starts; do not create empty scaffolding in a design-only task.
- `final/`: latest checked audience-facing deliverables only; never place design drafts, source inputs or QA records there.

The project root and only the folders needed by the approved scope should be created. Record any user-selected deviation in the project’s durable decision record before moving files.

Before adapting or resuming production, read and follow [decision and text locks](decision-lock.md). Lock the user's exact accepted wording, explicitly prohibit rejected alternatives, and check actual synthesis/render inputs against that lock before production. A voice, rhythm or layout approval never reverses a wording rejection. Any unauthorized difference blocks the affected production and delivery, even if technical QA passes.

## Mandatory module routing

Read the applicable routes in the mandatory [统一依赖索引](index.md). Character identity/master design also requires [character-design.md](character-design.md). Publishing-copy drafting, revision and delivery require [xiaohongshu-taboo.md](xiaohongshu-taboo.md), the synchronized snapshot of the user-designated base reference. Cover-overlay title and publishing title must use different wording for the same content promise.

Before executing work, **must read in full** [板块依赖与项目契约](module-contract.md), then every applicable module below and the references it marks mandatory. Record source paths, user-approved choices, actual consuming configuration and evidence in the task project. A link, a read receipt or a green file check does not prove implementation. Follow the contract's conditional dependency graph and change-invalidation rules.

| Module | Mandatory before | Authority |
|---|---|---|
| 台词与内容锁定 | Adaptation, synthesis, rendering, delivery or resume | [decision-lock.md](decision-lock.md) |
| 文本与动态排版 | Writing title/caption/note layout or text-animation code | [text-typography.md](text-typography.md) |
| 角色与局部表演 | Character asset work; capability check before scene design | [character-viseme-eyeline-standard.md](character-viseme-eyeline-standard.md) |
| 场景与镜头连续性 | Storyboard composition, scene prompts or generation; depends on actual character capability; must keep scene imagery full-bleed and treat captions as overlays, never image blank space | [scene-continuity.md](scene-continuity.md) |
| 发音规范与术语台账 | Preparing spoken forms, acronyms, polyphonic words or pronunciation overrides; target readings precede audio auditions | [pronunciation-standard.md](pronunciation-standard.md) |
| 配音与音频 | Synthesis, listening, audio edits, timing and phonemes; mandatory semantic-breath submodule | [audio-authority.md](audio-authority.md) |
| 剪辑与动效 | Timeline, transitions, layers and animation implementation | [editing-motion.md](editing-motion.md) |
| 封面与发布内容 | Cover design, publishing copy or scoped platform-package delivery | [cover-publishing.md](cover-publishing.md) |
| 渲染与验收 | Proof renders, full export and handoff | [render-verification.md](render-verification.md) |

Character capability must constrain scenes; actual scene + frozen audio must precede shot-specific character proof. These are separate stages, not a circular prerequisite. Rejected assets or stale upstream checks block affected production. Planning and asset-only tasks must not falsely claim shot/audio proof or inherit irrelevant package gates.

## Workflow

1. **Assess and design.** Read [story and design](story-design.md), [hook design](hook-design.md) before drafting opening text, and [design template](design-template.md). Preserve exact approved wording, audience, identity, scope and tools. Assess character capability and text protection zones before committing scene angles. Save the editable design and obtain its existing required approval unless the user explicitly skips it; no production image/audio/render work before that gate.
2. **Build from dependencies.** Use [production contract](module-contract.md) and the applicable module routes above. Read character capabilities before scene prompts; resolve pronunciation targets before context auditions, then freeze checked actual audio before final timings; validate A/B space before shot registration; complete [local visible-speech proof](local-viseme-shortfilm.md) before expanding a new speaking role/view to the film. Typography, previews and final rendering share approved configuration.
3. **Check and deliver.** Follow render verification and the scoped cover/publishing route. Check actual exports against the requirements table; distinguish technical, visual and normal-speed audio checks. Report missing checks honestly and deliver checked items according to the user's handoff policy without inventing another acceptance gate.

## Business boundaries

Default to the B-end decision maker, not generic consumer advice. Show a concrete operating problem, the product/service fit, unsuitable prospects and a proportionate next step. Evidence must distinguish verified facts, attributed opinion, fictional dialogue and proposed scenarios. Do not invent results, government endorsement or qualification eligibility.

When the user invokes `vibe-marketing-b2b` as well, its applicable copy, cover, narration and production gates remain binding. Read its relevant references rather than copying them into this skill. It is an optional companion, not an installation dependency: without it, use the standalone workflow here and the requested delivery scope. Outside B2B, keep the comic workflow but do not force marketing language or a conversion ending.

## Comic invariants

A panel must convey a recognizable action, relationship, reaction or evidence, rather than being a subtitle background. Keep one primary reading focus and preserve character identity. Do not substitute a floating avatar card, generic eyes/mouth, arbitrary amplitude flapping or a missing remote service for the approved local performance route. Detailed drawing, angle, layer, timing and QA requirements have one authority in the module table; read it rather than using these reminders as a substitute.

Shared character assets stay in their authoritative role folders, external animation-study references in workspace `assets/characters/reference/`, and shot assets in the task project. Keep third-party art, fonts, voices, models and project-specific files out of this distributable Skill unless redistribution is authorized.

## Tools, scope and maintenance

Honor the approved toolchain; otherwise use an existing authorized local Remotion setup for animation/compositing. Discover owned runtimes before diagnosing missing dependencies, following the audio module. Installation, voice/provider changes or remote video services require their actual authorization; this Skill does not grant it.

The cover/publishing route owns complete-package contents and current-platform checks. Do not expand a design-only, asset-only or video-only request into an unsolicited package. Preserve approved openings and scoped revision boundaries.

Version this Skill and its local package together. Follow the host's latest-version-only policy for superseded reusable files; preserve distinct source/provenance and historical notes as required. Do not automatically change other Skills, Git history, tags or remote releases. Local packaging is not a GitHub publication.


## 全流程防遗漏交接

必须读取并执行[全流程执行与交付清单](complete-delivery-checklist.md)。按实际范围逐项核对策划承诺、实际消费者和真实导出；动态小标题/来源卡不能在配音或口型完成后被跳过。专业参数仍由原模块维护，不新增审批或扩大已批准范围。
