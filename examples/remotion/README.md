# Remotion 起步工程

这是技术起步工程，初始timeline只有三秒无声底色，用于确认渲染器启动；不是成片示例或角色口型证明。

将已批准场景、冻结音频、逐帧透明嘴眼图层和具体字体复制到本项目public目录，再在timeline.json填写相对文件名。layers可使用image静态层或frames逐帧数组，x/y/width/height消费已检查的整体注册矩阵结果；禁止重新按元件包围框居中。音频和口型时间线必须来自同一冻结母带。

在已准备好本目录package.json依赖的环境下运行：

```sh
npx --no-install remotion render index.jsx Comic output.mp4
```

真实新片还须按Skill规则完成P0/P1、气口、人物C0/C1、字幕安全区和导出审查。此工程不会自动生成故事、角色场景、真实听审记录或通过状态，也不代替完整生产合同。
