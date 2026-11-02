# 文本与动态排版

**写排版代码、制作标题/字幕/注释、生成封面文字及试片前必须阅读。** 强制依赖[台词锁](decision-lock.md)与[项目契约](module-contract.md)；先取用户已批准的样式，不用Skill更新重置项目。

## 唯一文字配置

在实际渲染读取的同一配置中，按主标题、小标题/正文、对白字幕、来源/版权注释分别记录：具体字体文件及SHA、真实字重、字号及px单位、填充颜色/透明度、行距、字距、最大行数/宽度、对齐、位置/安全区、`textStroke:none`禁用状态、阴影/底板，以及入场/强调/停留/退场的参数。颜色必须落为实际色值，不用“深色/浅色/自动”替代最终配置；沿用批准值，尚无批准值时作为可评审设计确定，不能声称默认色就是用户选色。

## 文字描边绝对禁令

所有受众可见文字一律禁止字形描边或外轮廓，主标题、封面标题、场景小标题、正文、对白字幕、标签、lower-third、overlay、chip、label、来源和版权注释均不例外。禁止 CSS `-webkit-text-stroke`、SVG/Canvas 文本 stroke、Pillow `stroke_width` 等直接描边，也不得用多方向阴影、高光边、发光、浮雕或重复偏移文字模拟轮廓。渲染配置、共享组件、预览和最终导出都必须把文字描边显式设为禁用；发现旧稿或成片有描边即判该文字层不合格，不以减细、换色或内移修补。

可读性只通过实色字、真实字重、字号与间距、小型局部半透明底板、自然安静落点、局部渐变和明暗关系解决。漫画分格线、气泡边框、分隔线、箭头、流程连线等非文字图形不属于字形描边，可按各自图形规则使用。

字体偏好：大标题Alimama ShuHeiTi，正文/字幕/表格Alibaba PuHuiTi；适合的文化或趣味标题可用Alimama DongFangDaKai。具体文件须存在并由渲染器实际加载；ShuHeiTi不得合成加粗。字体不可用时先查已有环境，不静默替换。

## Typography and layout

Set distinct title/body/caption/note tokens; never inherit body size for captions by accident. Derive panels from measured text and actual line boxes. Bind installed font files where Chinese fidelity matters; use an actual font weight, not synthetic bold on a heavy display face.

For a standard 1080×1920 B2B companion project, inherit its 120/60/40/30 pixel contract, measured 30%-white rounded panels and safe-area rules. These are that profile’s defaults, not universal comic typography or permission to override a user’s approved design.

If an older draft labels a typography value `pt` while clearly referring to this digital-video pixel contract, treat `pt` as a unit typo: replace only the unit with `px`, keep the number unchanged, and do **not** apply a point-to-pixel multiplier. Do not silently resize a different output canvas or an already approved composition under the pretext of correcting that typo.

Give the main title and short scene subheadings an attention cue when it serves the story: e.g. a brief masked reveal, slight position/opacity settle, or one restrained emphasis keyed to a scene cut or spoken beat. Keep the title wording and hierarchy locked, enter promptly, then hold still long enough to read. The main title may lead; a subheading should orient the next idea without competing with faces, hand actions, evidence or dialogue captions. Avoid continuous bouncing, repeated pulsing, word-by-word flicker, large camera-like zooms, and entrance motion on every text line. Test the opening, fully entered, held and exit states from the actual export at mobile size; motion must not create clipped Chinese or a single-frame flash.

## 静态人物的小标题样式

### Comic片内字体约定

用户已明确：Comic片内的小标题使用**阿里妈妈数黑体（Alimama ShuHeiTi）**；对白字幕使用**阿里巴巴普惠体3.0 75 SemiBold**。必须绑定实际字体文件，不以Regular模拟加粗，也不对数黑体叠加软件粗体。既有明确用户指定优先。

Comic片内以小标题承担重点提示，不因通用主标题token就自动新增片内大标题；封面标题继续由封面规则管理。字号仍读取项目批准值；1080×1920项目的既有60px小标题/40px字幕不随字体更换而放大或缩小。换字体后须重新测量全部文字宽度、参考字面/基线与底板，并核对实际导出。

若用户只确定字体方案、要求暂不改视频，记录批准方案及待应用状态，保留旧视频和实际消费配置；不得重导出，也不得将尚未应用的字体写成当前成片已采用。



当[editing-motion的静态人物注意力接棒](editing-motion.md#静态人物的小标题注意力接棒)判定需要小标题时，本板块为其提供唯一文字样式配置。小标题属于短暂的场景判断/提示层，层级低于主标题，不得继承大标题的强冲击尺寸，也不得假装成第二条对白字幕。

- 设置独立`sceneSubheading` token，明确字体文件、字号、字重、颜色、行数、实测宽度、对齐、位置、底板与动效最外缘；不与主标题或对白字幕混用token。
- 文字尽量短，优先单行、单焦点。超宽时先精简或拆为不同语义节点，不缩小到无法在手机上识别，不把长句包装成小标题。
- 默认用实色字和画面自然对比；需要底板时只用根据实测字面推导的局部圆角底板，不用宽大蒙层覆盖人物或场景。底板透明度沿用项目已批准值，未批准时在20%—50%内据实际画面选择，必须同时满足文字可读与背景可辨。
- 继续执行全文字无描边、无发光、无浮雕及无多方向阴影要求。只通过层级、对比、位置、克制入场和短暂关键词强调建立注意力。

Check visible punctuation, orphan final lines, clipping, maximum lines, contrast, speaker identity and simultaneous reading load. Avoid text covering faces, hands, evidence and student work. Review platform UI/thumbnail crops for the actual target. Do not fix a crowded frame with a broad opaque veil or unreadable small type.


## 字幕单行与下一条语义分段

凡涉及对白字幕，**必须完整读取**[单行字幕与语义时序](caption-segmentation.md)。本板块拥有字体/字号/颜色等视觉token；该细则拥有字幕单行、超宽后的语义切分、完整词保护、冻结音频对应及连续cue验收。气口和发音共同约束切分，不能各自按字符数重排。

字幕有底色时，还**必须完整读取**[字幕底板固定几何与字面居中](caption-panel-geometry.md)：锁高度、中心Y与经字面校准的基线，仅宽度随字幕变；检查真实笔画而非容器。

## 注释与文字动效边界

版权、作者、来源为注释层，须明显小于对白字幕，在安全区安静角落显示；相关素材首次出现时短暂呈现，不默认全片常驻。颜色对比须可读。对白以完整短语稳定阅读，不继承标题逐字或强调动效。文字动效参数由本板块配置，[剪辑](editing-motion.md)只安排触发时点，不另定义字号、配色或独立文字动画默认值。

## 输出与检查

输出真实字体路径、样式token、实际换行/测量边框、保护区及关键动效时点。预览、单帧、封面、试片、最终渲染必须共用对应批准配置；合理的独立封面profile须明确登记，不能偷偷使用不同默认值。

检查实际导出进入/完全进入/停留/退出帧，逐项比对字体加载、字号、色值、遮挡和中文禁则。颜色/字体/字号修改使受影响文字测量、构图和导出检查失效；不自动重配音。原文或字幕内容修改回到台词锁，不以排版理由改写。

本板块的片内文字边界必须服从[视频安全区规范](text-safe-area.md)；旧局部坐标不能作为安全通过依据，验收包含底色、效果和动效最外缘。

底色必须从已测文字边界和批准padding推导；按text-safe-area的反算公式先约束字面，再生成底板。单行字幕用校准参考字面推导固定高度，不逐cue改变高度/基线。字体/字号/配色等token继续由本板块唯一配置拥有。
