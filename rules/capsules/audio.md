# Audio阶段：调用角色py制作，本人审核

配音QA已按用户2026-12-03指令取消。执行本阶段必须读取[角色Python配音入口](../character-python-speech.md)，通过角色py制作，不再临时手写合成器或调用旧试听前QA门禁。

1. 消费本人已确认故事及已锁发言稿/配音稿/字幕稿；准备实际读法P0、完整气口与重音，不改既定台词。
2. 仅维护项目当前指针绑定的一份权威配音MD。运行角色py的describe/compile（或synthesize --script自动编译），自动生成JSON，核标注去向并绑定原角色卡、完整向量和整段统一倍率；同角色一次连续录制，真实容量不足时仅最少完整语义批次。
3. synthesize时，标点token的帧数已按设计毫秒写入解码。之后按完整句末、实际源样本恢复影片对白顺序，填充句整句删除。`calibrate-breaths`再插静音会被拒绝。必要的整句剪切属于制作，不把它叫成配音QA，不再检查/计算音量语速等质量指标再送听。
4. 用恢复后的对白顺序试听交本人，交出WAV文件本身，不只给路径。同一试听文件只提示一次；用户未回复不追问。保存本人反馈、精确WAV和SHA；本人认可后用user-reviewed-audio-v3交接。不伪称自动QA通过，不以未做技术QA阻挡本人审核。不得把事后插入的静音样本称作气口已执行。
5. 向后续视频制作交接本人认可的speechMaster及实际源时序；嘴眼/视频按同一声音消费。

读法与术语准备触发pronunciation-standard、voiceover-lexicon与kokoro-english-policy；气口制作触发speech-breath-design。旧规则中配音QA/试听前检测门槛不再执行，当前执行路由以character-python-speech为准。
