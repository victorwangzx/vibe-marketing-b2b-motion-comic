# Editable design structure

v5使用production-workflow.md的阶段划分：故事策划与三份文稿先行，实际声音后完成逐镜设计。设计顶部写`- 制作流程：news-story-v5`；逐镜记录说话人和front/three-quarter，首镜`母版类型：正常透视Hero`，首镜必须全景建立全片所有出镜人物的位置关系与场景，首位发言人正脸或3/4且嘴眼可用。旧模板中的先场景后声音及两图引用仅供旧schema1项目读取，不能覆盖当前主线。

用户明确指定空间图方式时，优先按environment-hero-sequence.md的绑定指令分支执行；下文等轴测/取消俯视描述仅为未另指定时的默认。俯视与Hero必须共用完整SWIFT总设定，不把俯视线稿的简化当作环境删减。


First read [module dependencies and project contract](module-contract.md) and applicable modules. Scene composition must consume the character capability check; actual-scene proof comes later, after scene and frozen audio exist.

Use this as a concise checklist, not a demand to produce empty sections. Save the real project draft outside the skill, version it and identify confirmation status.

场景阶段的完整设计需包含`- 制作流程：news-story-v5`、`- 全片发言角色：<既定角色ID>`、`- 全片出镜角色：<含不发言者的全部角色ID>`；逐镜补`说话人`（证据插镜写无）、`发言朝向`（front或three-quarter，证据镜不填）、`出镜角色`。首镜母版类型为正常透视Hero，补充`人物关系`与`场景交代`，首镜名册覆盖所有出镜人物；不能只用单人近景或肩背碎片交代关系。

Every new or revised design must read and execute [the per-shot language contract](video-design-shot-language.md). Add a `场景总锁` section and one `### 镜头 <ID>` block for every actual cut. SWIFT PM owns still/world/keyframe design; PACELAMBS owns motion/timing; a dialogue allocation table without these blocks cannot be approved for production.

## Required decisions

- Existing project and authoritative inputs; approved versus proposed changes.
- Character count and roster fixed at planning stage: total narrative-character count; stable role ID/name, identity, visual identifier and function; per-scene visible roster; present-but-offscreen roles and their direction. A four-person example is not a default template.
- Actual audience, business/educational problem, one core idea, fit boundary and action if relevant.
- Marketing task: the exact audience to influence, the belief or decision to move, the specific 神笔马良AI智绘教室 capability that fits the story, source-backed proof, natural product-entry beat, compliant next action, and a testable reach/share hypothesis. Do not treat a logo, slogan or hard sell as a substitute for this chain; do not promise virality or conversion.
- Platform/aspect ratio, visual style, character identity and voice bindings, narration or explicitly requested silence.
- Role-to-audience map: for every speaking role, record existing/project-specified function, the information category it may carry (source fact, verified regional case, attributed viewpoint, analysis or proposed solution), the supporting source, and why this is useful to the target audience. A service-provider role is not a license to address unrelated service-provider operations in a school/education-bureau-facing film; follow [角色职能与受众信息匹配](story-design.md#角色职能与受众信息匹配).
- Preserved title and opening hook; first-frame cover when a platform package is requested.
- Exact display_text and conversational voiceover_text for each continuous speaker turn.
- Dialogue oralization record for each continuous turn: `roleIntent`, one `coreIdea`, `responseToPrevious`, `concreteSituation`, resolved formal terms and `readAloudStatus`. Follow the [role-dialogue oralization contract](story-design.md#角色台词口语化合同); do not postpone rewriting to TTS production.
- User text lock and decision history: exact accepted wording per turn/channel, original confirmation evidence, rejected alternatives, and narrowly scoped approvals. Follow [decision and text locks](decision-lock.md); keep project-specific records outside the skill.
- Pronunciation ledger: must read [pronunciation standard](pronunciation-standard.md). Record exact term/context/turn, display and actual spoken form, target reading and evidence, P0 resolution, engine/voice/override configuration and P1 audition status. Semantic rewrites remain subject to the text lock; ordinary clear readings do not require a new user approval. No claim of a test without evidence.
- Sources: event/publication dates, exact supported claim, attribution, fictional dialogue and unresolved verification.

## 等轴测房间与Hero shot规划

必须在逐镜表之前按environment-hero-sequence.md分别填写两套SWIFT PM：等轴测房间的结构/门窗墙/家具装备/人物占地/通道；正常透视hero的实际首镜ID、首位发言人与全片所有出镜人物的站位/视线、机位/景别、人物设备前后关系；附逐机位可见与画外环境表。等轴测图先生成和核验，hero后生成并直接作为首镜，取消俯视图规划与补一张无关hero的模式。

## Beat / panel table

仅口型/眨眼模式须在场景图中规划可读的肢体交流。仅实际策划采用发言A(3/4)→B(正面)配对时另记pairId、A切镜姿态、B承接姿态与持物接触点，按[场景连续性](scene-continuity.md#静态姿态换画与发言镜头组的动作承接)检查。不同组A可采用不同姿态，不将该要求误写为全片姿态冻结。

For each beat record:

| Field | Decision |
|---|---|
| Shot-language method | SWIFT PM, PACELAMBS or both; include every required method field and the locked scene ID |
| Narrative change | What becomes known, changes or is decided |
| Visual evidence | Recognizable setting, action, reaction or object |
| Panel order | Reading direction, dominant panel and any secondary focus |
| Framing | Establishing, medium, detail, over-shoulder etc. as needed; the first shot establishes all visible cast and room relationships, with the first speaker front or three-quarter; later cuts follow actual speech and narrative need, without a mandatory A/B pair or half-sentence cutoff. Record exact unchanged phrase split, angle-library bindings, semantic cut cue, then measured timecode after audio freezes; follow [scene continuity](scene-continuity.md). |
| Duration | After audio freezes, record start/end/duration for every shot. Every shot must be 2.5–5.0s; close-up/extreme-close-up targets 2.5–3.5s. A close-up above 3.5s needs a specific `durationException.reason` and planned normal-speed review; follow [scene continuity](scene-continuity.md#语义切镜与镜头时长). |
| Text role | Dialogue, brief emphasis, bubble or source note; avoid duplication |
| Motion | Exact reveal/prop event and transition, consistent with camera policy |
| Attention relay | If the character image is mostly static, record whether a semantic animated subheading is needed. When used, include `attentionRisk`, `semanticPurpose`, exact locked text, trigger cue, hold range, quiet zone, competing elements and exit condition; follow [editing-motion](editing-motion.md#静态人物的小标题注意力接棒). |
| Audio | Speaker turn and semantic cue; measured timing only after actual audio acceptance |
| Oralization | Role fit, single core idea, concrete situation, response to the previous line/event and normal-speed read-aloud result; pending oralization blocks text lock |
| Asset | Approved source or new generation need; identity/rights status. For wide-to-frontal dialogue, plan paired scene masters A/B, B consuming the isometric plan, Hero and current speaker original master; paired A informs posture continuity without replacing these references; record shared blocking, dialogue axis, camera positions, prop state and paired continuity check per [scene continuity](scene-continuity.md). |
| Risk | Dense text, occlusion, fact boundary, continuity or timing issue |

For every multi-character speaking beat, also record a dialogue-relation row: actual speaker; primary addressee or whole-group address; secondary listeners; speaker main/secondary eyeline; each visible listener's eyeline, head/shoulder/body orientation and reaction; seated/standing eyeline height; active axis and allowed camera side; screen-left/right positions; expected reverse direction. These values must be copied into the actual scene-generation prompt. A row that only says “A说话” is incomplete.

Do not assign authoritative seconds/frames from word-count guesses. If duration is an estimate, label it and state how it will be measured. Explain whether the runtime is a real user constraint or an inherited untested number. A required short runtime may need an approved script edit, not faster speech.

## Production handoff

- Typeface files/tokens, caption line limits, role labels, measured panels and protected subject zones. If static-character attention relay applies, include the separate `sceneSubheading` token and its actual trigger/hold/exit plan.
- Voice style, approved oralized dialogue, semantic breath groups, phrase-level dynamic-caption strategy, BGM/SFX rights and balance. Audio receives frozen wording; it does not repair essay-like dialogue by silently rewriting it.
- Known dependencies and approvals; no unapproved installation implied.
- For a complete B2B item: native 9:16 and 4:3 cover plans, explicit publishable title/body and five relevant tags. A design-only task need not produce media.
- QA plan for audio, each panel state, mobile reading, full render and source claims.
- Exact pending choices and revision record. Approval status is explicit, never inferred from file existence.

## Module handoff record

Record applicable requirement IDs, approved values/evidence, font/style profile, role capability status/angle limits, A/B blocking and cameras, exact phrase split, pending versus frozen audio timecodes, source/config keys and stage evidence per [module contract](module-contract.md). Planning-time placeholders remain pending; never label unknown paths or unperformed proof passed. Scene assets depend on character capability; editing depends on checked scene + frozen audio + registered performance + text tokens. A later change invalidates only actual dependents.

## 口语化前置交接

角色拟配音的唯一口语化规则为[dialogue-oralization](dialogue-oralization.md)，写稿/改稿/锁文前必须全文读取并执行。设计初稿先逐轮诊断与重述，不能只填pending就把书面台词当成完成稿；正常读出与文字审阅分开记录。发音、气口只消费已确定文字，不临时修稿。用户直接修改的台词是当前基线，旧机器输入须同步后才能生产。


v5机位选择：正脸与3/4是发言人的允许朝向，不要求每轮都生成一组A/B或先3/4再正脸。按实际声音、语义和场景化表演选择必要切镜；需要配对时沿用姿态与接触连续性规则，不为满足旧模板增加镜头。
