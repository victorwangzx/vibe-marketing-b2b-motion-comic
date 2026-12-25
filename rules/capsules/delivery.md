# Delivery 阶段胶囊

v5本胶囊负责已交付视频及发文/封面的整包对账和效率复盘；完整视频验收与首次交付已在video-delivery完成。不因此重复导出未改变的影片。旧schemaVersion1保留原最终导出路径。

## 导出前

- 完整视频状态必须表明`copy-cover`已在video-delivery之后完成（旧schema1为animation之后）；核对最终封面PNG、发布Markdown及其绑定的试片/第一帧SHA。纯视频且用户明确不需要发布文案或封面的任务，可在项目范围记录中标为不适用，但不能静默跳过。
- 从`execution-state.json`读取批准设计SHA、冻结WAV、实际时间线、受影响镜头和待检查项；上游SHA不匹配时只阻断真实依赖部分。
- 运行已有文本锁、字幕、镜头长度、闪屏、Remotion和导出检查。脚本通过只证明其检查范围。
- final/只能包含最新、可直接发布或打开的观众成品；设计稿、源码、QA、联系表、过程帧和包不进入final。

## 调用feature库后的影片QA

统一消费`feature-qa-policy.json`：每物理镜头仅随机抽1帧，持久锁定后不反复重抽，只复核嘴眼缩放比例、倾角和位置偏移。不再执行旧逐帧审图、每镜首中末三帧、逻辑状态穷举或逐镜18态检查，也不为补旧C0/C1标志恢复这些步骤。源时序逐帧数据属于制作输入，不等于逐帧图像验收。制作前仍核原图锚点、冻结元件库和统一配准参数；声音已认可时复用实际认可并核对导出同步，不虚构新听审。封面等其他交付物保留其各自验收范围。

## 完整范围

- 对照用户请求核对视频、视频第一帧/封面、小红书编者按与5个标签、头条文章及头条封面等实际适用交付物。
- 发布文案和封面必须检查平台当前限制；视频必须探测真实编码、尺寸、帧率、时长和音轨。
- 缺少必需视觉或听审时标记pending，不冒称通过。已完成文件可按用户交付策略先交，不新增无必要批准。
- 实际交付及适用QA完成后，按`goal-efficiency.md`生成`notes/efficiency-report.md`，在聊天链接报告并概括瓶颈与优化建议。效率报告写完后执行下面的中间态清理。清理回执写好之前，不把完整视频目标标记为complete。

## 触发后深读

- 导出、正常速度审看和证据格式：`render-verification.md`。
- 全流程范围对账：`complete-delivery-checklist.md`。
- 目标状态、阶段计时和效率报告：`goal-efficiency.md`。
- 文字安全区或note版权位置：`text-safe-area.md`。
- 返修传播：切换`repair`阶段，不在delivery中加载全部生产规则。

## 复盘资产梳理

按module-timing.md的资产梳理条款盘点可复用资产及工具，验证后归入工作区assets/tools既有权威位置。复盘核对原位置、权威位置、权限/依赖、引用更新及实际消费证据；未完成项如实列明，不将表格存在当归档完成。不修改冻结库。

## 最后一步：清理中间态和缓存

效率报告落盘、`final/` 已放进当前观众成品之后，运行：

```sh
node scripts/cleanup-project-intermediates.mjs --project <项目>
```

脚本把下列内容移入可恢复的废纸篓，并写出 `notes/cleanup-receipt.json`。回执 `status` 为 `complete` 才算这一步完成。

移走：

- `.cache`
- `renders/state-render-*`、`renders/remotion-bundle-*`、`renders/remotion-public`
- `renders/proof-*` 和 `renders/*.silent.mp4`
- 整个 `qa/`
- `assets/registered/` 里 `source/film-payload.json` 与 `scripts/Film.tsx` 都不再引用的注册目录

留下：`final/`、有声母版、`source/`、`notes/`、`scripts/`、`video-design/`、`infographics/`、ImageGen 场景图、封面原图、配音、字体，以及成片仍引用的注册图层。没有成片引用表时，注册目录整组留下。已交付的旧项目不因本步追改。
