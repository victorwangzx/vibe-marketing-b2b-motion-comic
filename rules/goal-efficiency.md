# 目标、阶段计时与效率复盘

本规则只适用于`workflowMode: full-video`的完整视频任务。单阶段封面、文案、音频、场景或返修任务不自动创建“完整视频交付”目标。

## 启动目标

Skill确定为完整视频任务后，在生产动作前：

1. 调用目标读取工具检查当前目标。
2. 没有未完成目标时，调用目标创建工具；不设置token预算。目标写为：`按照Motion Comic Skill的步骤，完成【当前主题】的视频、发布文案及封面；完成后统计各阶段用时，识别本次低效率环节，并提出可执行的Skill优化方案。`
3. 已有相同目标时续接，不重复创建。存在不相关的未完成目标时不得覆盖；如实说明目标创建冲突，但继续完成不依赖目标状态的安全工作。
4. 将目标工具返回的状态或标识记录进`notes/execution-state.json`的`goal`字段。脚本不能冒充已经调用目标工具。

目标完成条件同时包括：视频、发布文案、封面实际交付；适用QA完成；阶段效率报告生成；没有必需的未解决缺陷。需要用户或人工QA核验时标记“需要人工辅助”，列出文件和待核验项，不称执行受阻，也不把目标标为完成。只有执行者遇到真实技术或权限困境时才称执行受阻。目标真实完成后调用目标更新工具标为complete，并报告工具返回的最终用量。

## 阶段计时

`execution-state.json`是阶段时间的权威台账。v5主链为planning→script→audio→scene→animation→video-delivery→copy-cover→delivery；旧schema1保持原链。完整视频初始化时开始planning计时；`advance-execution-phase.mjs`在切换阶段时自动结算当前阶段并开始下一阶段。

每阶段记录：

- `startedAt`、`completedAt`；
- `wallSeconds`：阶段开始到结束的总时间；
- `pausedSeconds`：明确登记的等待时间；
- `activeSeconds = wallSeconds - pausedSeconds`；
- 开始/结束时的调用与输入计量，用于计算该阶段增量；
- 进入repair的次数及repair活动时间。

等待用户确认、人工QA、外部服务或明确执行阻碍时，运行`record-execution-pause.mjs`登记pause；恢复工作时登记resume。等待必须分为`user-confirmation`、`human-qa`、`external-service`、`execution-blocked`或`other`。人工核验属于等待/辅助，不计作执行失败。未登记的离线时间仍会进入wallSeconds，因此阶段结束前必须核对暂停记录。

需要用户确认时只提示一次（2026-12-10）。提示必须带上要确认的文件本身，不能只给路径。同一确认、同一文件，不因目标续跑、阶段空转或后续回合再追问。确认项或文件变了，才重新提示一次。用户未回复期间保持已登记的等待，不把沉默当成催促信号，也不为了显得还在推进而重复同一句确认请求。

## 完工效率报告

进入delivery并完成实际交付与QA后，运行：

```bash
node <当前Skill>/scripts/report-efficiency.mjs --state <项目>/notes/execution-state.json --output <项目>/notes/efficiency-report.md
```

报告必须列出每阶段活动、等待和总用时，以及ImageGen调用、同类重试、规则输入量等可取得的阶段增量。分析时：

- 活动时间长、调用或同类重试多，才列为执行效率候选瓶颈；
- 等待用户确认或人工QA单独呈现，不能冒充执行效率低；
- 没有阶段证据时写“无法判断”，不得凭印象编造；
- 每条优化建议必须对应本次可观察证据，说明应修改的规则、脚本、模板或前检，以及预期减少的返工类型；
- 项目复盘（包含计时、效率、返修原因和优化分析）统一位于`notes/`；`qa/`仅存对实际文件是否合乎要求的审核与检查证据，`final/`仅存当前观众成品。聊天中给出报告链接与一段结论摘要。


## 工作项计时（2026-11-24，生产入口执行）

新项目初始化自动启用workItemTiming。阶段计时仅作日历跨度对账，不作为初稿、修改或净执行耗时。每个工作项开始前执行start，初稿标initial；每次修改独立ID、kind=revision并写reason。调研、阅读、编写、生成等待、测量、排查、QA、打包、通用流程维护也分别归属。不要只记录渲染子进程。

```
node scripts/work-item-clock.mjs start --state <state.json> --id <唯一工作项> --kind initial
node scripts/work-item-clock.mjs pause --state <state.json> --id <工作项> --reason human-qa
node scripts/work-item-clock.mjs resume --state <state.json> --id <工作项>
node scripts/work-item-clock.mjs stop --state <state.json> --id <工作项> --output <实际文件,实际文件> --result <结果>
node scripts/work-item-clock.mjs report --state <state.json> --out <项目>/notes/<新复盘.md>
```

初稿和每轮修改须列执行分钟、等待分钟、修改原因、产出及实际SHA；轮次不可混作一次初稿。并行须显式共用parallel-group，项目耗时取活动区间并集；各项工作量可分别列，不能重复累计成项目耗时。暂停、恢复和停止均保留追加事件。不在运行后用文件mtime反推精确执行时长。

实际phase交接消费者已接入validateClock：缺台账、未关闭工作项、产出未绑定计时或SHA不符，均阻止交接；不能只在报告中提醒。report-efficiency对新项目先调用此门槛并输出工作项报告，旧项目的原始阶段时钟仅作历史记录。未来复盘禁止用“未独立计时”等占位说明代替统计，也不能用“未知/待统计”改写后绕过。遗漏须立即用真实调用起止/事件日志补证并明确测量范围；无法补证的历史数据如实披露证据限制，不编造数字、不将该旧缺陷追溯伪造成合格计时。后续任务不得再沿用旧记录缺陷。

## 模块复盘补充（强制）

按[module-timing](module-timing.md)从开始留证；完整视频报告必须纳入工作项模块表、首次/返修、并行对象及去重项目耗时。阶段窗口只作辅助核对，不能替代模块净用时。

复盘同时按module-timing.md完成“资产梳理”：实际归档可复用资产/工具，核对权威位置、引用和消费证据，报告列出完成及待处理项；盘点归档按维护工作项计时。

报告消费者`report-efficiency.mjs`和`work-item-clock.mjs report`实际拒绝向notes目录之外写入复盘；不能只改示例而仍把qa作为输出默认。
