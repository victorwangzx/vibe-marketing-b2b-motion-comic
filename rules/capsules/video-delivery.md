# Video-delivery 阶段胶囊

先交付视频，再制作并交付发文和封面。整包目标保持active，直到copy-cover及最后delivery完成。

1. 消费完整视频，按qa-acceptance.md与render-verification.md验收真实成片。沿用已批准声音和完整范围；失败项返回相应制作环节，不新设制作方法。
2. 合格视频放入约定交付目录，向用户提供精确可用链接。不能把局部试片、静态图或“文件已存在”当作视频交付。
3. 保存实际交付记录JSON：video:{file,sha256}、deliveredAt、shareLink。video须与animation.videoMaster为同一实际视频；如交付时重新编码，先登记其真正的新视频及实际验收，不伪装同一SHA。
4. 登记videoDelivery产物，再进入copy-cover；该阶段消费刚交付的视频及实际首帧。

这里的交付记录证明文件和链接交接，不自行认证声音、人物或完整QA。用户已授权QA时不再索要一次整片人工批准。
