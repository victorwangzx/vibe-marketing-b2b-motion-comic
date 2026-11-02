# 配音与音频

**合成、试听、剪音频或创建口型时序前必须阅读。** 强制依赖[台词与内容锁](decision-lock.md)、[发音规范](pronunciation-standard.md)和[项目契约](module-contract.md)。Kokoro的全部英文必须按发音板块强制依赖的[kokoro英文规则](kokoro-english-policy.md)转为中文释义，品牌/缩写/字母教学无例外，实际请求无英文字母。只使用实际批准的声音、读音与工具；不给未确认参数伪造批准。

## 独立发行入口

独立安装使用 `runtime/run_audio.py`、`runtime/video-generation/` 与独立运行指南；以下“本工作区”路径仅描述作者既有环境，不是安装依赖。

## 环境入口

先发现并核验工作区已有语音包装器及其虚拟环境，不因默认Python缺包报告缺失。本工作区Kokoro权威入口为`runtime/video-generation/kokoro_segments_offline.sh`及其拥有的环境；通过该入口做非修改性检查后再合成。安装仍遵守宿主许可，不擅自换声音/供应商。

## Audio authority

发音的上下文判断、AI/缩写与多音词目标、配音文字/覆盖元数据、项目发音台账均由[发音规范](pronunciation-standard.md)唯一维护。P0先确定读法和实际输入；本板块随后负责上下文试听并回填P1，完整发言听审通过后才冻结WAV。未决项可做受控短试听，不能先正式整句批量合成再补读法决定。

有任何配音时，**必须完整读取**[语义气口与分层停顿](speech-breath-design.md)，不再以“联合基础营销Skill才适用”为条件。它唯一维护气口类型、互不重叠的时长、短句语义边界、完整词保护、测量/听审及机器门禁。本Skill自带该参考与校验器，无需另装基础Skill。

先确定发音P0和精确中文配音形式，再制定气口计划；按一个连续发言单元合成，不按气口拆请求。冻结前必须执行本地`validate-dialogue-breath.mjs --profile segmented-v2`的计划与音频检查两道门禁，实际测量与正常速度试听不能被脚本替代。无标点分组使用元数据，不为气口静默改变字幕标点或插入TTS可能误解的空格。

Listen to the complete audition at normal speed for omissions, pronunciation, timbre consistency, odd pauses, list rhythm and handoffs. Measure the actual audio, then freeze a lossless master with checksum. Do not time-stretch speech to hit an untested runtime or edit consonants as silence. An automated decode/ASR pass is not listening approval. If listening cannot be performed by the agent’s tools, request review and leave status pending.

正常速度听审还须核对[story-design的角色台词口语化合同](story-design.md#角色台词口语化合同)：连读相邻turn，确认角色声音下仍像真实回应，而不是几段各自完整的演讲。如果问题来自句式、角色用词或逻辑堆叠，退回台词设计和文字锁处理；不得用换声音、加停顿、加语气词或变速掩盖。

Bind panel reveals and captions to measured segments of this master. After a master changes, invalidate dependent timing and any speaking-mouth footage. Offscreen comic poses eliminate lip-animation production, not the need for natural voice performance.


## 输出和下游约束

消费发音板块的项目台账并回填试听证据；输出每角色声音绑定、连续发言单元的确切输入、真实试听状态、冻结WAV路径/SHA/采样率/样本数、段落时码、音素及插入停顿映射。冻结音频是场景切点、字幕、嘴型和剪辑共同的时钟。缺少真实音素数据时不能用字数、音量或随机开合冒充。

BGM/SFX须记录来源与使用权、起止、增益及对白时的处理，按实际导出测量并正常速度听清对白，不编造统一响度阈值。更换WAV、裁剪、插入气口或变速都须更新音频哈希，令相关时序/嘴型/试听结论失效；未改变的场景空间和封面不自动重做。

只有资产库或设计任务时，本板块可暂不执行；记录不适用的范围，不能因此把尚未完成的真实口播证明写成已通过。

## 合成前执行门禁（本工作区）

新建或修订音频计划必须启用`pronunciationReviewRequired:true`并绑定`pronunciationReview`。现有本地`tools/video-generation/kokoro_breath_master.py`在调用synthesize前执行`pronunciation_preflight.py`；按连续发言核对实际文字SHA、逐字覆盖的目标拼音/语境理由、真实审查状态和未解决问题。未审、漏字、文字变更后旧审查、任何未解决的用户错读反馈均须阻止模型合成。不得为通关批量预填reviewed或删除真实反馈。

本地路径以工作区为根；向新用户分发时须配置等价工具入口并实际接线，Skill ZIP不包含个人工作区工具。仅有本MD或启用字段不能声称其他环境已强制拦截。该工具只检查流程/覆盖/一致性，不证明目标读法正确，也不替代实际G2P核对和正常速度听审。
