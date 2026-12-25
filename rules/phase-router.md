# 阶段路由

开始或恢复：读取工作区要求与项目记录，核对execution-state，读取当前阶段胶囊；新v5完整任务先完整读production-workflow.md。已读规则SHA未变不重复展开；仅按胶囊真实触发加载细则。

v5主链：planning → script → audio → scene → animation → video-delivery → copy-cover → delivery。制作顺序由production-workflow.md唯一维护；状态/推进脚本实际消费同一阶段表。schemaVersion1沿用旧链planning → scene → audio → animation → copy-cover → delivery，不追改已批准历史影片。

| 阶段 | 胶囊 | 当前工作 |
|---|---|---|
| planning | [planning](capsules/planning.md) | 新闻、角色、场景化故事、钩子 |
| script | [script](capsules/script.md) | 发言稿及配音/字幕双稿 |
| audio | [audio](capsules/audio.md) | 生成声音、实际时序 |
| scene | [scene](capsules/scene.md) | 现有set/prop、等轴测规划、Hero及镜头图 |
| animation | [animation](capsules/animation.md) | 根据声音与镜头图合成嘴眼、文字与视频 |
| video-delivery | [video-delivery](capsules/video-delivery.md) | 验收并实际提供视频 |
| copy-cover | [copy-cover](capsules/copy-cover.md) | 消费已交付视频，完成并提供发文及封面 |
| delivery | [delivery](capsules/delivery.md) | 整包对账、效率复盘，最后清理中间态和缓存 |
| repair | [repair](capsules/repair.md) | 定点返工后返回原阶段 |

制作要求、生产准备检查、作品验收分开。不要为省步骤删掉制作要求，也不要把制作方法变成QA临时提出的新要求。QA输出按qa-acceptance.md绑定真实产物/范围；失败返回相应制作步骤，未变资产保留有效。

完整视频以advance-execution-phase推进，状态记录实际产物、当前阶段/胶囊SHA、批准值、已读规则和计时/调用。单阶段任务不伪造上游完成。人工核验沿用用户授权；等待、真实执行阻碍和制作时间分别登记，不把没有记录的离线时间当计算工时。需要用户确认时只提示一次，并交出要确认的文件本身；同一文件不因目标续跑再追问。

## 当前阶段读取清单（v5.3）

使用`scripts/required_reads.py --state <状态.json> [--trigger rules/实际触发的文件.md]`返回当前阶段与明确触发规则中未读/变化的文件；读完后把真实readAt/SHA写回既有状态。清单不认证已阅读，更不递归展开所有历史依赖。首次完整项目仍读制作主线。`registry.when`以实际上下文判定条件规则：例如`context.exposesOccludedBackground:false`时不加载独立背景板分支；未知时保持保守适用，不能为减少读取把真实连续动作填false。已知失败直接处理其拥有模块，不重复全文重读或恢复已取消QA。

所有制作与返修在开始前读取[module-timing](module-timing.md)，从第一项动作起启用工作项计时；阶段窗口不替代模块、首次及返修计时。
