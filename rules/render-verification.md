# 渲染与验收

**试片、批量渲染、最终导出及交付前必须阅读。** 先执行[项目依赖契约](module-contract.md)；本板块消费上游已检查产物，不替代角色、场景、音频、排版的专业检查。任何rejected、blocked或过期输入均禁止进入相关生产。

## Reproducible project contract

Keep one machine-readable authority for canvas/fps, fonts and hashes, type tokens, line limits, text, panels, media hashes, narration, timing and render settings. Use the project’s established schema and validators where available. Do not claim a universal schema that this package does not implement.

For a newly produced final video, lock vertical 9:16 at no less than 1080×1920 (or landscape 16:9 at no less than 1920×1080) before scenes and typography are built. Verify the actual exported MP4 dimensions and inspect scene detail, eyes/mouth edges and text at output size. A 720×1280 master simply enlarged during export may meet pixel dimensions but not the native-quality check. Preserve already published films; a future smaller size needs explicit user choice.

For an established vibe-marketing-b2b Remotion build, reuse its production-contract schema and shared preflight/post-render tools, read directly from the contract in renderer code, and obtain a new lock after changed text, audio, media or timing. Do not bypass these gates or falsely approve mouth/voice checks.

Standalone baseline checks must cover positive canvas/duration; unique panel/segment IDs; valid frame/sample ranges; all source files present; timeline gaps/overlaps intentionally defined; caption intervals within audio/video; exact font files; stable line layout; media aspect ratios; and explicit focus order for dense panels. Use existing tools or scoped project checks and document which were run. A manifest alone is not a validator.

For motion-comic shot timing, run `scripts/validate-shot-durations.mjs --timeline <actual timeline> --stage prepare` before rendering and rerun it with `--stage delivery` after review, against the same timeline consumed by the renderer. Every visible shot must be 2.5–5.0 seconds. Close-up and extreme-close-up shots target 2.5–3.5 seconds; an otherwise legal close-up above 3.5 seconds requires a recorded exception reason and `normalSpeedReview.status: passed` before delivery. Inspect the actual export around every cut for a jump-frame feeling and inspect close-ups for amplified mouth, blink, gaze or loop artifacts. Numeric validation does not prove either visual result.

## QA gates

1. Before batch production, inspect a representative proof showing dialogue, emphasis and a panel transition using real planned density. Obtain required approval; do not mistake topic approval for proof approval.
2. Inspect actual frames from every logical state, the first frame and the opening progression. A long hold needs meaningful foreground or information events, not zoom alone. When a mostly static character shot uses the [semantic animated-subheading attention relay](editing-motion.md#静态人物的小标题注意力接棒), inspect entrance, fully entered, stable hold, exit and every overlap boundary with faces, evidence and dialogue captions; review at normal speed and mobile size to confirm that it reduces visual stagnation rather than adding simultaneous reading load.
3. Review the complete exported video at normal speed for reading, spoken rhythm, scene continuity and cuts. Match actual spoken words and captions to the user text lock as well as the frozen master. A master can itself contain a rejected rewrite; internal consistency is not user approval. Record the reviewed file checksum, covered turns and unresolved differences. Do not claim listening when only source text or ASR was checked.
4. Run technical checks: expected canvas/fps/duration, audio present as requested, full decode, sync offsets, clipping/loudness and accidental single-frame flashes. Report actual values/tools where measured; do not invent universal thresholds.

   Audio/video `start_time=0` is container metadata, not proof that decoded speech aligns with the master. On actual encoded exports, compare audible waveform probes with their exact master sample/frame ranges (for example correlation at separated voiced passages and edited joins); record measured lag, tolerance and covered ranges. Do not label this as pronunciation or normal-speed listening approval. If encoding/muxing introduces latency, repair the affected export using the unchanged master and verify again; do not shift phoneme clocks, change tempo, alter the voice or hardcode a delay observed in another export. For an audio-only remux, also verify that the video elementary stream is unchanged. Candidate probes do not freeze an unreviewed master or authorize using rejected character assets.
5. Check sources/claims, student privacy, artwork rights, generated text remnants and required audience filters.
6. For a complete platform package, inspect each native cover separately. The standalone 9:16 cover matches the topic and approved opening policy; identical first-frame pixels are not required; the 4:3 cover is independently composed, not cropped/stretched. Confirm title/copy limits at publication time and tag count.

Follow the user's delivery policy and the mandatory [unified cover delivery contract](cover-delivery.md). Put completed, checked audience-facing outputs into the chosen final location promptly; do not invent a whole-film user-acceptance gate when the user chooses delivery followed by feedback. Record performed checks, limitations and user acceptance separately. Only directly usable latest outputs go into final delivery directories. Preserve editable sources, audio provenance, QA evidence and approved assets elsewhere. Follow host cleanup rules rather than destructively removing old work. State partial completion explicitly when a real dependency or required decision is still unresolved.

## 发音下游核对

有配音时须按[气口细则](speech-breath-design.md)使用segmented-v2计划/音频校验门禁，核对实际测量与听审证据；本Skill内置校验器而非仅链接外部能力。

有配音时必须读取[发音规范](pronunciation-standard.md)，检查项目台账P0/P1、实际合成输入与覆盖配置、最终WAV和导出音轨是否对应。用户指出错读即撤销相关音频/时序验收；正确字幕、SHA或解码不能证明发音正确。

有字幕时必须按[单行字幕细则](caption-segmentation.md)检查真实行框、单行宽度、逐cue声音映射与切换前后帧；不能仅检查最后一行不是单字就认为合格。

凡同一发言采用 3/4 A→正面 B 的镜头变化，必须在渲染前和导出后检查“切换双侧发言链”：A 与 B 都有音素时钟驱动的非 REST 发声帧、A 的结束样本准确等于实际字幕 cue 的结束样本、切换帧没有无声静态 A 与已起声 B 的错配。运行 `scripts/validate-speaking-cuts.mjs --timeline <实际时间线> --plan <镜头发言计划>`；检查失败或计划缺少 A 的 plate/五官层时，不能以“切点自然”或字幕连续判通过。再在正常速度实际导出中抽查切点前后至少 0.5 秒，确认没有跳帧感或口型断链。

字幕底板居中必须按[固定几何细则](caption-panel-geometry.md)查看实际导出与字面alpha、上下留白数据；容器/flex/line-height配置通过不代表视觉通过。范围仅为标题时长的QA不能被泛化为整帧字幕排版通过。

## 实际产物与合规结论

### 镜头帧身份与同步显示

分层人物合成须从同一权威帧记录取头身/五官、身体底图与镜头注册，保留全局帧号、镜头ID、源帧或明确的静帧/补帧映射。不能只凭各层帧数相等判同步。导出后核验真实解码帧，覆盖每镜首帧、切点前后与全片逐帧状态；身体所属镜头须和相应底图核对，不能将“同镜头相邻身体像素变化小”称为身体镜头身份匹配。工具应含故意错配的反例，证明失败会被检出，并记录实际覆盖范围。

交互预览还须避免相关图层独立加载造成旧身/新头混显：使用统一就绪屏障，或预合成后原子切换；Remotion适用时启用`pauseWhenLoading`。实际预览与编码文件分别验证，未重现的加载竞态只能记为风险机制，不能冒称已证明根因或已验收。帧身份、几何配准、自然衔接是三项独立结论，任一技术通过不能替代其余项。

技术检查可自动化：资源/字体文件与哈希、正数画布/fps/时长、合法frame/sample范围、音轨/完整解码、字幕区间和final目录清单；读取实际渲染日志/导出元数据核对配置是否生效。视觉和正常速度听审必须另记录文件SHA、覆盖范围、实际结论。没有工具听审则明确待检查，不将ASR/源文/配置通过写成试听通过。

角色contact缩略图不足以判定母版一致：按角色规范补同尺度脸部裁图及镜片/嘴角局部。用户指出错误即撤销对应结论，实际索引与manifest同步拒绝状态；验证器不得因文件/尺寸/SHA齐全把它改回通过。

交付前按需求表逐项核对“批准值→实际配置→真实产物→证据”。所有适用项须通过；不适用项须有范围依据，未检查项保持pending。仅代码或配置更改不等于成片已修正。只交付本次范围内已完成的文件，并如实说明剩余项。

## 规则台账与实际渲染链

按execution-contract.md建立规则台账。沿用现有Comic项目渲染器与生产门槛，在新建或本次明确修订的render命令前串联本Skill的validate-rule-execution.mjs --stage prepare；不能只在笔记里列命令而没有接入实际入口。导出及原有检查完成后运行--stage delivery。沿用已锁项目不擅自重写其批准合同，先核对当前范围并记录迁移。两个阶段分开，避免渲染前要求最终导出文件的循环依赖。

本板块的片内文字边界必须服从[视频安全区规范](text-safe-area.md)；旧局部坐标不能作为安全通过依据，验收包含底色、效果和动效最外缘。


## 全流程防遗漏交接

必须读取并执行[全流程执行与交付清单](complete-delivery-checklist.md)。按实际范围逐项核对策划承诺、实际消费者和真实导出；动态小标题/来源卡不能在配音或口型完成后被跳过。专业参数仍由原模块维护，不新增审批或扩大已批准范围。
