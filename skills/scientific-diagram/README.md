# Scientific Diagram

用于创建、检查和修订科学示意图，包括网络拓扑、控制框图、算法流程和技术或电气原理图。重点检查连接端点、分支和事件层。数据曲线与标量图应使用数据绘图工作流；本技能不要求依赖其他技能。

在 Codex 中调用 `$scientific-diagram`。如果同一任务还涉及数据曲线，可在可用时单独使用 `publication-plot`；绘制示意图本身不依赖它。

## 默认设置

- 新图默认使用 Python，中文标签，SVG、600 dpi PNG 和 PDF。
- 默认尺寸 `3.5 × 2.5` 英寸是可调整的起点，不代表所有期刊的统一要求。保留用户项目或目标出版物明确指定的尺寸、语言和风格。
- 拉丁字符、数字和单位使用 Times New Roman；中文使用 SimSun。Office 兼容 SVG 可将中文字体族名称本地化为“宋体”，这只改写 SVG 字体声明。
- 电力与信号颜色默认分别为黑色和 `#1f77b4`，并可配置。只在图中确有对应含义时使用这些默认值；事件强调色也应根据给定语义配置。
- SVG 裁剪默认采用 `preserve`。`auto` 仅作为显式选择，并且只检查支持的基础几何。`remove` 是强制移除，会警告外观可能改变。

## 操作类型

先区分只读审查、样式调整、问题修复和新图绘制。除非用户明确要求改动某项，现有几何、端点、分支、语义颜色、线宽、标记和字体都应保留。样式任务只改指定的外观；修复任务应局限于已指出的问题，并对照用户提供的模型或源图检查。不要把已有示意图交给数据绘图样式函数处理。

- [SKILL.md](SKILL.md)：默认值、基本用法和保护规则
- [references/diagram-review.md](references/diagram-review.md)：按图型审查科学含义与修改边界
- [references/api-and-export.md](references/api-and-export.md)：Python API、SVG 裁剪、导出和检查

## 示例

仓库中的网络拓扑和控制流程示例使用合成内容，仅用于展示 API 和图形结构，不代表任何实际系统或论文模型：

- [网络拓扑示例](examples/topology_network.py) · [输出预览](docs/examples/topology-zh.png)
- [控制接受流程示例](examples/control_acceptance_loop.py) · [输出预览](docs/examples/control-loop-zh.png)
- [SVG 裁剪对照](examples/svg_clip_demo.py) · [验证说明](docs/svg-clips/README.md)

项目集成时，从已安装技能目录的 `assets/python/` 一起复制 `diagram.py`、`figure_io.py`、`svg_fonts.py`、`svg_clips.py`、`svg_math.py` 和 `svg_nowrap.py`。保持项目辅助代码自包含；只有确实采用调色板目录中的颜色时才复制调色板目录及其许可说明。图像生成后，应在输出图像所在目录的 `README.md` 中记录生成代码和图像文件的对应关系。

Chinese flowcharts and diagrams default to SimSun/宋体 plus Times New Roman; English ordinary labels use Times New Roman. STIX math fontset and math-only SVG outlining are independent defaults. Set `svg_math_mode="text"` to opt out or `math_fontset="custom"` for the legacy Latin math mapping.

## Visio 防换行（按需启用）

默认 `svg_visio_no_wrap=False`；仅在用户明确要求防换行时使用 `DiagramConfig(svg_visio_no_wrap=True)`，普通 Office/Visio 兼容请求不触发。公共 `assets/python/svg_nowrap.py` 在 SVG 字体和裁剪后处理后，对安全单行普通文字插入 U+2060 Word Joiner（例如 `解析` → `解&#x2060;析`），保持可编辑的 text/tspan 及既有字体、图形坐标和路径。数学公式、显式多行、独立字符坐标、复杂文本和受保护对象保留；重复执行幂等。PDF/PNG 及源文字不变。不可见字符可能影响搜索、复制和文字测量，最终效果需在目标 Visio 中验证。

已有 SVG：

```bash
python assets/python/svg_nowrap.py input.svg --output output_nowrap.svg
```

需要覆盖时显式使用 `--in-place`。工具返回修改、跳过、插入数及原因；未经明确要求不运行。
