# 独立嘴眼库使用规范

元件准备、角色能力前检、逐镜头配准或嘴眼合成前，必须完整读取本文件，并按实际角色/视角读取当前库manifest、几何数据及原母版比例记录。角色身份与资产质量仍由character-design、character-viseme-eyeline-standard维护；本文件拥有库接口、数据消费及统一配准方法。

## 1. 必须实际读取的输入

- 角色卡、批准母版原图及SHA；当前有效库目录与视角/左右朝向，不能仅按文件日期选择。
- 库manifest与六态mouth/三态eyes PNG的实际SHA、原生画布；被拒绝/过期的状态不得静默沿用。
- `mouth/geometry.json`：REST与其余五态的嘴角、宽度、相对REST比例、倾角、中心开口高度、固定锚点与已烘焙位移。若项目用等价schema，应逐项映射并记录实际消费端。
- 角色权威目录的母版比例记录（本工作区为`measurements/face-proportions.json`）：原图坐标、原图尺寸/哈希、标注图、同截面脸宽、闭口嘴宽、鼻底、下巴、局部坐标轴及标注不确定性。
- 当前镜头的原图、实际场景尺寸、同名解剖标尺、遮挡与裸脸清除范围；配准坐标必须来自未改的镜头原图。

不得用整张透明画布宽度、含胡须alpha外接框宽度或自动暗像素极值代替嘴角距/眼角定位。自动提议须在真实原图标注上复核，避免把睫毛、眼皮折线或胡须当作解剖端点。缺数据先补齐或标待测，不编造精度。

## 2. 母版比例的用途与边界

母版的脸宽截面必须具体：例如穿过闭口嘴角中点、平行于母版眼位基线的可见脸宽；两端取脸部轮廓，排除耳朵、头发和背景。场景使用同一视角、同一截面、同名端点。鼻底到嘴、嘴到下巴沿头部局部竖轴测量，不能把画布纵坐标差直接当作头部倾斜后的解剖距离。

记录嘴宽/脸宽、鼻底到嘴/脸宽、嘴到下巴/脸宽，以及嘴到下巴/(鼻底到下巴)。这些是二维视图比例；不得跨front/3/4套用、随意镜像或当作三维转头参数。小母版只能提供近似比例；保留标注误差，数字小数位不是测量精度。比值可用于判别嘴过大、过低、下巴关系异常；不能仅凭两点残差为零宣布自然贴合。

## 3. 口型：先配准REST，再共用一个变换

嘴角L、R均指图像左、右；x向右、y向下。源REST为L₀、R₀，场景闭口为L₁、R₁：

- `s = |R₁-L₁| / |R₀-L₀|`
- `θ = atan2(R₁-L₁) - atan2(R₀-L₀)`
- `A = s × [[cosθ,-sinθ],[sinθ,cosθ]]`
- `t = L₁ - A×L₀`，源任一点的场景位置为`A×p+t`。

REST、MBP、AH、EE、O、U的整张PNG全部读取同一个A/t和同一个固定rig。嘴唇/口腔及关联胡须默认同一PNG，一次整体变换。按音素时序只换状态，不分别缩放胡须、不给每态重新匹配目标嘴宽、不按各态alpha包围框重新居中。

若`geometry.json`声明偏移已烘焙，`midpointOffsetFromRestPixels`只作观测/QA，禁止再次累加。若旧库明确使用外置校正表，须按原批准方式仅施加一次；将其统一烘焙后再使用本接口，不能同时消费两套偏移。

其他状态的场景嘴宽为`同一s × 本态原生嘴角距`，场景开口高同理。不能把每态都拉成闭口长度。画布左上角定位由同一矩阵计算，不能把“嘴角中点”误当成PNG左上角。

REST配准后，在原图上核对鼻底、唇缝、下唇阴影、下巴和脸宽比例。角度/身份/遮挡不适配时退回对应上游，不能靠非等比拉伸或逐态漂移强行凑合。

## 4. 眼睛：以OPEN为基准，整对配准

眼睛与嘴分别登记各自的矩阵；同一眼对中的近眼、远眼不可各自缩放、平移或升降。先在OPEN源PNG及未改场景中标同名眼角/固定眼位参照，计算整对眼形的共同变换，再将该变换原样用于OPEN/HALF/CLOSED。眼部画布大小以实文件为准，不套用嘴形尺寸。

已有眼形库若有共同锚点/配准，必须实际读取；否则先标注源OPEN的解剖参照并写入镜头registration，禁止使用画布中心/alpha中心作解剖点。source到canonical的整对校平与canonical到scene的旋转须方向明确、只消费一次；不能额外叠加旧源倾角补偿。

眼镜、眉毛等固定前景保留/遮罩，不混入变换眼形；逐态检查镜片内闭合、眼角、瞳孔与近远眼透视。眨眼只换状态，按角色表演规范控制节奏；不通过透明alpha混合制造双瞳/淡眼线。

## 5. 镜头交接与实际消费

每镜保存`registration.json`或等价机器配置：源角色/视角、母版/库/geometry及PNG SHA、实际画布、REST目标嘴角、单一mouth矩阵、OPEN源与目标眼参照、单一eyes矩阵、清除范围/固定前景、变换顺序和单次偏移说明。母版图保持不变，裸脸为逐镜头复制制作版。

预览、证明片与最终渲染必须读取同一registration，不把配准值另抄到组件默认参数。实际消费的PNG或几何注册值变化时，须撤销并重新检查依赖它们的注册/C1；只新增未被旧镜头消费的测量注释，不自动撤销旧影像认可。角色全局微动作施加在人物与已合成嘴眼的共同层上。

渲染前导出实际消费者配置为`facial-library-contract.json`，运行：

```sh
node <skill>/scripts/validate-facial-library-contract.mjs --contract <project>/source/facial-library-contract.json --report <project>/qa/facial-library-contract.json
```

配置顶层为`{schemaVersion:1,shots:[...]}`；每镜包含`id,role,view,scope:["mouth","eyes"]`，仅实际范围可省略另一项。mouth包含`geometry,geometrySha256,targetCorners:{left,right},matrix3x3,bakedOffsetsAppliedAgain:false,states`。states按六态命名，每态为`{file,sha256,transformRef:"mouth.matrix3x3"}`。eyes包含`sourceReferences:{left,right},targetReferences:{left,right},matrix3x3,states`，按OPEN/HALF/CLOSED命名，每态`transformRef:"eyes.matrix3x3"`。路径相对contract文件，或显式绝对路径。

验证器检查真实文件/SHA、PNG共同画布、参考点矩阵、状态共享矩阵与重复偏移/分层胡须禁项；不能代替源点是否标对、原脸比例、真实画面及正常速度听审。使用项目等价校验器时须保留这些检查与故意错误反例。

### 眨眼的跨镜头使用

执行角色规范第5节的连续眨眼时钟，并实际读取facial-performance-defaults.json。按角色的完整连续音频组先生成一次blink-plan.json，随后让组内所有正面/3/4镜头读同一计划。OPEN/HALF/CLOSED选择使用节目全局帧，原点相同；禁止按每段镜头的0帧重算首眨眼或固定取模。

```sh
python3 <skill>/scripts/plan-character-blinks.py --config <project>/source/blink-input.json --output <project>/source/blink-plan.json
```

输入至少含role、continuityGroup、fps、冻结audioFile/audioSha256/audioAuthority、timelineOriginSeconds及shots数组（id,startSeconds,endSeconds,view,visible）；可加pauseWindows、emphasisWindows、真实cutSeconds及previousBlinksGlobalSeconds。区间均为同组音频相对秒；输出事件与phaseFrames是节目全局时钟。无音频的显式allowSyntheticDuration只用于标注的数值夹具，不能用于performance合同或声画证明。

合同顶层stage为static或performance，默认performance。只有静态数据/数值夹具可以使用static；视频渲染须performance。performance的eyes必须绑定blink:{plan,sha256,continuityGroup,clockMode:"role-global-audio-clock",timelineOriginFrame,resetAtShotStart:false}。同角色/同组必须引用同一计划和原点；计划需目标次数已满足、源音频已冻结且SHA匹配。候选听审/正常速度与C1仍由原音频规则判定，不通过手写frozen标记取得批准。

## 6. 最终检查范围

- 先看原图标注是否准确，再看变换计算是否自洽，最后看真实导出是否贴合，分别记录。
- 静态覆盖闭口、展开、开口、O/U、睁眼、半闭、闭眼；连续帧覆盖状态边界，检查嘴/胡须一体和脸部自然性。
- 实际音频驱动、正常速度审看片与C1沿用角色表演规则；尺寸表/数值测试不能代替它们。
- 本规范只影响当前实际资产/镜头；不自动改声音、旧成片、原母版或用户要求保留的整头库。

### 清除边界与独立解剖检查

近脸缘清除区须在原图标记脸缘/下颌保护线，检查裸脸及每态实贴是否保留原轮廓；清除、羽化和变换后alpha边界均计入，不能只看多边形顶点。必要时将原图轮廓登记为固定前景保护，保存逐态轮廓比较。嘴角配准后再用鼻底、下巴等未参与拟合的点独立核对嘴位。编码帧匹配预期PNG只证明消费同步；被消费的嘴形风格或锚点本身错误时仍须撤销视觉通过。透明元件同时查看真实alpha在皮肤/浅底上的合成，不能仅凭alpha0区域的RGB预览判断光晕，也不能漏查真实非零alpha皮肤残留。
