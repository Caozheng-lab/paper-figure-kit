# paper-figure-kit

**论文级图表工具箱：中文字体自动适配 + 期刊物理尺寸预设 + 8 类常用图模板**

用 matplotlib 画中文论文图，通常要踩三个坑：中文变方块、图的宽度不合投稿要求、每种图都要重调一遍 `rcParams`。这个工具把三件事一次解决——`pip install` 之后两行代码出图，尺寸按 IEEE 单栏 / 双栏 / 国内学位论文正文宽自动算好，字号线宽随之联动。

![收敛曲线](figures/01_convergence.png)

## 它解决什么

| 痛点 | 常见做法 | 这个工具 |
|---|---|---|
| 中文渲染成方块 | 到处抄 `plt.rcParams['font.sans-serif']=['SimHei']`，换台机器又失效 | 跨平台自动探测中文字体，找不到给出可执行的修复步骤 |
| 图宽不合投稿要求 | 手动试 `figsize`，缩放后被编辑打回 | `ieee-single`(3.5 in)、`ieee-double`(7.16 in)、`cn-thesis`(14 cm) 预设 |
| 字体没嵌入 PDF | 投稿系统提示 "fonts not embedded" | 默认 `pdf.fonttype=42`，矢量图字体强制嵌入 |
| 每种图重新写一遍 | 复制粘贴旧脚本 | 8 个模板函数，传数据就出图 |

## 安装

```bash
git clone https://github.com/Caozheng-lab/paper-figure-kit.git
cd paper-figure-kit
pip install -e .
```

装完先自检（会真的渲染一遍中文，捕获缺字警告）：

```bash
pfk doctor
```

输出 `[ OK ] 中文渲染正常，字体已嵌入 PDF。` 就可以用了。

## 三步出图

```python
import numpy as np
from pfk import plots, style

style.apply("cn-thesis")        # 1. 选尺寸预设（自动配中文字体）

x = np.arange(0, 201)
y = 0.62 + 0.375 * (1 - np.exp(-x / 11))
band = 0.02 * np.exp(-x / 45) + 0.004

fig, ax = plots.line_with_band(  # 2. 选模板，传数据
    x, {"普通 GA": y}, {"普通 GA": band},
    xlabel="迭代代数", ylabel="覆盖率",
)

style.save(fig, "figures/convergence")  # 3. 同时出 300 dpi PNG + 矢量 PDF
```

## 尺寸预设

宽度按投稿要求定，字号是"缩放到 100% 时"的字号，不要事后缩放图片。

| 预设 | 画布尺寸 | 基准字号 | 适用 |
|---|---|---|---|
| `cn-thesis` | 5.51 × 3.60 in（正文宽 14 cm） | 10.5 pt（五号） | 国内学位论文、课程报告 |
| `ieee-single` | 3.50 × 2.40 in | 8 pt | IEEE 单栏插图 |
| `ieee-double` | 7.16 × 2.60 in | 9 pt | IEEE 双栏通栏图 |
| `slide-16x9` | 13.33 × 7.50 in | 18 pt | 答辩 PPT |

配色内置三套：`okabe-ito`（色盲友好，默认）、`muted`、`mono`。

## 八个模板

| 函数 | 用途 | 示例 |
|---|---|---|
| `line_with_band` | 均值 ± 标准差折线，收敛曲线 | 图 1 |
| `grouped_bar` | 分组柱状对比，附数值标签 | 图 2 |
| `heatmap` | 参数敏感性热力图，格内标数值 | 图 3 |
| `dual_axis` | 双 y 轴，两种量纲同图 | 图 4 |
| `errorbar_line` | 带误差棒的折线，小样本对比 | 图 5 |
| `grid_subplots` | 2×2 / n×m 多子图 | 图 6 |
| `scatter_fit` | 散点 + 拟合线 + R² 注记 | 图 7 |
| `deployment_map` | 部署示意图，感知半径 + 中文标注 | 图 8 |

### 全部示例

一条命令重新生成下面 8 张图（数据为固定种子的合成数据，换成自己的即可）：

```bash
pfk gallery --out figures
```

| | |
|---|---|
| ![收敛曲线](figures/01_convergence.png) 均值 ± 标准差 + 关键点标注 | ![分组柱](figures/02_grouped_bar.png) 分组柱状对比 |
| ![热力图](figures/03_heatmap.png) 参数敏感性（3×3 网格） | ![双轴](figures/04_dual_axis.png) 覆盖率 / 耗时不含量纲混用 |
| ![误差棒](figures/05_errorbar.png) IEEE 单栏 3.5 in，8 pt | ![多子图](figures/06_subplots.png) IEEE 双栏通栏 2×2 |
| ![散点拟合](figures/07_scatter_fit.png) 拟合 + R² 注记 | ![部署图](figures/08_deployment.png) 感知半径 + 中文标注 |

## 命令行

```bash
pfk fonts                 # 列出系统中可用的中文字体（* 为当前使用）
pfk fonts --add FONT.otf  # 手动注册字体文件并启用
pfk gallery --out figures # 生成 8 张示例图
pfk presets               # 列出尺寸预设与配色
pfk doctor                # 环境自检：字体 / 缺字 / PDF 嵌入
```

## 只想要其中一层

```python
# 只要字体
from pfk import fonts
fonts.setup("SimHei")

# 只要尺寸
from pfk import style
figsize = style.figsize("ieee-double", ratio=16 / 9)   # 返回英寸元组

# 只要模板（自己控制 rcParams）
from pfk import plots
fig, ax = plots.heatmap(matrix, x_labels, y_labels, cbar_label="覆盖率")
```

## 常见问题

**满屏方块字**：`pfk doctor` 看一下有没有检测到中文字体；没有就装思源黑体（[下载](https://github.com/adobe-fonts/source-han-sans/releases)），或 `pfk fonts --add "路径/字体.otf"`。

**投稿要求嵌入字体**：默认已经是 `pdf.fonttype=42`（TrueType 嵌入），不要改成 3（Type 3 不嵌入，会被退稿）。

**服务器 / 无桌面环境报 Tcl 错误**：设环境变量 `MPLBACKEND=Agg` 再运行；`pfk` 命令行本身已强制 Agg。

**中文和数学符号混排**：中文字体只管汉字，`$R^2$` 这类公式走 mathtext，已验证可共存；`axes.unicode_minus=False` 解决负号变方块。

**图放进 Word 后被拉伸**：按目标宽度生成（`cn-thesis` 就是 14 cm），插入 Word 后不要再拖拽改尺寸，否则字号就乱了。

## 目录结构

```text
paper-figure-kit/
├── src/pfk/
│   ├── fonts.py      # 跨平台字体探测、注册、诊断
│   ├── style.py      # 尺寸预设、配色、保存（PNG + PDF）
│   ├── plots.py      # 8 个图模板
│   ├── gallery.py    # 示例图数据与生成逻辑
│   └── cli.py        # pfk 命令
├── examples/quickstart.py
├── figures/          # 示例图（可直接引用到 README / 论文）
└── pyproject.toml
```

## 说明

- 示例数据均为合成数据，不代表任何真实实验结果；换成自己的数据即可直接用于论文。
- 中文字体版权归各字体厂商，本项目只做探测与调用，不打包字体文件。

## License

[MIT](LICENSE)
