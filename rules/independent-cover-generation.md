# 独立封面原画请求

仅在独立封面缺少合适原生画幅场景、需要新生图时使用。封面比例、排版及交付仍由`cover-delivery.md`拥有；本模块只处理生图入口，不放宽实际图片QA或动画/发布门槛。

- 先写可编辑封面规划和配对标题。请求使用`kind:independent-cover`、`assetId:COVER-PORTRAIT|COVER-LANDSCAPE`、独立`assets/covers/*.png`路径；不设置正片`shotId/sceneImage`，不增加正片镜头。
- `coverPlan`以file/SHA绑定JSON计划；计划绑定可编辑规划、标题计划、配色权威、完整SWIFT七项、原生画布、相同的实际prompt及出镜名册。声明`independentNativeComposition:true`、`textPolicy:no-baked-text`、`characterDeviceClearanceRequired:true`，不得复用完成的另一画幅封面裁切/拉伸。
- Hero确立后只上传实际已审核Hero和环境规划两张原图。绑定既有`spatialMasters`、`characterMasterBindings`及该Hero的静态身份比较记录；原角色母版仅本地核对，不新增角色、代理、半身照或远端五官库。
- 执行原统一入口`compile-generation-request.mjs --input <request> --output <compiled>`。它分派到`cover-generation-request.mjs`，检查角色/母版/审核哈希、两张实际上传图、画幅、独立输出、无修图和失败熔断。没有完整影片兑现核对时，计划状态只可为`candidate`；编译不代表最终封面通过。
- 实际ImageGen消费编译后的prompt及两张图。完整新图落盘后，登记实际源请求、prompt/图像SHA、原生尺寸、输入字节与调用用时。按原画身份、空间、手臂/设备关系、图像质量及封面缩略合同逐项看图，再本地排文字。封面不做口型动画，不要求C1；它也不能给正片C1或整体交付放行。
- 技术回归运行`self-test-cover-generation.mjs --input <真实请求> --workdir <项目QA> --report <QA.json>`，至少拒绝正片别名、错误画幅、额外角色参考、缺Hero、修图模式、未核对先称final及同类二次失败。旧正片生图入口仍执行原门槛。

## v5原生交接（v5.3）

新v5请求可直接绑定`firstFrameBank`与`productionPlan`，不再为封面制造旧式spatialMasters或改写既有review。编译器从真实首帧bank取production.heroShotId，消费同一designLock、世界、环境原图/审查与角色权威；Hero内实际可见身份才可用于封面。错图/错锁、未审环境/首帧、角色越界或额外参考仍拒绝。旧spatialMasters入口保留兼容；两种入口都只检查真实输入，完整原画/缩略/排字QA另做。
