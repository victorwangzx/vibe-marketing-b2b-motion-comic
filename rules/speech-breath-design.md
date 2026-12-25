# Speech Breath Design

配音由角色py执行，审核由本人承担，入口见[character-python-speech](character-python-speech.md)。本模块仅维护制作输入和必要剪辑，不恢复旧配音QA门槛。

Use before estimating narration timing, synthesizing any speaker, or designing speaking-mouth footage. Applies to a single narrator and multi-speaker dialogue alike; copy-only work does not need audio artifacts.

## 现场感与制作气口分开记录

角色对白须先读[natural-dialogue-template.md](natural-dialogue-template.md)：把求证、续说、纠正、收束、接话和自然换气的意图交接到本合同；音高、力度与语速共同实现语势，不靠统一插静音。真人录音的低能量区间不是吸气证据，现场停顿分布也不自动覆盖本合同的制作默认。

## Design before synthesis

Keep approved display text unchanged. A separate synthesis form may use approved pronunciation handling; breath annotations are metadata and are never spoken or shown to the audience.

Write `source/audio/breath-plan.json` with `schemaVersion: 1` and a `turns` array. Each uninterrupted speaker passage records `id`, `role`, `voice`, `displayText`, `voiceoverText`, `emphasisPlan`, `breathGroups`, `protectedTerms`, `boundaries` and `handoff`. Optional `voiceBindings` maps speaker IDs to the already approved voices. A voice change needs its recorded approval. Concatenated group text must equal `voiceoverText`.

Before assigning breath groups, complete the turn's `emphasisPlan` according to `voiceover-lexicon.md`: `coreMessage`, `communicativeIntent`, exact non-overlapping `primaryStress`, `secondaryStress`, `deemphasized`, `deliveryNotes`, and `auditionStatus`. Every stress phrase must occur intact in `voiceoverText`; no phrase may be both primary and secondary. A protected term cannot be split to create emphasis. The plan expresses semantic hierarchy, while this file remains authoritative for silence and boundary timing.

Do not encode stress by automatically adding commas, dashes, spaces, extra TTS requests, or longer pauses. Realize prominence primarily through the selected voice's natural pitch contour, duration, energy and contrast. A written plan, punctuation change or waveform amplitude alone is not proof: when listening is explicitly required, review contextual speech at normal speed and record actual findings; otherwise record listening as not performed.

## Quantified timing profile: segmented-v2

New or revised narration must use `schemaVersion: 1` and `timingProfile: "segmented-v2"` in the breath plan. These are project production defaults, not a claim of universally optimal human speech. The production initializer binds `audio.breathDesign.timingProfile` to this profile; a standalone build must pass `--profile segmented-v2` to both validator gates. Existing untouched historical plans remain interpretable by the legacy validator path; do not use that compatibility path for new/revised narration.

Each group records exact text and intent. Each boundary records zero-based exclusive `afterChar`, `punctuation`, `type`, `intent`, `targetMs`, `minMs`, `maxMs` and `mouthBehavior`. Use the following strictly separated tiers; ranges must not be broadened into a neighboring tier:

| Kind | Marks/context | type | Target | Accepted measured range |
|---|---|---|---:|---:|
| 语义轻顿 | Unpunctuated planned phrase-group boundary | `semantic` | **40ms** | **30–50ms** |
| 列举短顿 | 顿号 `、` | `enumeration` | **80ms** | **70–90ms** |
| 承接短顿 | 逗号 `，` / `,` | `connect` | **160ms** | **140–180ms** |
| 解释停顿 | 冒号 `：` / `:` | `explain` | **240ms** | **220–260ms** |
| 分句停顿 | 分号 `；` / `;` | `clause` | **320ms** | **300–340ms** |
| 句末长顿 | `。？！` / `.?!` | `sentence` | **400ms** | **370–430ms** |

The target is the intended duration; the range is measurement/production tolerance, not six interchangeable creative options. Sentence-end 400±30ms remains unchanged. No standard zero-gap enumeration, shared comma/colon class or overlapping interval remains in this profile. Purposeful exceptional hesitation requires `cadenceApproval` containing real user approval evidence (nonempty evidence text, not `true`) and explicit intent; do not silently use `rhetorical` to evade these tiers. User approval is only needed for that actual exceptional cadence, not every ordinary punctuation mark.

For unpunctuated grouping, put `punctuation: ""` at the join between two `breathGroups`; `afterChar` is the original-text position. Do not insert spaces, bars or extra commas into the approved visible text or assume TTS parses them. Example: `人工智能｜走进｜真实课堂。` has semantic boundaries after characters 4 and 6, each 40ms, then the sentence boundary after character 11 at 400ms. Protect `人工智能`, `走进` and `真实课堂`; `人工智能走｜进真实课堂` is invalid even if its silence meets a numeric tier.

“Handoff” describes the next speaker/listening action, not another pause tier: record `nextRole` and intent, count the already planned terminal pause once including both files’ edge silence, and do not add an extra turn gap. Total pause is measured from completed final voiced sound to the next voiced onset; do not count a quiet consonant or closure as an arbitrary editable gap. For final end-of-film silence, retain the planned terminal interval in the master.

Protect complete words and grammatical groups from breaks. Conversational lists, short transitions and questions need their own intent; do not mechanically force every comma to the same length. Keep speaker identity and words stable while planning rhythm.

Treat short replies and discourse markers followed by a comma, such as “对，先做……”, as explicit production intentions. Record the connective pause and submit the complete recording directly for the user to hear; do not run a separate audio QA gate. If the engine joins them, repair only confirmed silence without changing voiced samples, or re-synthesize the whole turn before freezing the master. Check the resulting mouth closure and next onset in the final speaking shot.

For new initial speech, synthesize one continuous recording per speaker as specified below; original dialogue turns remain editing units. A breath group, comma, camera cut or subtitle cue never creates a separate TTS request. Retain raw files and compare wording, pronunciation, voice and speed before deciding to regenerate.

## 生成前与本人反馈返修的固定执行入口

每次新配音或返修，先读取项目内已通过的方法与已拒绝路线，再选择操作类型。已验证的方法须记录适用引擎/声音、问题类型、实际输入、原WAV及SHA、实际参考向量及SHA、处理步骤、正常速度听审结论与用户证据；私人录音、项目索引和固定字时码留在项目，不复制为通用默认。相同条件优先复用已通过的方法；不能恢复已失败的短片段方案后让用户重听一轮。新情境仍须实际验证，不把一次整段通过解释为所有语音或所有气口数值通过。

### A. 生成或完整发言重读

生成前按角色py落实设计字段和实际输入；完成后直接本人审核，不做配音QA。音频生成流程包含模型合成、对已确认静音的时长整理和实际WAV验收；Kokoro没有原生毫秒参数，不构成跳过逗号规则或建议换工具的理由。现有可用Kokoro声音应优先保留，缺的是本地执行链就修本地执行链。模型普通调用只传文字、voice和speed，targetMs由后处理读取；breathGroups、重音计划与实际表演分别核对。不得把计划写了160ms、原始模型输出了声音、或仅计划校验通过，称为该气口已经执行。

1. 生成前落实已授权的可配音表达、逐词读法、完整词保护、语义分组、重音、语势与接话；计划字段不代表引擎已经实现。检查前次所有反馈，不能修新问题时退回旧纠正。
2. 新建配音按下方“同角色集中配音”组织连续录制；已限定范围的返修保持原范围。短句/半句已出现音色、杂音或承接失败时，直接扩大到完整发言，不再靠多次碎片生成拼接。重读固定原已接受发言实际消费的参考向量，而不仅是相同voice名称；直接交本人审核新完整WAV。
3. 使用工作区现有Kokoro入口时，新建/修订返修计划显式声明`audioOperation.mode: reread-complete-turn`，并在`audioOperation.baselines`记录`file/sha256/voice/voiceReferenceIndex/voiceReferenceSha256`，以`voiceReferenceIndices`绑定实际消费索引。新生成可声明`generate-complete-turn`。工具在加载模型前核对原文件，并核对实际加载参考；新音频元数据记录实际参考及一次完整请求。历史未改计划兼容，不把缺记录的历史音频伪称已锁参考。
4. 完成后直接交本人听完整发言；本人认可精确WAV后记录SHA，再更新字幕和口型。执行者不做配音QA，目标值或生成成功不代表本人认可。

### B. 只调整已确认的静音时长

这是原WAV的样本编辑，不是重配音。计划明确`audioOperation.mode: silence-only`；此模式禁止模型推理、短回应重生成、变速、增益、淡化和更换参考。合成入口必须在模型推理前拦截，不能把“只改静音”送入TTS。`--normalize-only`允许读取逐轮原WAV路径与SHA已锁定的基线进行后处理，不允许为找停顿重新生成前文。该模式的baselines必须逐轮记录id/file/sha256。

1. 锁定原完整WAV及SHA；确认真正的字尾结束、后词起声与独立非语音区间。没有安全静音时返回A，不按音量、原生token、ASR词时码猜切，也不把短回应拆成另一个生成请求。
2. 仅在经过边界审查的区间内增减静音；记录源/输出样本坐标、保留区间和实际输出WAV。逗号目标160ms、允许140–180ms，其他档位沿本文件原表。数字静音长度、模型标点时长、边界余量与真正的声学停顿分别记录，不能把“140ms零样本+两侧各10ms余量”直接宣称为实测160ms。
3. 制作时保留原源SHA、实际编辑区间和未改样本来源；不触发配音QA或语速/音量检测，不用重新生成的前文冒充原前文。
4. 制作后直接交本人审核完整上下文，不自行听审或按技术数值认定声音通过。

工作区工具为`tools/video-generation/audio_operation_guard.py`与`verify_pcm_pause_edit.py`；独立Comic包使用`runtime/video-generation/`下同名文件，各Skill的`scripts/`也携带只读QA/操作守卫快照。独立环境须使用已有且包含NumPy、SoundFile的Python；缺少依赖时遵循安装授权，不自动安装。其他合成工具须在自身入口显式调用操作守卫，安装Skill不等于已为任意引擎自动接线。静音编辑验收命令：

```sh
<现有音频Python> <工具目录>/verify_pcm_pause_edit.py --contract <项目>/source/audio/pause-edit-contract.json --report <项目>/qa/audio/pause-edit-check.json
```

编辑合同包含`mode: silence-only`、`synthesisRequestCount: 0`、`source/output`路径及两者SHA、`edits`。每项edit记录`turnId/afterChar/type/targetMs/minMs/maxMs`、`sourceStartSample/sourceEndSample`、`outputStartSample/outputEndSample`、经过审查的`verifiedOutputPauseSamples`，以及`boundaryEvidence`的`status: verified-nonspeech`、真实审查人/方法和源SHA。审查不能只填amplitude-only、native-token-only或asr-only。工具只验证已声明的证据与样本，不会发现音素边界或替代听审；不得伪填审查字段通关。

### 逗号规则必须成为修正版输出门禁

默认`auditionPurpose: calibrated-dialogue`：本次完整发言中所有计划气口都必须有实际输出样本区间和相符的时长。逗号160ms、允许140–180ms不变。`audio_calibration_gate.py`在完整试听WAV写出前逐项对照计划与实测记录，拦截缺失气口、超限、宣称毫秒数与样本数不符、超出实际音频范围及未解决警告。找不到安全静音时，必须写出calibration_failed及具体缺项，不得只记warning后continue并交出“修正版”。原始可用WAV保留不动，先补齐本地校准；不能通过换引擎、重新拆片或给文件改名绕过。

仅在明确需要检查读音/表演而非交付气口修复时，才可显式使用`auditionPurpose: pronunciation-diagnostic`。未校准诊断声音只进`qa/audio/diagnostics/`，状态为uncalibrated_pronunciation_diagnostic，不进入修正版试听目录、不用于正片、不以pending说明代替执行规则。两种用途不能混淆，也不向用户新增常规操作审批。

该门禁检查的是实际提交样本区间与全覆盖，不会自动证明区间是真正的声学字界；仍需前述源边界证据、保留样本核对及正常速度听审。机器失败就回到尚未执行的本地步骤，不把“未执行”解释成“工具不可用”。

### 成功方法与失败实验的交接

已接受的整段重读方法固化为上述A流程；它验证的是先设计、固定实际参考、整段一次生成后得到可用声音，不证明固定毫秒值已经全部测准。失败的短句拼接、拉长模型标点/blank、在弱音中猜切及用拼接目标冒充实测等，不能作为新默认。一次受限实验授权仅允许该次测试；失败后记录拒绝并停用，不得在生成或QA模块里继续自动重试。写入Skill的必须是成功方法和已证实的拦截条件，而不是尚未通过的实验参数。

## 错断句、杂音和音色变化的修复顺序

气口设计先于音频生成。先确定完整词、语义分组、重音与语势承接，再送入已批准声音。语义轻顿保持前后连贯；不能把它替换成逗号长顿或每处吸气。诸如“哪节课｜连起来”“这节课｜做什么”的边界不能移到“节｜课”，也不能把整个半句错误地合成一个词。显示原文不因这些标注改变。

用户指出断句、异常发音、卡顿或语调错误时，先保留问题音频和已批准选择，回到生成前的分组/完整词保护/重音计划；修改受影响连续发言的合成设计后，优先整段重读。不要把错误字尾切开、把词中弱音当静音，或在已读错的位置插一段零样本，来宣称语势已经修好。单句/半句重生成若造成音色或承接差异，应停止碎片拼接，扩大到同一完整发言。只有可证实的独立静音时长问题，才按本文件原有“只调整已确认静音”路径处理。

Kokoro等引擎中，同一voice名称未必保证同一实际参考向量；短文本可能按音素长度选择不同的voice-pack条目。使用已有工具核对并记录原已接受声音实际消费的参考及SHA、voice、speed与模型版本；重生成时沿用原参考。工具不暴露该层信息时如实记录，不声称已经锁定。参考向量一致仍不能代替完整发言音色与语势听审，也不授权换模型、换声音或安装组件。

不要用逗号、额外空格、强制blank/token时长或内部采样控制替代未经验证的语义韵律实现；生成的“空白token”不一定是无声样本。插入固定零样本只改变间隔，不会自动修复中文抑扬、轻重、词尾与下句承接。停止在失败输出上层层修补，回到已批准词句和声音生成新的完整发言候选。

原生音素时长、字幕偏移和识别词时码各有用途：字幕回调的帧偏移不能直接当原始WAV剪切坐标；TTS预测时长、识别词级估计也不等于已核实的声学字界。低音量/零振幅不证明一个汉字结束，清辅音和闭塞可能很弱，连读也可能没有可编辑静音。不能证实字尾与下字起声时，保留原样并重生成或听审，不以阈值猜切点。

新候选直接交本人审核；本人接受后冻结实际完整WAV/SHA，再更新相关字幕、口型与组装。某次完整重读获认可，只证明那份音频的认可范围；不能据此填“全部40ms数值通过”、默认所有声音都可靠，或把波形/像素检查称为正常速度听审。不得复制项目专用参考索引、词时码或固定嘴形曝光到其他角色。

## Measure and listen before freezing

Use native phoneme timing or a validated aligner to locate punctuation; verify actual quiet intervals in the waveform. Scan for unexplained pauses inside protected words and unpunctuated groups. Alignment and waveform measurements are evidence, not listening approval.

Adjust only confirmed silence. Log before/after duration, exact sample ranges, timeline/frame positions and retained-sample provenance. Preserve quiet consonants and intentional breathing; uncertainty is a listening or re-synthesis task. Do not globally remove silence, time-stretch words, truncate phonemes or repair awkward pronunciation by cutting quiet regions. Re-synthesize the whole affected speaker turn if the engine mispronounces or restarts it.

Listening follows the explicit project requirements in audio-authority. Automated pause, waveform and timing checks remain required; record their actual scope and never present them as human listening.

完整试听经确认后，才可冻结母带并进入说话口型制作。

Keep `qa/audio/breath-review.json` with `status`, `planSha256`, `masterSha256`, `sampleRate`, `normalSpeedListeningPassed`, `reviewer`, `voicedSamplesUnchanged`, `silenceOnlyEdits`, `unresolvedUnexpectedPauses` and measured `boundaries`. Every boundary has `turnId`, `afterChar`, `actualMs`, `outputStartSample`, `outputEndSample` and `normalSpeedPass`. The measured sample interval must agree with the reported milliseconds.

An audition remains `audition_pending_review` until accepted. A frozen master requires passing listening, exact hashes, reviewed measured boundaries and no unresolved unexpected pauses. These statuses must never be promoted merely because the audio decodes or has the requested duration.

## Audio and speaking-mouth relationship

All speaking-mouth inputs derive from the same frozen lossless master. Record source checksum, exact sample in/out, speaker, voiced onset/end, silent intervals and subsequent re-entry. A pause needs a resting mouth; the next articulation begins at the actual next voiced onset. Cut only at completed semantic phrases or verified pauses, never inside a protected word or consonant closure.

If breath timing changes after mouth footage exists, freeze a new audio version and regenerate affected speaking intervals. Do not slide or change audio beneath an old speaking mouth. Off-screen visuals can be retimed to the updated master. Apply a renderer's stricter paired silent-frame repair rules where available; never change voiced samples.

## Machine gate

Before synthesis:

```bash
node scripts/validate-dialogue-breath.mjs --profile segmented-v2 --plan /absolute/source/audio/breath-plan.json
```

Before final rendering or speaking-mouth generation:

```bash
node scripts/validate-dialogue-breath.mjs --profile segmented-v2 --plan /absolute/source/audio/breath-plan.json --review /absolute/qa/audio/breath-review.json --master /absolute/assets/audio/dialogue-master.wav
```

Companion production-contract projects set `audio.breathDesignRequired: true`, `audio.breathDesign.timingProfile: "segmented-v2"`, and provide `audio.breathDesign.plan` and `.review` in the production contract. The final production preflight validates them against `audio.narrationFile`. Historical contracts without this new flag remain historical; revised narration must adopt it. Normal-speed mouth review remains an independent requirement.

## Gate limits and evidence

The validator checks profile, punctuation-to-tier assignment, target/range separation, complete punctuation and semantic-group boundaries, protected-word splits, actualMs/sample-interval consistency, source hashes and recorded listening status. It does not independently discover or listen to silence in a WAV. Production must first measure native phoneme/validated alignment plus waveform intervals and record real listening; hand-entered invented actualMs is not evidence. Short semantic “气口” here means an articulatory micro-pause, not an instruction to inhale at every group.

This reference and its self-contained validator are maintained by vibe-marketing-b2b; standalone motion-comic carries identical snapshots. Update and verify both together rather than adding a second timing table to its audio module.

## 已验证的字尾怪声返修分流（2026-11-09）

用户报告标题字尾拖音、怪声或二次发声时，先区分“有声字尾异常”“独立停顿杂音”“下句起声异常”。定位不明时问具体听感，不能连续提交只改静音的候选。有声缺陷一旦确认，在实际计划/编辑合同记录`repairDiagnosis.defectClass: voiced-tail-artifact`；禁止以`silence-only`作为该缺陷的修复。该字段须从用户缺陷记录传入消费者，不能为通关删除或改类。

已验证的处理路线：保持已批准词语、显示标点、voice、speed及实际参考向量，重读受影响的完整连续发言。若嵌套标题引号/强感叹参与异常，可在独立的合成控制层去除引号音素、将强感叹改为普通句末控制；保存原/实际音素及映射，机器核对词语音素没有改变。不得擅改观众文字或实际词语，也不把这项定点修复推广为所有感叹号都需去除。受影响重读使用原生预测时长和一次完整解码，不继续沿用已失败的声学填充或标点/blank拉长。

先检查完整字尾自然结束及下一起声，再只对已核实的独立非语音区插入指定长度的PCM零样本。用户要求整段纯静音时，合同启用`requireFullPauseDigitalSilence: true`，检查整个`verifiedOutputPauseSamples`均为零；只验替换内段、两侧保留模型尾料不够。未被编辑的语音样本须逐样本相同。纯静音长度通过不等于有声字尾已修复。

`audio_operation_guard.require_repair_route`接入合成/静音整理入口及`verify_pcm_pause_edit.verify`，拦截已声明的有声缺陷走静音编辑；检查器不会自行听出缺陷，必须如实传递诊断。重读后的静音后处理另列为`pause-duration-only`操作，关联重读来源，不得把它冒称有声缺陷的修复步骤。保存用户对精确新WAV/SHA的听审证据后才接回全片；局部开篇通过不自动批准重新组装后的完整母带。项目专用字词、参考索引、时间码及音频不得复制为通用默认。


## 同角色集中配音与完整气口呈现（2026-12-01）

适用于新建外部配音／旁白，不因用户分享Grok经验而切换已批准引擎或声线。默认把同一角色在全片中的台词按原相对顺序集中为一份连续录制文本；录制单位与最终对白话轮分开。短问句、字幕条、镜头、逗号或气口不得自动成为独立合成请求。该方法用于降低短文本导致的节奏漂移风险，不保证任何引擎必然等速；实际输出仍按角色基准逐轮、逐语义组检查。

录制文本中不读角色名、轮次标签或气口符号。影片对白不得靠重复正片台词或引导词凑长度。若同角色连续文本过短导致语速漂移，可按本人明确要求在权威MD中增加`填充句：是`的完整无关句，仅进入连续录制；合成后整句删除，不得留在filmOrder／字幕／成片。每个话轮保留原ID、完整文字、角色身份、重音和全部气口，记录其在角色母轨内的字符映射；生成后用真实源样本与音素映射建立拆分位置，按原对白顺序还原。仅在实际确认的非语音边界剪切，记录母轨SHA、采样范围、边界证据及保留PCM；不得用字数比例、模型token或ASR估计冒充安全切点，不拉伸有声样本，也不插入静音样本去凑气口毫秒。各轮独立试听文件可以由同一角色母轨拆出，不意味着逐轮重新生成。语义ˑ只保留分组，不插零样本。

优先一个角色一次生成。确实超过所选引擎上下文／时长限制时，先测实际原生容量，再按完整语义和角色原相对顺序分成最少批次；短回应保留足够上下文，不能借长度限制恢复每轮各自合成。一个角色的声线／参考向量保持不变，保留各话轮表演意图。已经有口型且用户限定局部返修、已冻结未改音频以及只改静音的任务继续遵守原范围，不为本规则重录整角色。H3原生声音仍按既定音频权威工作，本节不授权切换至外部母带。

实际入口：`speaker_recording_plan.py --dialogue <已锁全文JSON> --out <新录制文本JSON>`只生成角色合并文本和sourceSegments，不生成声音。完成合并后重新准备真实P0、气口、参考与语速计划，不能沿用逐轮旧SHA、音素或检查。初次合成计划写`recordingPolicyVersion:1`、`recordingMode:speaker-continuous-v1`，保留`dialogueTurns`原顺序，实际`turns`为连续录制批次并绑定`sourceSegments`。`audio_operation_guard`在模型加载前拒绝缺映射、漏轮、改词及无原生容量证据的碎片请求；Kokoro入口还以实际G2P复核超限理由。生成结果是角色源母轨，不能当作按角色排列的成片对白直接normalize；先完成实际声学边界核验及源时序拆回。气口留在这次录音里。角色py的`calibrate-breaths`和静音校准组装入口直接拒绝，不再整理标点档毫秒。然后冻结与口型。其他引擎须接入同等检查，不宣称Skill安装即可自动控制任意服务。

### 配音稿必须显式呈现全部气口

下表只为本文件上方已有segmented-v2数值规定提供可读符号，不另立停顿标准。稿件给出图例，并将每轮的全部标点气口及无标点语义轻顿逐一标在朗读设计行；不能只标句号。保留干净朗读文字和字幕文字，符号仅为元数据，不送TTS。

| 符号 | 气口 | 目标 | 原有容差 |
|---|---|---|---|
| ˑ | 无标点语义轻顿 | 40ms | 30—50ms |
| ／ | 顿号列举 | 80ms | 70—90ms |
| ｜ | 逗号承接 | 160ms | 140—180ms |
| ‖ | 冒号解释 | 240ms | 220—260ms |
| ┆ | 分号分句 | 320ms | 300—340ms |
| ■ | 句末／让话 | 400ms | 370—430ms |

语义气口按机构名称中的紧密搭配、词组与自然表达来设计，不按字数平均切。附属关系、完整词和不可分的专名先判明，再选切点；不能把“附属”从其修饰的中学校名上机械拆开。用户指定的本片学校名称切点留在项目，不作为所有学校通用模板。语义轻顿不必加逗号，也不要求每处吸气。每个符号须映射到原始文字的afterChar、type、targetMs/minMs/maxMs与意图；用`scripts/breath_notation.py`从实际边界表渲染，不另抄一份停顿表。计划启用`breathNotationRequired:true`并逐录制批次写`breathNotation`，实际合成操作守卫核对符号与边界逐项一致；原有segmented-v2校验器继续核对数值和词组保护。标点和无标点边界一起校验。句末与后续让话只计一次，集中录制的批次顺序不改变最终对白接话停顿。

### P0目标须与实际G2P消费一致（2026-12-01修正）

词典表写对不等于引擎实际分词后读对。新Kokoro生成在decoder前以`kokoro_effective_reading.require_effective_readings`核对实际完整G2P流和已人工审阅的逐字P0：计划启用`effectiveReadingReviewRequired:true`，每录制批次的`reviewedSurfaceReading`绑定原文SHA与P0 spans的surfacePinyin。读音词条若未被实际词界消费，先按句义修正真正分词单元的项目词典，或明确需要保护的完整语法词组；不得把所有读音覆盖词暗中注册成高频词，不能只把当前错误G2P抄作expectedPhonemes。新初次生成默认启用实际读法检查；其他前端须提供等价目标映射，不能伪称已接线。检查通过只证明目标音素与消费一致，仍非听审或声音自然度结论。

## 完整句录制重排边界

用户要求通过完整新录建立可复用模式时，不拼接不同take的合适话轮。需要改变录制次序时，只能移动以句号、问号或叹号结束的完整原句；句内逗号、分号、语义气口、低能量点不构成可重排的句子边界。不增加引导语或重复句当声学填充。计划保留originalDialogueTurns与sentenceReordering.units的原字符区间、录制/影片顺序；实际speaker_recording_plan合成前拦截句内起止、漏字、重复或绕过顺序。音频剪回仍须核对每个完整句的实际结束和下一句起声，不能把模型token时码、低音量或全部样本保留当作边界已正确。试听只提供恢复影片顺序后的版本，录制原序仅作源文件。
