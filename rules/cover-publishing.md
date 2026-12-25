# 封面与发布内容

**封面设计、发布文字、平台整包与交付前必须阅读。** 强制依赖[台词/决策锁](decision-lock.md)、[文本与动态排版](text-typography.md)和[项目契约](module-contract.md)。完整平台整包还必须完整读取[封面交付合同](cover-delivery.md)，该合同是封面图像/比例/排版与交付位置的唯一权威，保持同步副本不另改一套默认。

封面应取已核对的角色身份、场景关系与事实；若呈现实际对话关系，沿用[场景连续性](scene-continuity.md)。仅制作封面不需额外做角色音素证明片。封面完成不自动授权将标题叠入片内。

发布文字遵守批准的标题、具体受众、事实/分析/虚构边界。整包包含可直接发布的标题、正文及恰好五个相关标签；不在受众文字里保留制作字段、提示词、版本或“选题/交付/素材”等内部标签。发布时核实目标平台当期标题/正文长度、标签数量、画幅/安全区与风险措辞，记录核验日期和来源；示例坐标或五标签默认不能冒充所有平台当期规则。实际平台限制冲突时按用户目标调整并说明，不伪造热门标签。

输出原生独立9:16及4:3封面、可发布文字（以用户实际范围为准），记录文件SHA及全尺寸、信息流和裁切检查。封面修改只使相应封面检查失效；不重开已批准声音、视频或另一封面。交付目录只保留最新可直接使用成品，Skill ZIP位于共享skill-packages。

## 文案交付的强制依赖

撰写、修改和交付发布文案前，必须完整阅读[xiaohongshu-taboo.md](xiaohongshu-taboo.md)的十条写作策略和适用平台规则。权威来源为[用户指定的基础营销文件](/Users/admin/.codex/skills/vibe-marketing-b2b/rules/xiaohongshu-taboo.md)，本目录携带相同发行快照以支持独立使用。维护时先更新权威来源再同步核对SHA，不另写第二套文案策略。非小红书内容采用适用策略，平台限制按真实目标核验。

生产配置分别记录`coverTitle`与`postTitle`，不得以同一`title`同时填充两处；另记录`titleRelationship`、`contrastMechanism`及其在视频/正文中的兑现位置。新闻封面标题是一句表达完整的短句，不是长句。句中带上来源专名和这条新闻的结论，用标题的说法，通常一两行能读完；不把专名和结论拆成几个词，也不写成一段说明。发布标题用白话写出下一步动作或要探讨的方向，通常15—20个可见字符，硬上限20个可见字符（标点和emoji均计数）。按上述依赖规则检查同主题不同表达、规范化后不同、关系互补、反差成立和正文兑现，并人工核对实际封面文字与实际发布文本。角度和信息层次可以反差，事实结论不得矛盾。保存十条策略自检、双标题比对、事实及平台检查。既有批准冲突按决策锁处理；未配对不声称整包通过。

## 一份发布内容与实际标题交接（v6.9）
适用平台列表不代表同时制作多个平台版本。新状态默认publishingScope.postCount:1；只有真实用户明确要求多平台/多份时才增加数量，并记录actor:user及原话。双标题仍是一份内容的封面标题与发文标题，双比例封面也不增加发文数量。

新copy-cover交接绑定`publishingPackage:{file,sha256}`，由`publishing-package.mjs <package.json>`核真实文件。package含scope.postCount、titlePlan绑定、posts绑定数组、covers数组（image/layout绑定和rowId）、titleSelection及editorialReview。layout实际消费者输出titleLines（或rows中同name的titleLines），不是人工另抄一份“最终标题”。

titleSelection记录basis/payoff/storyTitle；新闻再记录preferredAnchor或anchorExceptionReason，优先真实重要地名/专名，不能让次要故事切口替代新闻核心。故事名不自动当封面批准，只有真正的用户封面指定才记actor:user。editorialReview必须记录实际原尺寸/缩略与正文兑现的发现。检查器比对实际Markdown首标题、实际排字行、五标签、scope与文件数量；已有标题策略检查只是其中一环，不能代替语义判断。历史正式文件按工作区规则保留但退出当前package，不能把历史文件数量冒充本次当前发文数量。

新文案实际写入使用`node scripts/write-publishing-posts.mjs --draft <JSON> --out-dir <过程目录>`；draft含scope、titlePlan绑定与posts[{filename,body}]。写入前共享requirePostScope核对数量和真实多份授权，整批校验后才写文件，不能先生成两份再靠交付清单藏掉多余稿。标题由同一titlePlan写入正文首行；现有正式文件不静默覆盖。
