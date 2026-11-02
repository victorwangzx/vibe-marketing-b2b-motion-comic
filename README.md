# Motion Comic Studio

Current version: **v3.9.0** · Skill: `vibe-marketing-b2b-motion-comic`

用语义气口设计、Kokoro本地配音和可复用角色口型库制作动态漫画。包含独立规则、音频工具、嘴眼工具、检查脚本、Remotion起步工程与四个日漫角色，无需安装基础Vibe Marketing Skill。

## 安装与开始

从本仓库Release下载 `vibe-marketing-b2b-motion-comic_v3.9.0_release.zip`，解压到客户端技能目录。仓库根目录也可直接作为技能目录。先读 [独立运行指南](references/standalone.md)，执行 `python3 runtime/doctor.py` 检查环境；再让助手读取SKILL.md，按实际任务读取规则。依赖不会自动安装，模型、字体和第三方运行时须自行准备。

## 成片示例

小红书号：`doremi_grocery`；抖音号：`VictorWangWZX`。Victor说明近期作品均使用Comic Skill制作，可在对应平台搜索账号查看。这里提供账号入口，不冒充已验证的具体作品链接。

## 方法与成本

先按语义设计气口和连续发言，再用原生音素时钟驱动角色口型，反复使用既有嘴眼元件。配音和合成可本地运行，减少持续购买逐镜头视频生成服务的需要。作者在已有设备与资产条件下主要承担Codex基础费用；用户实际成本取决于图像生成额度、硬件和第三方许可。

## 角色与许可

Victor角色参考作者本人照片生成，郭老师、李校长、陈经理为虚构角色。公开角色允许免费商用，禁止违法使用和恶意抹黑Victor形象。详见 [角色许可](assets/characters/CHARACTER-LICENSE.md)。Skill代码与规则适用MIT；角色资产单独适用上述许可，不属于无条件MIT资产。不含原始真人照片、第三方研究资料、字体或模型。

## 使用边界

这是需要助手组织执行、资产准备及真实审看的制作工作流。环境检查和脚本自测不能证明新镜头C1、发音或正常速度听审通过。examples/remotion初始工程仅为三秒无声底色，作为技术起点；不是已完成的动态漫画。图像生成、模型准备及镜头注册仍需用户环境能力。

## 维护

本发行包从权威规则/共享工具和角色目录生成，来源与实际文件哈希见distribution-manifest.json。版本统一为v3.9.0，延续本地版本序列。更新时重新生成快照，避免手工维护重复源码。

作者：Victor · 工具支持：Codex
