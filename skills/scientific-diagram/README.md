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

- [SKILL.md](SKILL.md)：默认值、基本用法、去信息图化规范和保护规则
- [references/academic-vector-style.md](references/academic-vector-style.md)：期刊级学术矢量图与相量图制图规范（配色、线型、精确首尾箭头、工程标注与无边框图例模板）
- [references/diagram-review.md](references/diagram-review.md)：按图型审查科学含义、相量图核查清单与修改边界
- [references/api-and-export.md](references/api-and-export.md)：Python API、SVG 裁剪、导出和检查

## 示例

仓库中的网络拓扑和控制流程示例使用合成内容，仅用于展示 API 和图形结构，不代表任何实际系统或论文模型：

- [网络拓扑示例](examples/topology_network.py) · [输出预览](docs/examples/topology-zh.png)
- [控制接受流程示例](examples/control_acceptance_loop.py) · [输出预览](docs/examples/control-loop-zh.png)
- [SVG 裁剪对照](examples/svg_clip_demo.py) · [验证说明](docs/svg-clips/README.md)

项目集成时，从已安装技能目录的 `assets/python/` 一起复制 `diagram.py`、`figure_io.py`、`svg_fonts.py`、`svg_clips.py`、`svg_math.py`、`svg_nowrap.py`、`validate_svg.py`、`panel_captions.py` 和 `svg_gate_manifest.json`。保持项目辅助代码自包含；只有确实采用调色板目录中的颜色时才复制调色板目录及其许可说明。图像生成后，应在输出图像所在目录的 `README.md` 中记录生成代码和图像文件的对应关系。

Chinese flowcharts and diagrams default to SimSun/宋体 plus Times New Roman; English ordinary labels use Times New Roman. STIX math fontset and math-only SVG outlining are independent defaults. Set `svg_math_mode="text"` to opt out or `math_fontset="custom"` for the legacy Latin math mapping.

## Visio 防换行（按需启用）

默认 `svg_visio_no_wrap=False`；仅在用户明确要求防换行时使用 `DiagramConfig(svg_visio_no_wrap=True)`，普通 Office/Visio 兼容请求不触发。公共 `assets/python/svg_nowrap.py` 在 SVG 字体和裁剪后处理后，对安全单行普通文字插入 U+2060 Word Joiner（例如 `解析` → `解&#x2060;析`），保持可编辑的 text/tspan 及既有字体、图形坐标和路径。数学公式、显式多行、独立字符坐标、复杂文本和受保护对象保留；重复执行幂等。PDF/PNG 及源文字不变。不可见字符可能影响搜索、复制和文字测量，最终效果需在目标 Visio 中验证。

已有 SVG：

```bash
python assets/python/svg_nowrap.py input.svg --output output_nowrap.svg
```

需要覆盖时显式使用 `--in-place`。工具返回修改、跳过、插入数及原因；未经明确要求不运行。

## 1.3.0：SVG 强制验收与交付凭证

两个 Python Skill 的共享导出器现在采用“先暂存、归一化、结构验收，后发布”流程。同步复制 `figure_io.py`、`svg_fonts.py`、`svg_clips.py`、`svg_math.py`、`svg_nowrap.py`、`validate_svg.py`、`panel_captions.py` 和 `svg_gate_manifest.json`，避免混用旧版 helper。预检检查共享版本和文件哈希。可保留项目原有导出函数、图注和 manifest，但 SVG 阶段须调用 `export_validated_svg()`，不能绕过实际渲染记录和验收。

```bash
python assets/python/validate_svg.py --preflight assets/python
python assets/python/validate_svg.py figure.svg --profile diagram
# 数据图使用 --profile data；显式非默认设置须传入匹配参数
```

示意图默认 STIX 数学公式路径化、普通文字可编辑、Office 字体声明、纯矢量、保留裁剪且不防换行；数据图保留原有默认数学文本策略。要求防换行时才启用 U+2060（校验时加 `--no-wrap`）。通过后生成 `figure.svg.validation.json`（含实际渲染事件、策略和 SHA-256）；失败会抛出异常并生成 `figure.svg.validation.failed.json`，结构验收失败不覆盖原已验收图。只有重新导出通过后才清除失败记录。修改最终 SVG、缺失凭证、使用错误版本或不匹配的策略均不能通过复核。

Python 门禁不等同于 Office/Visio 实际显示、字体安装、几何及科学正确性检查；仍须查看预览并报告未验证项。MATLAB/其他后端和历史 SVG 缺少 Matplotlib 实际渲染证据时，只能作结构审计，不应声称通过此门禁。旧图库是参考样例，不是本版本门禁认证的交付文件。

## 1.4.0：子图标题默认位置规范

| 图片语言 | 默认位置 | 间距 |
| --- | --- | --- |
| 中文（默认） | 对应子图或子组正下方居中，位于 X 轴刻度及标题之后 | 距上方 X 轴标题 0.15–0.22 in；距下方相邻子图顶框 0.22–0.30 in |
| 英文 | 对应子图外部左上方左对齐，说明使用 sentence case | 距顶框 4–5 pt；共享顶部图例位于所有顶部子图题上方 |

字号通常 9.0–9.5 pt、常规字重，遵循既有宋体/Times New Roman 字体规范。全图位置统一，显式用户要求优先。英文紧凑内嵌角标仅在明确要求且有足够留白时采用；公式路径化模式下，中文/普通文字与纯 MathText 分为独立 Text。

共享 `panel_captions.py` 提供 `add_panel_captions()`、`remove_panel_captions()` 与 `validate_panel_captions()`。在最终布局后成组注册，默认间距取 0.18 in / 4.5 pt；共用导出器对已注册标题实施位置和碰撞检查。布局不足时调整间距并重新生成，不能挤压坐标轴文字。手工题注及 MATLAB 仍须人工检查最终渲染。此版本的 SVG gate 预检需同步复制新增 helper；旧版本凭证需按新版本重新导出方可通过新版 gate。
