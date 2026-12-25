# QA：验收实际作品

QA消费制作要求及真实产物，判断是否达到预定效果。制作方法由[production-workflow.md](production-workflow.md)和专业制作模块维护，不在验收时另起一套做法。

| 验收对象 | 验收重点 |
|---|---|
| 策划/发言稿 | 新闻核心和限定准确；角色职责、目的、行动与回应成立；开篇钩子能在故事中兑现；不把原创新情境伪装成新闻现场 |
| 配音 | 不执行QA；调用角色py完成制作与整句剪辑，直接交本人审核，按精确文件保留认可范围 |
| 字幕稿 | 保留已定正文，显示/配音差异按已锁版本，归属与时序一致 |
| 等轴测房间/镜头图 | 按本人最新标准只核相机→人物连线后方景物在原set是否存在；不因景别或细节偏好反复生成。生产输入按原设定组织，Comic新画面不用头部特写 |
| 嘴眼与片段 | 原五官清除干净，替换后尺寸/位置/倾角、凝视、开闭及边缘自然；实际声音与口型时序匹配，眨眼过渡自然；原图内部造型差异本身不是失败 |
| 完整视频 | 完整故事、实际角色/对白归属、阅读时间、切点、文字/图层、声画对应及编码可用性；联系表、数值检查各证明其覆盖范围，不冒充完整自然性或听审 |
| 发文/封面 | 与已交付视频兑现同一承诺，事实与建议分清；标题/标签/风险措辞、独立画幅、全尺寸/缩略可读、不遮挡主体；封面无未要求的署名 |

验收记录绑定实际产物和检查范围，写具体发现、合格/失败及真实未完成项。技术检查、视觉检查和声音内容判断分开说明，不堆叠同类报告或把检查文件数量当质量。

失败应明确“哪个可见/可听缺陷、影响哪个镜头/轮次、返回哪一步”，然后按既定制作要求返工。输入检查失败先修输入，不伪称作品失败。已通过且未变的资产保留有效；只有实际依赖变化使对应验收失效。

已接受冻结母带按既有音素、实际导出反查、lag/漂移及独立视觉时序验收，不要求执行模型直接接收音频，不虚构新听审。配音质量由本人审核，执行character-python-speech；QA不另做语速、音量、读音或听感检查。用户已将后续验收委托QA时直接执行，失败返工，不再逐项等待人工批准。

## 调用feature库后的影片QA

按[feature-qa-policy.json](feature-qa-policy.json)，每物理镜头均匀随机选1帧，锁定帧号后只提取该帧；复核嘴眼缩放比例、倾角、位置偏移。由实际注册/消费矩阵给出参数，由该实际编码帧佐证外观位置，不把单帧估算写成独立精确反解。不执行逐帧检查或逐镜18态检查；生产期仍核对原图锚点、冻结库和配准参数。旧全帧闭环不再适用，不能为获得旧C0/C1标志恢复高成本步骤。其余上游声音、文本和交付要求保持各自真实证据范围。

### 全镜导出验收板（v10.6.0，用户2026-12-09）

只抽查首镜或中段任意一帧不算成片QA通过。正式导出MP4后必须运行：

```sh
python scripts/motion_comic_qa_suite.py audit-export --project <项目> --mp4 <实际成片.mp4> --out <项目>/qa/export-audit-sheet.png
```

该命令从**实际导出文件**抽取：每个物理镜头的说话中点脸部裁剪，以及每个L-cut跨话轮段的闭嘴中点脸部裁剪，拼成一张验收板。人工或QA须在该板上核对：嘴眼方向/比例、胡须层数、鼻眉完整、非说话人闭嘴。缺验收板或只看过程预览图，不得宣称影片QA通过。

### 交付硬门（独立于制作锚点）

成片交付前必须运行：

```sh
python scripts/motion_comic_qa_suite.py accept-delivery --project <项目> --mp4 <实际成片.mp4>
```

该门禁只测量：实际MP4帧、镜头底图像素、角色母版 `face-proportions.json`、以及 `film-payload` 列出的可见嘴眼图层 PNG。**禁止**读取 `notes/registration`、`targetMouthCorners`、`targetEyeReferences`、`featureSelection`、`anatomyReview` 制作锚点；用制作数据当验收标准会把错误锚点自我放行。`acceptance-report.json` 的 `passed` 必须为 true，并绑定到 `execution-state` / video-delivery 收据的 `deliveryAcceptance`，否则不得交付。

声画门禁另核：`film-payload.json`须含与`durationInFrames`等长的`frameSpeakers`；`Film.tsx`（或等价渲染器）仅在`frameSpeakers[f]===speaker`时驱动口型。渲染前`sync-speakers`与`preflight`缺一不可。

故事本人确认及后续QA代审的授权范围统一执行[capsules/planning.md](capsules/planning.md#故事确认与下游门禁2026-11-26用户重申)；本文件的QA自主验收不授予故事审批权。

## 脸部外观与技术一致性分责（v6.9）
新项目executionPolicyVersion:2在animation交接前绑定`featureVisualReview:{file,sha256}`、`featureSamplePlan:{file,sha256}`和实际已装的`validationPython`。真实handoff调用`feature_visual_review.py`，只消费原锁定每物理镜头的1帧；同帧可以放大脸部，不能重抽、补首中末或恢复18态。

验收记录包含video、samplePlan绑定和rows；逐镜记录shotId/frame、originalImage/encodedImage及其FaceBox/FaceCrop的文件SHA，reviewType:original-and-encoded-face、reviewer和observations.scale/angle/offset各自status/findings。`technicalOnly:false`只表示另有实际外观审阅，不能自动填。实际查看未改原图与编码同帧脸部，判断尺寸、倾角、位置，发现越脸或比例异常即拒绝。原图内部画法差异本身不是失败。

消费者仅解码同一锁定帧集，核对已有PNG确实来自该视频、局部裁图确实来自绑定原图/帧、录像与当前videoMaster及项目抽样计划相同，并自动读取项目已拒用SHA。技术源态匹配不能替代这些视觉发现；脚本能核证据与声明边界，不能证明审阅者已看或判断正确。无实看结论不能写passed，不增加外部听审或用户审批。

## 用户纠错后的真实停用消费（v6.10.3）
用户指出眼睛匹配或发音错误后，将相关原图观测guide/完整音轨的实际SHA记入项目rejected-artifacts；原正式文件与历史冻结证据保留，但不得继续生产。注册入口同时消费原观测guide的拒用状态，不能只查场景/配置；音轨冻结入口须查项目后续拒用登记，不能由旧技术passed重新放行。重测源原图点，不用“同名锚点数值自洽”代替语义正确；拼音/G2P正确不证明已发出的声音正确。此规则不增加库源图传输、18态或统一外部听审。
