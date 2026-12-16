# Publication Plot & Scientific Diagram

同一仓库维护两个可独立安装、独立调用的科研制图 Skill。

| Skill | 用途 | 安装目录 |
| --- | --- | --- |
| [publication-plot](skills/publication-plot/README.md) | 波形、参数扫描、统计图及标量图；Python 与 MATLAB | `skills/publication-plot` |
| [scientific-diagram](skills/scientific-diagram/README.md) | 网络拓扑、控制框图、算法流程及技术示意图；Python helper | `skills/scientific-diagram` |

默认中文，保留用户明确指定的语言、尺寸和科学内容。数据图默认 AAAS 配色与向内刻度；示意图保留连线、箭头、节点和语义颜色。两者共享宋体／Times New Roman 字体处理、配色目录、SVG 兼容、导出与来源登记工具。

## 安装与打包

将需要的 Skill 子目录复制到 `~/.codex/skills/<名称>`，或解压各自独立的安装包。每个包包含所需 helper，运行时无需另一个 Skill。两个独立安装包为 `publication-plot.zip` 和 `scientific-diagram.zip`。

```shell
python scripts/build_skills.py
python scripts/verify_packages.py dist
```

安装包输出到 `dist/`。下载入口见仓库 [Releases](https://github.com/QianXuZOZ/publication-plot/releases)。

## 使用

- 数据图：调用 `$publication-plot`。
- 示意图：调用 `$scientific-diagram`。
- 已有精细排版的图：数据 helper 使用 `export_figure(..., restyle=False)`，示意图使用 `export_diagram(...)`，导出时保留当前画布和样式。

[拓扑示例](skills/scientific-diagram/examples/topology_network.py) · [中文预览](skills/scientific-diagram/docs/examples/topology-zh.png) · [控制／流程示例](skills/scientific-diagram/examples/control_acceptance_loop.py) · [中文预览](skills/scientific-diagram/docs/examples/control-loop-zh.png)

拓扑及控制示例使用明确标注的合成内容，不代表实际 IEEE118 拓扑或完整控制系统模型。字体兼容保留 SVG 文字；裁剪默认 `preserve`，`auto` 只处理能够证明安全的简单几何。自动检查不证明电气或算法正确性，也不代替 Word／Visio 实测。

## 维护与验证

共享代码只在 `shared/` 维护，通过构建脚本同步至两个 Skill。根目录保留旧版数据 Skill 兼容入口，正式维护路径为 `skills/`。新安装优先选择上述子目录，避免重复安装同名数据 Skill。

```shell
python scripts/build_skills.py --no-zip
python scripts/run_tests.py
python scripts/build_skills.py --check
```

详细说明见 [Skill 分工与维护](docs/skill-routing.md)。原有数据绘图 API、配色目录和示例保留；MATLAB 目前提供数据图能力，示意图 helper 为 Python 实现。

验证结果和当前限制见 [验证记录](docs/validation.md)。支持用
`python scripts/install_local.py dist` 安装已校验的包；变更文件会备份，其他本地文件保留。

---

## 数据图规范与配色图库


本 Skill 专注科研数据图；拓扑、控制框图和算法流程图由同仓库中的
`scientific-diagram` 独立 Skill 负责。两者独立安装，运行时互不依赖。

已有脚本调用方式保持不变。需要只导出已有排版时，可使用
`export_figure(fig, path, cfg, restyle=False)`；默认仍重用原有数据图样式。
复制 Python helper 时需要一起复制 `pubfig.py`、`figure_io.py`、
`svg_fonts.py`、`svg_clips.py`、`svg_math.py`、`svg_nowrap.py`、`validate_svg.py`、`panel_captions.py`、`svg_gate_manifest.json` 和配色目录及许可文件。

用于 IEEE、MDPI 等论文图表的 MATLAB 与 Python/matplotlib 绘图规范和工具。默认使用中文标签、Python/matplotlib、`ggsci-aaas` 分类色板、向内刻度，以及宋体（中文）和 Times New Roman（拉丁字符、数字和单位）；新图默认导出 SVG、PNG、PDF。MATLAB 工作流也受支持。

技能包含 **21 套分类色板**和 **8 张连续色图**。运行时直接读取冻结的调色板目录，不需要联网安装调色板包。原有 `colorblind`、`vivid`、`muted`、`monochrome` 保持不变；`ggsci-aaas` 默认色板来自期刊图表风格灵感，**不是期刊官方要求**。

英文描述性标签采用首字母大写，如 `Time (ms)`、`Current (kA)`；中文采用 `时间/ms`、`电流/kA`。单位、缩写和科学变量符号保留原有大小写。

## 安装与调用

1. 从 GitHub 下载并解压本仓库。
2. 将包含 `SKILL.md` 的技能目录复制到 `~/.codex/skills/publication-plot`。无需执行 `git clone`。
3. 在 Codex 中调用 `$publication-plot`，并说明要绘制或美化的图表。

默认选项会直接使用，无需先选择语言、绘图后端或导出格式。每次作图前会根据图表类型、系列数量、背景和无障碍或印刷要求，先说明建议的色板及理由。用户指定的色板优先；未指定时分类数据默认用 `ggsci-aaas`，只有明确的图表要求才切换色板。连续标量图按数据含义选择顺序、发散或循环色图。已有图的语义颜色和色图会保留。

Python 用户也可调用 `recommend_palette(...)` 获取色板建议、原因和容量提示；该函数只返回建议，不会修改图表。选择规则见 [色板推荐说明](references/palette-recommendations.md)。

## 用法示例

Python 运行依赖为 matplotlib 和 NumPy。项目集成时，将 `assets/python/pubfig.py`、`figure_io.py`、`svg_fonts.py`、`svg_clips.py`、`svg_math.py`、`svg_nowrap.py`、`validate_svg.py`、`panel_captions.py`、`svg_gate_manifest.json`、`assets/palette-catalog.json` 与 `assets/palette-licenses/` 复制到项目的绘图辅助目录；把辅助目录加入 `PYTHONPATH` 或 `sys.path`。运行时无需单独安装 ggsci、Colorcet、cmcrameri 或 SciencePlots。

MATLAB 集成时，将 `assets/matlab/` 中的辅助函数、`assets/palette-catalog.json` 和 `assets/palette-licenses/` 复制到项目的绘图辅助目录，并将该目录加入 MATLAB 路径。保留随附的色板来源和许可说明。

- [Python/matplotlib 示例](examples/python_example.py)
- [MATLAB 示例](examples/matlab_example.m)
- [色板目录与来源](references/palettes.md)
- [配色来源与许可说明](assets/palette-licenses/ATTRIBUTION.md)

Python SVG 保留可编辑文字对象；默认会对 SVG 应用安全的 Office 字体族声明，不会转路径或嵌入字体，接收设备仍需安装相应字体。该选项只处理 SVG，PNG 和 PDF 沿用原有 matplotlib 输出。PDF 在字体资源可用时嵌入字体。MATLAB 导出的 PDF 中，中文字符可能会转为轮廓。

## Office SVG 字体兼容示例

Python 导出的 SVG 默认启用 Office 字体族兼容处理。此处理只改写 SVG 中可安全处理的字体声明，PNG、PDF 等输出保持原有 matplotlib 渲染；不会把文字转成路径或把字体嵌入 SVG，接收设备仍需安装相应字体。

本工作流收到的 Word 行为反馈包括：Office 对带引号的回退字体列表及 `SimSun` 别名处理不稳定；混合字体列表中的中文字体排在前面时，拉丁字符也可能被错误使用中文字体。因此，SVG 对安全的混合文本按连续字符段分别设置单一字体族，matplotlib 内部仍使用 `[Times New Roman, SimSun]` 以定位字体文件。这里记录的是既有用户反馈；当前示例没有经过 Word 或 PowerPoint 实测。

脚本 [`examples/svg_office_demo.py`](examples/svg_office_demo.py) 输出同一科学曲线的[原始 SVG](docs/svg-office/mixed-science-raw.svg)和[兼容 SVG](docs/svg-office/mixed-science-office.svg)，并导出[PNG 参考图](docs/svg-office/mixed-science-office.png)和 PDF。另有[字体探针 PNG](docs/svg-office/typography-probe.png)、[原始探针 SVG](docs/svg-office/typography-probe-raw.svg)和[兼容探针 SVG](docs/svg-office/typography-probe.svg)，涵盖中英文单位、希腊字母、负号、科学计数、粗体、斜体、旋转、数学上下标和 Arial 字体。

检查文字是否仍可编辑时，应查看 SVG XML 中的 `<text>`/`<tspan>` 与 `<path>` 节点；浏览器或 PNG 预览本身不能证明文字可编辑。Python 示例保留 SVG 文字节点。所测 MATLAB R2024b SVG 样例包含 0 个 `<text>` 和 36 个 `<path>`，并提示文字已转轮廓；该结论仅对应此 MATLAB 导出路径。更多限制、修复 CLI 和插入 Word/PPT 的人工检查步骤见 [Office SVG 说明](references/svg-office.md)。
## 选择合适的色板

分类色板用于彼此独立的曲线、条件和类别。连续色图用于有顺序的标量值，不能代替分类颜色。以下建议说明常见的起点；最终应检查目标图尺寸、底色和输出介质中的可辨性。

### 21 套分类色板

| 色板 | 建议场景 |
| --- | --- |
| `colorblind` | 通用分类曲线或分组图；沿用现有项目色彩约定时优先保留 |
| `vivid` | 需要醒目颜色突出少量条件或主线 |
| `muted` | 多面板或线条较密的图，适合较柔和的视觉层次 |
| `monochrome` | 灰度打印，或需要用线型辅助区分的图 |
| `tol-bright` | 白底上的少量高辨识度分类曲线 |
| `tol-vibrant` | 需要较鲜明色彩对比的组间比较 |
| `tol-muted` | 线条较多、希望整体色彩克制的多组比较 |
| `tol-high-contrast` | 仅有少数关键组，需直接强调组间差异 |
| `tol-light` | 面积较大、颜色有足够显示面积的区域图；避免用浅色画细线 |
| `ggsci-npg` | 适合采用 NPG 风格配色的多组实验对照 |
| `ggsci-aaas` | **默认分类色板**；适合常见曲线、实验条件和多面板比较 |
| `ggsci-nejm` | 适合采用 NEJM 风格配色的临床或医学组间图 |
| `ggsci-lancet` | 适合采用 Lancet 风格配色的多条件对照 |
| `ggsci-jama` | 适合采用 JAMA 风格配色的少量重点组别 |
| `brewer-dark2` | 适合在白底上区分离散组别的分类图 |
| `brewer-set1` | 适合需要强区分度的分类曲线或点图 |
| `brewer-set2` | 适合柔和配色的离散类别和较大色块 |
| `brewer-paired` | 适合有成对类别（如处理组与对照组）的分组图 |
| `brewer-accent` | 适合用少量类别作强调，或用较大色块展示分类 |
| `colorcet-glasbey` | 适合十余种以上的离散点、区域或类别；类别太多时仍应避免叠画密集曲线 |
| `custom-glasbey` | 适合需要保留指定的蓝、橙、红、绿前四个锚点并扩展到 12 类的场景 |

`custom-glasbey` 的前四个颜色为 `#0005E6`、`#FEA500`、`#F60507`、`#38A464`，其余八色从冻结的 Glasbey 色表中筛选；选择记录见 [`assets/custom-palettes.json`](assets/custom-palettes.json)。它包含红绿锚点，不保证适合所有色觉缺陷观察者。其他色板也不应在未经检查时宣称对所有色觉缺陷和印刷条件都安全。

### 8 张连续色图

| 类型 | 色图 | 建议场景 |
| --- | --- | --- |
| 顺序 | `crameri-batlow` | 默认顺序图；表示由低到高的连续量，如温度或幅值 |
| 顺序 | `colorcet-fire` | 强调高值热点的强度分布 |
| 顺序 | `brewer-blues` | 需要蓝色系、单方向明暗变化的连续量 |
| 发散 | `crameri-vik` | 围绕零点或其他有科学意义中心值的正负偏差 |
| 发散 | `colorcet-coolwarm` | 需要暖冷两侧对照的偏差或差值场 |
| 发散 | `brewer-rdbu` | 需要红蓝两侧表达正负方向的差值图 |
| 循环 | `crameri-romao` | 相位、角度或方向等首尾相接的周期变量 |
| 循环 | `colorcet-colorwheel` | 适合以色环展示的二维方向或周期角度 |

发散图只在中心值有明确含义时使用；循环图的两端应代表相同或等价的数值。应用色图不会更改数据或归一化范围。

## 色板预览

下面的双语示例展示 `custom-glasbey` 的 12 种颜色。完整目录在各语言的分页预览中；每个面板使用相同的 6 条合成信号和坐标范围。

| 中文 | English |
| --- | --- |
| ![custom-glasbey 中文预览](docs/gallery/custom-glasbey-zh.png) | ![custom-glasbey English preview](docs/gallery/custom-glasbey-en.png) |
| [PDF](docs/gallery/custom-glasbey-zh.pdf) · [SVG](docs/gallery/custom-glasbey-zh.svg) | [PDF](docs/gallery/custom-glasbey-en.pdf) · [SVG](docs/gallery/custom-glasbey-en.svg) |

<details>
<summary>查看中文 21 套分类色板目录</summary>

[合并 PDF](docs/gallery/all-palettes-zh.pdf)

| 第 1 页 | 第 2 页 |
| --- | --- |
| ![中文色板第 1 页](docs/gallery/palettes-zh-01.png) | ![中文色板第 2 页](docs/gallery/palettes-zh-02.png) |
| [PNG](docs/gallery/palettes-zh-01.png) · [SVG](docs/gallery/palettes-zh-01.svg) · [PDF](docs/gallery/palettes-zh-01.pdf) | [PNG](docs/gallery/palettes-zh-02.png) · [SVG](docs/gallery/palettes-zh-02.svg) · [PDF](docs/gallery/palettes-zh-02.pdf) |

| 第 3 页 | 第 4 页 |
| --- | --- |
| ![中文色板第 3 页](docs/gallery/palettes-zh-03.png) | ![中文色板第 4 页](docs/gallery/palettes-zh-04.png) |
| [PNG](docs/gallery/palettes-zh-03.png) · [SVG](docs/gallery/palettes-zh-03.svg) · [PDF](docs/gallery/palettes-zh-03.pdf) | [PNG](docs/gallery/palettes-zh-04.png) · [SVG](docs/gallery/palettes-zh-04.svg) · [PDF](docs/gallery/palettes-zh-04.pdf) |

</details>

<details>
<summary>View the English 21-palette gallery</summary>

[Combined PDF](docs/gallery/all-palettes-en.pdf)

| Page 1 | Page 2 |
| --- | --- |
| ![English palette gallery page 1](docs/gallery/palettes-en-01.png) | ![English palette gallery page 2](docs/gallery/palettes-en-02.png) |
| [PNG](docs/gallery/palettes-en-01.png) · [SVG](docs/gallery/palettes-en-01.svg) · [PDF](docs/gallery/palettes-en-01.pdf) | [PNG](docs/gallery/palettes-en-02.png) · [SVG](docs/gallery/palettes-en-02.svg) · [PDF](docs/gallery/palettes-en-02.pdf) |

| Page 3 | Page 4 |
| --- | --- |
| ![English palette gallery page 3](docs/gallery/palettes-en-03.png) | ![English palette gallery page 4](docs/gallery/palettes-en-04.png) |
| [PNG](docs/gallery/palettes-en-03.png) · [SVG](docs/gallery/palettes-en-03.svg) · [PDF](docs/gallery/palettes-en-03.pdf) | [PNG](docs/gallery/palettes-en-04.png) · [SVG](docs/gallery/palettes-en-04.svg) · [PDF](docs/gallery/palettes-en-04.pdf) |

</details>

每页的 PDF/SVG/PNG 可单独下载。全部图库图片的生成文件记录在 [docs/gallery/README.md](docs/gallery/README.md)，可通过 [`examples/draw_bilingual_gallery.py`](examples/draw_bilingual_gallery.py) 重新生成。

### Math and bilingual diagram export

Chinese diagrams and flowcharts default to SimSun/宋体 + Times New Roman; English ordinary text defaults to Times New Roman alone. The scientific-diagram helper uses an independent STIX math fontset and `svg_math_mode="path"` by default. Data figures keep their previous defaults but can opt in with `Config(svg_math_mode="path", math_fontset="stix")`. Only SVG uses the outline mode. Ordinary text remains editable when separate from MathText.

## Visio 中文及混排标签防换行（显式启用）

**默认关闭**：`svg_visio_no_wrap=False`。只有用户明确提出“防换行”“禁止自动换行”或等效要求，才启用此功能；仅要求 Word/Visio 兼容、SVG 可编辑或数学公式路径化时不自动启用。该功能不依赖 `svg_office_compatible` 的取值。

实现位于公共模块 `shared/python/svg_nowrap.py`，两个独立 Skill 和旧版根目录入口同步包含 `assets/python/svg_nowrap.py`。在 SVG 字体及裁剪后处理完成后，将 U+2060（Word Joiner，禁止换行字符）插入安全的单行普通文字的相邻字符之间，包括安全的中英文字体 `tspan` 边界。例如：

```xml
<text font-family="宋体">解析</text>
<text font-family="宋体">解&#x2060;析</text>
```

实际 XML 可使用等价的 U+2060 字符本身。仍保留 `text/tspan`、字体、几何坐标、路径和画布。识别出的数学公式、显式多行、独立定位的字符、复杂布局/CSS、不支持的字符及 `pubfig-preserve` 子树保守跳过并报告；重复执行不重复插入。PDF/PNG 等非 SVG 输出及原始 Matplotlib Text 不受影响；全部路径化的 SVG 无需此处理。不可见字符可能影响复制、搜索、文本测量或字体连字，因此只在需要时使用，并在目标 Visio 版本中检查显示结果。

```python
# 数据图：显式要求防换行时才设 True
from pubfig import Config
cfg = Config(svg_visio_no_wrap=True)

# 流程图、控制框图、拓扑图：同样显式启用
from diagram import DiagramConfig
cfg = DiagramConfig(language="zh", svg_visio_no_wrap=True)
```

已有 SVG 不需重绘；默认保留原文件，使用 CLI 输出副本：

```bash
python assets/python/svg_nowrap.py input.svg --output output_nowrap.svg
```

也可调用 `normalize_svg_nowrap(input_path, output_path=output_path)`，返回处理对象数、插入字符数、跳过数及原因；显式指定 `--in-place` 才覆盖原始文件。该办法针对用户报告的 Visio 自动换行行为，结构验证不等于 Office 实际验收。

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
