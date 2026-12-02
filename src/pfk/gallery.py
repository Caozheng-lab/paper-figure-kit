"""示例图库：一条命令生成 8 张不同用途的论文图。

这些图的数据是合成的（种子固定），目的是展示模板效果与排版能力；
真实项目里把数据换成自己的即可。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from . import plots, style

NAMES = {
    1: "01_convergence",
    2: "02_grouped_bar",
    3: "03_heatmap",
    4: "04_dual_axis",
    5: "05_errorbar",
    6: "06_subplots",
    7: "07_scatter_fit",
    8: "08_deployment",
}


def _convergence(rng: np.random.Generator) -> tuple[np.ndarray, dict, dict]:
    """70 次独立运行的均值±标准差（模拟 GA 收敛）。"""
    x = np.arange(0, 201)
    ga = 0.62 + 0.375 * (1 - np.exp(-x / 11.0))
    dga = 0.60 + 0.397 * (1 - np.exp(-x / 22.0))

    ga_runs = np.array([ga + rng.normal(0, 0.030 * np.exp(-x / 45) + 0.004) for _ in range(70)])
    dga_runs = np.array([dga + rng.normal(0, 0.020 * np.exp(-x / 55) + 0.003) for _ in range(70)])

    mean = {"普通 GA": ga_runs.mean(axis=0), "双倍体 GA": dga_runs.mean(axis=0)}
    std = {"普通 GA": ga_runs.std(axis=0), "双倍体 GA": dga_runs.std(axis=0)}
    return x, mean, std


def build(out: str | Path = "figures", *, seed: int = 42) -> list[Path]:
    """生成全部示例图，返回写出的文件列表。"""
    rng = np.random.default_rng(seed)
    outdir = Path(out)
    outdir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    # 1) 收敛曲线：均值 + 误差带（最常用的一张）
    style.apply("cn-thesis", palette="okabe-ito")
    x, mean, std = _convergence(rng)
    fig, ax = plots.line_with_band(
        x, mean, std, xlabel="迭代代数", ylabel="覆盖率", mark_last=True
    )
    ax.set_ylim(0.58, 1.02)
    ax.annotate(
        "双倍体收敛更慢\n但末期更稳",
        xy=(30, float(mean["双倍体 GA"][30])),
        xytext=(0.42, 0.28),
        textcoords="axes fraction",
        fontsize=plt.rcParams["font.size"] - 1.5,
        arrowprops=dict(arrowstyle="->", lw=0.7, color="#666666"),
    )
    written += style.save(fig, outdir / NAMES[1])
    plt.close(fig)

    # 2) 分组柱：三个场景下的覆盖率对比
    style.apply("cn-thesis", palette="muted")
    fig, ax = plots.grouped_bar(
        ["静态部署", "节点失效", "热启动恢复"],
        {"普通 GA": [0.9931, 0.7932, 0.9873], "双倍体 GA": [0.9943, 0.8015, 0.9876]},
        ylabel="覆盖率",
    )
    ax.set_ylim(0.72, 1.05)
    written += style.save(fig, outdir / NAMES[2])
    plt.close(fig)

    # 3) 热力图：参数敏感性（pm × pdf）
    style.apply("cn-thesis")
    matrix = [
        [0.9880, 0.9884, 0.9898],
        [0.9929, 0.9916, 0.9938],
        [0.9880, 0.9898, 0.9880],
    ]
    fig, ax = plots.heatmap(
        matrix,
        ["0.01", "0.05", "0.10"],
        ["0.005", "0.02", "0.05"],
        xlabel="显性翻转概率 $p_{df}$",
        ylabel="变异概率 $p_m$",
        cbar_label="平均覆盖率",
        fmt="{:.4f}",
    )
    written += style.save(fig, outdir / NAMES[3])
    plt.close(fig)

    # 4) 双 y 轴：覆盖率与计算耗时
    style.apply("cn-thesis", palette="okabe-ito")
    k = np.arange(8, 19)
    coverage = 1 - 0.075 * np.exp(-(k - 8) / 2.6)
    cost = 118 + 5.5 * (k - 8) ** 1.55
    fig, ax = plots.dual_axis(
        k,
        {"可达覆盖率": coverage},
        {"单次评估耗时": cost},
        xlabel="部署节点数 K",
        left_label="覆盖率",
        right_label="耗时 / ms",
    )
    written += style.save(fig, outdir / NAMES[4])
    plt.close(fig)

    # 5) 误差棒折线（IEEE 单栏宽度）
    style.apply("ieee-single", palette="okabe-ito")
    radius = np.array([2.4, 2.8, 3.2, 3.6, 4.0])
    methods = {
        "贪心": [0.842, 0.881, 0.910, 0.926, 0.935],
        "普通 GA": [0.884, 0.921, 0.951, 0.962, 0.967],
        "双倍体 GA": [0.891, 0.930, 0.958, 0.969, 0.973],
    }
    errs = {"贪心": [0.021, 0.018, 0.015, 0.013, 0.012],
            "普通 GA": [0.014, 0.011, 0.008, 0.007, 0.006],
            "双倍体 GA": [0.010, 0.008, 0.006, 0.005, 0.004]}
    fig, ax = plots.errorbar_line(radius, methods, errs, xlabel="感知半径 R", ylabel="覆盖率")
    written += style.save(fig, outdir / NAMES[5])
    plt.close(fig)

    # 6) 2×2 多子图（IEEE 双栏通栏）
    style.apply("ieee-double", palette="muted")
    fig, axes = plots.grid_subplots(2, 2, preset="ieee-double")
    xx = np.arange(0, 121)
    for ax, r, base in zip(axes, [2.6, 3.0, 3.4, 4.0], [0.62, 0.71, 0.79, 0.85]):
        curve = base + (0.99 - base) * (1 - np.exp(-xx / 18))
        ax.plot(xx, curve, color=plt.rcParams["axes.prop_cycle"].by_key()["color"][0])
        ax.set_title(f"感知半径 R = {r}")
        ax.set_ylim(0.6, 1.02)

    fig.supxlabel("迭代代数")
    fig.supylabel("覆盖率")
    written += style.save(fig, outdir / NAMES[6])
    plt.close(fig)

    # 7) 散点 + 拟合（同时留一份 PDF 展示矢量输出）
    style.apply("cn-thesis", palette="muted")
    dist = rng.uniform(0.5, 9.0, 120)
    gained = 18 - 1.6 * dist + rng.normal(0, 1.2, dist.size)
    fig, ax = plots.scatter_fit(
        dist, gained, xlabel="到网格中心距离 / 百米", ylabel="新增覆盖网格点数"
    )
    written += style.save(fig, outdir / NAMES[7], formats=("png", "pdf"))
    plt.close(fig)

    # 8) 部署示意图（中文标注）
    style.apply("cn-thesis", palette="okabe-ito", grid=False)
    grid = np.array([(i, j) for i in range(15) for j in range(15)], dtype=float)
    candidates = rng.uniform(0.5, 14.5, (40, 2))
    chosen = list(range(14))
    fig, ax = plots.deployment_map(
        candidates,
        grid,
        chosen,
        reach=3.2,
        xlabel="x / 百米",
        ylabel="y / 百米",
        annotations=[
            {"index": 3, "text": "关键节点（失效后损失最大）", "xytext": (0.03, 0.90)},
            {"index": 11, "text": "冗余节点（可被邻节点替代）", "xytext": (0.46, 0.10)},
        ],
    )
    written += style.save(fig, outdir / NAMES[8])
    plt.close(fig)

    return written
