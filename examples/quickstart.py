"""最小示例：三行画出论文级折线图。

运行：
    python examples/quickstart.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 只保存文件，不需要交互窗口；服务器上也能跑

import numpy as np

from pfk import plots, style

style.apply("cn-thesis", palette="okabe-ito")

x = np.arange(0, 201)
y = 0.62 + 0.375 * (1 - np.exp(-x / 11))
band = 0.02 * np.exp(-x / 45) + 0.004

fig, ax = plots.line_with_band(
    x,
    {"普通 GA": y},
    {"普通 GA": band},
    xlabel="迭代代数",
    ylabel="覆盖率",
    title="最小示例：均值 ± 标准差",
)

out = Path(__file__).resolve().parents[1] / "figures" / "quickstart"
print(style.save(fig, out))
