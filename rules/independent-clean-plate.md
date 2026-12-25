# 连续动作的独立背景层

本规则只在已批准动作会露出原来被人物/道具挡住的背景、且没有可用背景层时读取。普通静态姿态与嘴眼镜头不因此增加生图。

连续动作先准备可用的完整人物/道具层与独立背景。原始人物镜头继续是逐镜完整ImageGen场景和身份/姿态依据；空景只供本镜合成，不能计为该镜已完成、替代首镜全员Hero，或绕过嘴眼、手部接触与正常速度proof。已有方法反复留下袖口接缝、背景色块或地板补洞时，停止该补洞路线，补齐背景资产。

## 设计与生成

- 在video-design保存可编辑补充设计，写清父镜头、背景可见元素/机位、需从原图保留的人物与道具、缺席元素、分层顺序和验收范围。绑定当前批准设计、同一空间双母版和实际完整父镜头原图/生成请求，沿用用户空间标准。
- 空景重新完整生成，只上传已认可的布局与Hero。原图保留的人物、桌子、屏幕等不在空景里重复生成；按实际分层需要列出缺席项。不把失败合成图上传，也不采用ImageGen编辑。
- 请求使用`supportingAsset.kind: empty-scene-plate`，绑定`parentShotId`、独立`assets/environment/S01Txx-*.png`及计划文件/SHA。父镜头仍须在设计锁中，原人物镜头仍须绑定真实独立完整ImageGen来源。空景`visibleRoles/references`为空，不能上传角色代理。
- 仍执行原`compile-generation-request.mjs`。空景编译结果的`sceneImage`为null，`assetImage`为独立环境文件；禁止把它写进19镜等主镜头清单冒充人物镜头。空间、生成台账和真实输出QA继续适用。

计划JSON至少包含`kind,parentShotId,image,compositorOnly:true,retainFullImagegenPrimaryScene:true,absences:[people,mobile-display,table],swiftPM.sections.S/W/I/F/T/P/M`，以及`videoDesign,spatialMasters,primaryScene,primaryGeneration,specification`的file/SHA和`primarySceneManifest`路径。当前入口支持保留原桌面与移动屏的室内空景；其他分层需要先扩展真实合同，不能挪用此类型。

## 实际合成检查

- 从完整原图提取人物/道具alpha，保留原生RGB；赋alpha不能再次乘RGB。实际消费者检查正alpha像素与原图RGB，拒绝产生暗边的重复预乘；插值时正确预乘/还原。已认可且未改的旧镜头不追改。
- 人物整层与嘴眼使用同一已核验运动场。保持完整衣袖，不用硬切前臂旋转；记录手/设备同动、脚底、遮挡和实际位移。不把像素位移说成未经标定的米数。
- 核查空景与人物/桌面/设备叠回后的房间、尺寸关系、接地、光线、原边缘和真实课页；没有露出背景的正确结果，不能仅据alpha/接触点/Jacobian通过。
- 先看首/峰/末真实图，再完成3—5秒连续动作proof和所需正常速度检查；说话镜头仍须对应角度的C1，静音动作proof不能替代。适用平台没有原生分离能力时先检查已有工具；安装新工具/模型继续服从用户授权。

实际消费者调用`supporting_background.validate_supporting_background(manifest_file,skill_dir)`，在读取空景像素前重新核对image/request/compiled/plan的file/SHA、父镜头、当前原完整场景和独立输出绑定。manifest使用`kind:empty-scene-plate,parentShotId,primaryShotImage:false`及上述四组file/SHA；本地模块位于共享嘴眼工具，独立包为`runtime/local-viseme-compositor/supporting_background.py`。拒绝把技术检查结果当作视觉质量结论。
