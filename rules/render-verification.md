# 渲染与验收

Motion Comic调用feature库后的影片检查优先消费本Skill的`feature-qa-policy.json`：每物理镜头随机1帧，只核嘴眼比例、倾角、偏移；不执行本通用模块中旧的逐帧、首中末联系表或全状态视觉闭环。源时序、编码、音轨同步和冻结音频来源仍保留其实际技术证据，不伪称新听审或全帧通过。其他类型交付物沿各自适用要求。

**试片、批量渲染、最终导出及交付前必须阅读。** 先执行[项目依赖契约](module-contract.md)；本板块消费上游已检查产物，不替代角色、场景、音频、排版的专业检查。任何rejected、blocked或过期输入均禁止进入相关生产。

## Reproducible project contract

Keep one machine-readable authority for canvas/fps, fonts and hashes, type tokens, line limits, text, panels, media hashes, narration, timing and render settings. Use the project’s established schema and validators where available. Do not claim a universal schema that this package does not implement.

For a newly produced final video, lock vertical 9:16 at no less than 1080×1920 (or landscape 16:9 at no less than 1920×1080) before scenes and typography are built. Verify the actual exported MP4 dimensions and inspect scene detail, eyes/mouth edges and text at output size. A 720×1280 master simply enlarged during export may meet pixel dimensions but not the native-quality check. Preserve already published films; a future smaller size needs explicit user choice.

For an established vibe-marketing-b2b Remotion build, reuse its production-contract schema and shared preflight/post-render tools, read directly from the contract in renderer code, and obtain a new lock after changed text, audio, media or timing. Do not bypass these gates or falsely approve mouth/voice checks.

Standalone baseline checks must cover positive canvas/duration; unique panel/segment IDs; valid frame/sample ranges; all source files present; timeline gaps/overlaps intentionally defined; caption intervals within audio/video; exact font files; stable line layout; media aspect ratios; and explicit focus order for dense panels. Use existing tools or scoped project checks and document which were run. A manifest alone is not a validator.

新生产须同时执行[逐镜头图合同](shot-images.md)：设计镜头、`scenes/S01T01.png`、真实生成记录与实际渲染时间线一一对应。`validate-shot-images.mjs`必须进入真实生产命令；文件存在或改名不代表独立镜头图，原生视觉与场次联系表仍须检查重复构图。

For motion-comic shot timing, run `scripts/validate-shot-durations.mjs --timeline <actual timeline> --stage prepare` before rendering and rerun it with `--stage delivery` after review, against the same timeline consumed by the renderer. Every visible shot must be 2.5–5.0 seconds. Close-up and extreme-close-up shots target 2.5–3.5 seconds; an otherwise legal close-up above 3.5 seconds requires a recorded exception reason and `normalSpeedReview.status: passed` before delivery. 核对实际切点时序；人物外观沿锁定1帧范围复核，不增加切点前后抽图。 Numeric validation does not prove either visual result.

## QA gates

1. Before batch production, inspect a representative proof showing dialogue, emphasis and a panel transition using real planned density. Obtain required approval; do not mistake topic approval for proof approval.
2. 按feature-qa-policy.json检查锁定的实际编码人物帧。 A long hold needs meaningful foreground or information events, not zoom alone. When a mostly static character shot uses the [semantic animated-subheading attention relay](editing-motion.md#静态人物的小标题注意力接棒), inspect entrance, fully entered, stable hold, exit and every overlap boundary with faces, evidence and dialogue captions; review at normal speed and mobile size to confirm that it reduces visual stagnation rather than adding simultaneous reading load.
3. Review the complete exported video visually for reading, scene continuity and cuts; listening follows the explicit project choice in audio-authority, not a default delivery gate. Match actual spoken words and captions to the user text lock as well as the frozen master. A master can itself contain a rejected rewrite; internal consistency is not user approval. Record the reviewed file checksum, covered turns and unresolved differences. Do not claim listening when only source text or ASR was checked.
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

分层人物合成须从同一权威帧记录取头身/五官、身体底图与镜头注册，保留全局帧号、镜头ID、源帧或明确的静帧/补帧映射。不能只凭各层帧数相等判同步。导出后核验真实解码帧，覆盖实际全局时钟、镜头身份及锁定人物抽样帧；身体所属镜头须和相应底图核对，不能将“同镜头相邻身体像素变化小”称为身体镜头身份匹配。工具应含故意错配的反例，证明失败会被检出，并记录实际覆盖范围。

交互预览还须避免相关图层独立加载造成旧身/新头混显：使用统一就绪屏障，或预合成后原子切换；Remotion适用时启用`pauseWhenLoading`。实际预览与编码文件分别验证，未重现的加载竞态只能记为风险机制，不能冒称已证明根因或已验收。帧身份、几何配准、自然衔接是三项独立结论，任一技术通过不能替代其余项。

技术检查可自动化：资源/字体文件与哈希、正数画布/fps/时长、合法frame/sample范围、音轨/完整解码、字幕区间和final目录清单；读取实际渲染日志/导出元数据核对配置是否生效。视觉与显式要求的听审分别记录文件SHA、覆盖范围、实际结论。未听时记录未执行，默认不因此停止其余制作，不将ASR/源文/配置通过写成试听通过。

人物原图测量与锁定编码帧按角色规范检查，不新增contact或重复局部审图。用户指出错误即撤销对应结论，实际索引与manifest同步拒绝状态；验证器不得因文件/尺寸/SHA齐全把它改回通过。

交付前按需求表逐项核对“批准值→实际配置→真实产物→证据”。所有适用项须通过；不适用项须有范围依据，未检查项保持pending。仅代码或配置更改不等于成片已修正。只交付本次范围内已完成的文件，并如实说明剩余项。

## 规则台账与实际渲染链

按execution-contract.md建立规则台账。沿用现有Comic项目渲染器与生产门槛，在新建或本次明确修订的render命令前串联本Skill的validate-rule-execution.mjs --stage prepare；不能只在笔记里列命令而没有接入实际入口。导出及原有检查完成后运行--stage delivery。沿用已锁项目不擅自重写其批准合同，先核对当前范围并记录迁移。两个阶段分开，避免渲染前要求最终导出文件的循环依赖。

本板块的片内文字边界必须服从[视频安全区规范](text-safe-area.md)；旧局部坐标不能作为安全通过依据，验收包含底色、效果和动效最外缘。


## 全流程防遗漏交接

必须读取并执行[全流程执行与交付清单](complete-delivery-checklist.md)。按实际范围逐项核对策划承诺、实际消费者和真实导出；动态小标题/来源卡不能在配音或口型完成后被跳过。专业参数仍由原模块维护，不新增审批或扩大已批准范围。


## 返修后的证据范围与停机条件

- 每次用户纠错先撤销受影响的结论，按原始未改图→源标注→真实消费者→编码帧追查。逐角色、逐视角及每组A/B分别核对；早段正确不能证明后半段正确。既有源笔画、实际画布、独立解剖门禁见facial-library-usage，不重复维护另一套阈值。
- 返修后活动台账须引用当前实际输入/导出/封面与SHA；被拒绝输出仅作撤回历史，不能继续担任当前passed证据。字体记录须来自真实文件和渲染消费，不能用“fontSynthesis:none”证明本体不是半粗字体。
- QA结论分为计算/消费一致、静态视觉、正常速度声画、用户认可四项，逐项记录真实文件SHA和覆盖范围。不得把零配准残差、全帧状态匹配或ASR当作自然性/试听通过；失败反例只证明实际被拦的项目。
- 先检查当前工具是否能完成正常速度声画审看；能力缺失时继续有依据的独立制作，真实剩余项保留pending。没有新证据、缺陷或生产工作时不反复导出、补写同类QA或重复索要已给批准；依宿主目标状态规则处理阻塞，不自设整片用户审批，也不能把未执行改成已通过。

## 定点补片结束边界（v5.0.6）

FFmpeg叠加已渲染补片时，按权威源帧区间使用半开时间enable，并在该范围内保持补片末帧（`eof_action=repeat:repeatlast=1`）；不得用EOF透传露回已废弃的底片，也不得无界重复跨入下一镜。实际消费者使用`bounded_patch_overlay.filters`。用户指出末帧缺陷时，只增加该明确目标帧的核验，核对真实导出与对应补片末帧，不把静态样张修好写成导出已修好；常规成片抽样仍遵守每镜1帧。

## Motion Comic 强制渲染前/后门禁（v10.6.0）

新合成与返修成片在调用`production_preflight`/Remotion渲染之前，必须先对项目根目录实际执行：

1. `python scripts/motion_comic_qa_suite.py sync-hashes --project <项目>`
2. `python scripts/motion_comic_qa_suite.py sync-speakers --project <项目>`（写入`source/film-payload.json`的`frameSpeakers`）
3. `python scripts/motion_comic_qa_suite.py preflight --project <项目>`（失败不得启动渲染）

渲染器须消费`frameSpeakers`：跨话轮L-cut镜头上，非当前音频说话人强制`REST`闭嘴。缺字段或`Film.tsx`未读取该字段时，`preflight`拒绝。

最终导出后立即执行`audit-export`生成全镜+L-cut闭嘴验收板，并按[qa-acceptance](qa-acceptance.md)在板上完成外观核对；配置通过或过程目录预览不代替导出验收。

## 统一生产入口与本地复核代理（v5.3）

新渲染/最终合成使用`scripts/production_preflight.py --manifest <生产.json> --report <执行.json>`。manifest绑定projectRoot、ruleLedger、shotManifest、timeline、facialContract、dialoguePlan、dialogueScope、frozenAudioReview、exposesOccludedBackground、hasCaptions、captionCheckCommand与参数数组renderCommand；独立包使用相对runtime，本地可提供localRuntime。按真实范围先检查规则/源镜头/时长/冻结嘴眼/原生时钟/字幕，再执行命令；任一失败不执行下一条。不要把最终检查补在渲染之后、删除scope或使用shell绕过；输入前检不等于作品QA。

轻量复核使用`scripts/local_review_proxy.py --source <成片> --output <本地代理.mp4> --ffmpeg <已批准程序> --ffprobe <已批准程序>`；保持实际帧率与帧数、记录父影片SHA，默认去除音轨、最长宽540px，不上传。它仅辅助本地构图/节奏查看；原尺寸嘴眼抽样、文字/保护区和原成片音轨同步照常检查，不能用代理认证细节或声称听过。外部听审/相应上传遵守audio-authority的持续拒绝，不因代理变小就恢复上传。

## 场景补片蒙版的颜色投影（v6.3.5）

完整不透明场景的定点补片，不能让8bit预乘RGBA的alpha在振铃重采样中先被裁到255、再反除，造成蒙版边缘肤色变亮。可使用共享`scene_patch_matte.py`对不透明场景RGB与输出蒙版分别处理，保持同一原生坐标矩阵及已核对alpha；此方法不是透明角色元件再制，不接收透明cel作为不透明场景。实际生产manifest设置`usesSceneRepairMatte:true`并绑定`matteInvariantReport`，消费者核对已执行的恒色/alpha不变/透明cel拒绝证据及工具SHA。恒色测试不能替代最终编码抽样。

透明元件本身不能使用不透明场景投影器。默认注册`layer`已接入`rgba_sampling.py`的浮点预乘采样：完整同一矩阵处理各通道，先按未裁alpha反除颜色，再裁最终alpha，避免8bit中间alpha饱和引发细亮边。原源PNG不改、状态不重新居中。`_layer_legacy_for_regression`仅用于失败反例，不得进入生产。若只修颜色精度，可将已核对的原生输出alpha保持字节相同，并在真实消费者记录与核对；最终实际锁定帧仍必查。

## 当前制作/检查输入统一（v6.9）
新executionPolicyVersion:2项目的production_preflight必须绑定`executionInputs:{file,sha256}`；缺项在启动昂贵命令前拒绝。统一输入JSON用projectRoot（相对该JSON）、assets及runtimes：assets绑定filmPayload、renderEntry、captionManifest、captionTimeline的file/SHA；runtimes逐项声明实际已装python绝对路径与本检查所需modules。不是安装清单，不自动安装。

`production_inputs.py`核对真实渲染入口导入当前payload、命令使用该入口、payload逐cue的ink/panel路径与当前排字manifest一致、显示时间线与独立Markdown一致，并用所选解释器做必要模块探测。制作/检查从同一manifest解析素材根，不自行硬编码captions-v1/v2或另猜Python。环境变量COMIC_FILM_PAYLOAD、COMIC_CAPTION_MANIFEST、COMIC_CAPTION_TIMELINE供既有消费者接入；忽略变量的旧脚本须改为显式参数，不把传参当实际消费。

编码字幕检查使用`scripts/verify_encoded_captions.py --inputs <同一JSON> --video <实际视频> --ffmpeg <已装CLI> --report <项目QA.json>`。它从manifest原生ink、实际panel范围和字色比较字形，并拒绝错误字幕反例；适用范围是本流程深色单行字幕/半透明底板，非任意字幕OCR。颜色误差不能自行升级成脸部几何判定，也不能将底板外衣服算成字幕。结果仅证明实际消费，不证明稿件编辑正确或人物自然。

旧已批准项目不追改；新项目策略从init状态读取，不能通过漏写渲染manifest标记降级。纯mux命令显式operation:mux，仍核同一制作输入及既有实际音轨流程。

新的production_preflight调用默认策略2，已有项目也不能靠旧state漏标绕过；消费当前输入成功后记录requiredFeatureAcceptanceVersion:2，实际animation/copy-cover交接消费同一要求。未变已批准影片不调用新生产、不追溯撤销验收。

### 当前计划指针同步（v10.6.8）
QA套件sync-hashes先解析notes/current-production.json中的productionPlan文件与SHA；指针过期即在写入前拒绝，不再把source/production-plan.json历史输入覆盖当前布局锁。制作与Skill脚本对frontal-neutral的原图观察分支保持一致，不能以虚构侧向绕过消费者差异。
