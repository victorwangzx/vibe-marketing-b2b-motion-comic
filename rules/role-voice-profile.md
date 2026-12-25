# 角色语音参数：由个人py消费角色卡

新配音执行[character-python-speech](character-python-speech.md)，配音QA取消，直接本人审核。角色卡JSON仍是voice、完整参考向量索引/SHA及实际输出语速目标的唯一权威，角色py绑定当前可用整段倍率，不在各项目重新猜参数。

`initialNativeSpeed`只是模型初始倍率，不能误当用户固定速度；同voice、同向量、同倍率也不保证不同文本局部节奏相同。py记录当前可用参数及原评价，新文本效果由本人审核，不能自行根据测量反复调速。

角色卡位于唯一role-voice-profile块；生成前由role_voice_profile.load_profile核其身份与现有基准依赖，实际向量需与卡SHA相同。character_speech_driver执行完整G2P输入、容量与原生解码参数准备；这些是生产输入，不是配音QA或声音已合格证明。

同角色连续录制使用同一整段倍率；整句重排保留原字句与影片顺序。禁止逐句调速和有声后期拉伸。实际声音只由本人审核，旧roleTempoAudit/实际语速检测不再是试听或冻结门槛。

新增角色仅在本人要求的出场场景需要时，从自己的已认可声音建立个人py；不把他人的参考索引/音色/倍率套过去。
