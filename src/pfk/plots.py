"""8 类常用论文图模板。

每个函数都返回 (fig, ax)。模板负责「画布尺寸」与「图形内容」；
字体、字号、坐标轴样式属于全局 rcParams，请先调用一次 `style.apply(preset)`
（`pfk gallery` 内部已经这么做）。不调用也能出图，但中文可能缺字、字号是默认的 10 pt。
"""

from __future__ import annotations

import math
from typing import Mapping, Sequence, Union

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Circle

from . import style

# 注意：3.9 上 `Sequence[float] | np.ndarray` 在模块级求值会抛 TypeError
# （from __future__ import annotations 只对注解生效），必须用 typing.Union。
ArrayLike = Union[Sequence[float], np.ndarray]


def _vector(values: ArrayLike, name: str, *, min_size: int = 1) -> np.ndarray:
    """Convert plotting input to a finite, non-empty 1-D float array."""
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 1:
        raise ValueError(f"{name} 必须是一维数组，当前形状为 {arr.shape}")
    if arr.size < min_size:
        raise ValueError(f"{name} 至少需要 {min_size} 个数据点")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} 包含 NaN 或无穷值")
    return arr


def _matrix(values: ArrayLike, name: str) -> np.ndarray:
    """Convert plotting input to a finite, non-empty 2-D float array."""
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 2:
        raise ValueError(f"{name} 必须是二维矩阵（行 × 列），当前形状为 {arr.shape}")
    if arr.size == 0:
        raise ValueError(f"{name} 不能是空矩阵")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} 包含 NaN 或无穷值")
    return arr


def _points(values: ArrayLike, name: str) -> np.ndarray:
    """Convert plotting input to a finite, non-empty N×2 array of (x, y) points."""
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError(f"{name} 必须是 N×2 的 (x, y) 坐标数组，当前形状为 {arr.shape}")
    if arr.shape[0] == 0:
        raise ValueError(f"{name} 不能为空")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} 包含 NaN 或无穷值")
    return arr


def _colors() -> list[str]:
    return list(plt.rcParams["axes.prop_cycle"].by_key()["color"])


def _figure(ax: Axes | None, preset: str | style.Preset, **kwargs) -> tuple[Figure, Axes]:
    if ax is not None:
        return ax.figure, ax
    return style.new_figure(preset, **kwargs)


def line_with_band(
    x: ArrayLike,
    series: Mapping[str, ArrayLike],
    band: Mapping[str, ArrayLike] | None = None,
    *,
    xlabel: str = "",
    ylabel: str = "",
    title: str = "",
    preset: str | style.Preset = "cn-thesis",
    ax: Axes | None = None,
    mark_last: bool = True,
    band_alpha: float = 0.16,
    logy: bool = False,
) -> tuple[Figure, Axes]:
    """带误差带的折线图：收敛曲线、多次实验的均值±标准差。

    series: {图例名: y 数组}；band: {图例名: 标准差数组}，可选。
    """
    fig, ax = _figure(ax, preset)
    colors = _colors()
    x = _vector(x, "x")

    if not series:
        raise ValueError("series 不能为空")
    for i, (label, y) in enumerate(series.items()):
        color = colors[i % len(colors)]
        y = _vector(y, f"series[{label!r}]")
        if y.size != x.size:
            raise ValueError(f"series[{label!r}] 长度 {y.size} 与 x 长度 {x.size} 不一致")
        ax.plot(x, y, color=color, label=label)

        if band and label in band:
            s = _vector(band[label], f"band[{label!r}]")
            if s.size != x.size or np.any(s < 0):
                raise ValueError(f"band[{label!r}] 必须与 x 等长且不能包含负值")
            ax.fill_between(x, y - s, y + s, color=color, alpha=band_alpha, linewidth=0)

        if mark_last:
            ax.plot(x[-1], y[-1], "o", ms=3.2, color=color, clip_on=False)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)
    if logy:
        ax.set_yscale("log")
    ax.legend(loc="best")
    return fig, ax


def grouped_bar(
    categories: Sequence[str],
    series: Mapping[str, ArrayLike],
    *,
    xlabel: str = "",
    ylabel: str = "",
    title: str = "",
    preset: str | style.Preset = "cn-thesis",
    ax: Axes | None = None,
    value_fmt: str | None = "{:.3f}",
) -> tuple[Figure, Axes]:
    """分组柱状对比：两种算法 / 三个场景的指标对照。"""
    fig, ax = _figure(ax, preset)
    colors = _colors()
    n = len(series)
    if n == 0 or len(categories) == 0:
        raise ValueError("categories 和 series 均不能为空")
    width = 0.8 / n
    x = np.arange(len(categories))

    arrays = {label: _vector(values, f"series[{label!r}]") for label, values in series.items()}
    for label, values in arrays.items():
        if values.size != len(categories):
            raise ValueError(f"series[{label!r}] 长度 {values.size} 与 categories 长度 {len(categories)} 不一致")
    vmax = max([0.0] + [float(a.max()) for a in arrays.values() if a.size])
    vmin = min([0.0] + [float(a.min()) for a in arrays.values() if a.size])
    span = (vmax - vmin) or 1.0
    pad = span * 0.12

    for i, (label, values) in enumerate(arrays.items()):
        bars = ax.bar(
            x + (i - (n - 1) / 2) * width,
            values,
            width * 0.9,
            label=label,
            color=colors[i % len(colors)],
            edgecolor="white",
            linewidth=0.5,
        )
        if value_fmt:
            offset = span * 0.03
            for bar, value in zip(bars, values):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    value + (offset if value >= 0 else -offset),
                    value_fmt.format(value),
                    ha="center",
                    va="bottom" if value >= 0 else "top",
                    fontsize=plt.rcParams["font.size"] - 1.5,
                )

    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    # 全负值时 top 不能只是"最大值 * 1.14"，否则上下限会翻过来
    ax.set_ylim(
        vmin - (pad if vmin < 0 else 0),
        vmax + (pad if vmax > 0 else 0),
    )
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)
    ax.legend(loc="best")
    return fig, ax


def heatmap(
    matrix: ArrayLike,
    x_labels: Sequence[str],
    y_labels: Sequence[str],
    *,
    xlabel: str = "",
    ylabel: str = "",
    cbar_label: str = "",
    preset: str | style.Preset = "cn-thesis",
    ax: Axes | None = None,
    fmt: str = "{:.3f}",
    cmap: str | None = None,
    vmin: float | None = None,
    vmax: float | None = None,
) -> tuple[Figure, Axes]:
    """参数敏感性热力图（如 pm × pdf 网格）。"""
    fig, ax = _figure(ax, preset)
    data = _matrix(matrix, "matrix")
    if len(x_labels) != data.shape[1]:
        raise ValueError(f"x_labels 有 {len(x_labels)} 个，但矩阵有 {data.shape[1]} 列")
    if len(y_labels) != data.shape[0]:
        raise ValueError(f"y_labels 有 {len(y_labels)} 个，但矩阵有 {data.shape[0]} 行")
    if vmin is not None and vmax is not None and vmin >= vmax:
        raise ValueError(f"vmin 必须小于 vmax，当前 vmin={vmin}、vmax={vmax}")

    image = ax.imshow(
        data,
        cmap=cmap or plt.rcParams["image.cmap"],
        aspect="auto",
        vmin=vmin,
        vmax=vmax,
    )
    ax.set_xticks(np.arange(len(x_labels)))
    ax.set_yticks(np.arange(len(y_labels)))
    ax.set_xticklabels(x_labels)
    ax.set_yticklabels(y_labels)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    colorbar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.03)
    ax.grid(False)  # 热力图上叠网格线会干扰读数
    if cbar_label:
        colorbar.set_label(cbar_label)
    colorbar.outline.set_linewidth(0.6)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            value = data[i, j]
            # 文字颜色跟着 cmap 的实际亮度走，换配色也不会出现白字压浅色块
            rgba = image.cmap(image.norm(value))
            luminance = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            ax.text(
                j,
                i,
                fmt.format(value),
                ha="center",
                va="center",
                fontsize=plt.rcParams["font.size"] - 1,
                color="white" if luminance < 0.55 else "#333333",
            )

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    return fig, ax


def dual_axis(
    x: ArrayLike,
    left: Mapping[str, ArrayLike],
    right: Mapping[str, ArrayLike],
    *,
    xlabel: str = "",
    left_label: str = "",
    right_label: str = "",
    title: str = "",
    preset: str | style.Preset = "cn-thesis",
    ax: Axes | None = None,
) -> tuple[Figure, Axes]:
    """双 y 轴：左边看覆盖率，右边看耗时/节点数这类不同量纲的指标。"""
    fig, ax = _figure(ax, preset)
    colors = _colors()
    x = _vector(x, "x")
    if not left and not right:
        raise ValueError("left 和 right 至少要有一个系列")

    for name, mapping in (("left", left), ("right", right)):
        for label, y in mapping.items():
            arr = _vector(y, f"{name}[{label!r}]")
            if arr.size != x.size:
                raise ValueError(f"{name}[{label!r}] 长度 {arr.size} 与 x 长度 {x.size} 不一致")

    twin = ax.twinx()
    handles = []

    for i, (label, y) in enumerate(left.items()):
        h, = ax.plot(x, np.asarray(y, float), color=colors[i % len(colors)], label=label)
        handles.append(h)
    ax.set_ylabel(left_label)

    offset = len(left)
    for i, (label, y) in enumerate(right.items()):
        h, = twin.plot(
            x,
            np.asarray(y, float),
            color=colors[(offset + i) % len(colors)],
            linestyle="--",
            label=label,
        )
        handles.append(h)
    twin.set_ylabel(right_label)

    ax.set_xlabel(xlabel)
    if title:
        ax.set_title(title)

    labels = [h.get_label() for h in handles]
    ax.legend(handles, labels, loc="upper left")
    return fig, ax


def errorbar_line(
    x: ArrayLike,
    series: Mapping[str, ArrayLike],
    err: Mapping[str, ArrayLike],
    *,
    xlabel: str = "",
    ylabel: str = "",
    title: str = "",
    preset: str | style.Preset = "ieee-single",
    ax: Axes | None = None,
    capsize: float = 2.0,
) -> tuple[Figure, Axes]:
    """带误差棒的折线：小样本实验、多种方法横向对比。"""
    fig, ax = _figure(ax, preset)
    colors = _colors()
    x = _vector(x, "x")

    if not series:
        raise ValueError("series 不能为空")
    missing = [label for label in series if label not in err]
    if missing:
        raise ValueError("err 里缺少这些系列的误差数据：%s" % "、".join(repr(m) for m in missing))

    for i, (label, y) in enumerate(series.items()):
        y = _vector(y, f"series[{label!r}]")
        e = _vector(err[label], f"err[{label!r}]")
        if y.size != x.size:
            raise ValueError(f"series[{label!r}] 长度 {y.size} 与 x 长度 {x.size} 不一致")
        if e.size != x.size:
            raise ValueError(f"err[{label!r}] 长度 {e.size} 与 x 长度 {x.size} 不一致")
        if np.any(e < 0):
            raise ValueError(f"err[{label!r}] 不能包含负值")
        ax.errorbar(
            x,
            y,
            yerr=e,
            fmt="-o",
            ms=3.2,
            lw=plt.rcParams["lines.linewidth"],
            capsize=capsize,
            elinewidth=0.7,
            color=colors[i % len(colors)],
            label=label,
        )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)
    ax.legend(loc="best")
    return fig, ax


def grid_subplots(
    nrows: int,
    ncols: int,
    *,
    preset: str | style.Preset = "ieee-double",
    width_scale: float = 1.0,
    height: float | None = None,
    sharex: bool = False,
    sharey: bool = False,
    **subplots_kw,
) -> tuple[Figure, np.ndarray]:
    """多子图：一次建好，返回展平后的 axes 数组。"""
    if int(nrows) < 1 or int(ncols) < 1:
        raise ValueError(f"nrows / ncols 必须 ≥ 1，当前为 {nrows} × {ncols}")
    if not math.isfinite(float(width_scale)) or float(width_scale) <= 0:
        raise ValueError(f"width_scale 必须是有限正数，当前为 {width_scale!r}")
    p = style.get_preset(preset)
    width = p.width * width_scale
    height = style._positive(height, "height") if height is not None else p.height * nrows * 0.85
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(width, height),
        layout="constrained",
        sharex=sharex,
        sharey=sharey,
        **subplots_kw,
    )
    return fig, np.atleast_1d(axes).ravel()


def scatter_fit(
    x: ArrayLike,
    y: ArrayLike,
    *,
    xlabel: str = "",
    ylabel: str = "",
    degree: int = 1,
    preset: str | style.Preset = "cn-thesis",
    ax: Axes | None = None,
    note: str | None = None,
    marker_alpha: float = 0.7,
) -> tuple[Figure, Axes]:
    """散点 + 拟合线 + R² 注记：相关性分析一张图说清。"""
    fig, ax = _figure(ax, preset)
    colors = _colors()
    x = _vector(x, "x", min_size=degree + 1)
    y = _vector(y, "y", min_size=degree + 1)
    if x.size != y.size:
        raise ValueError(f"x 长度 {x.size} 与 y 长度 {y.size} 不一致")
    if not isinstance(degree, int) or degree < 1 or degree >= x.size:
        raise ValueError("degree 必须是正整数且小于数据点数量")
    if np.unique(x).size <= degree:
        raise ValueError("x 的不同取值数量必须大于拟合阶数")

    ax.scatter(x, y, s=16, alpha=marker_alpha, color=colors[0], edgecolor="none", label="样本")

    coef = np.polyfit(x, y, degree)
    xx = np.linspace(x.min(), x.max(), 200)
    ax.plot(xx, np.polyval(coef, xx), color=colors[1], lw=1.2, label="拟合曲线")

    fitted = np.polyval(coef, x)
    ss_res = float(((y - fitted) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else 1.0

    if note is None:
        if degree == 1:
            note = f"y = {coef[0]:.3f}x {coef[1]:+.3f}\n$R^2$ = {r2:.3f}"
        else:
            note = f"{degree} 阶拟合\n$R^2$ = {r2:.3f}"

    ax.text(
        0.04,
        0.95,
        note,
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=plt.rcParams["font.size"] - 1,
        bbox=dict(facecolor="white", edgecolor="#cccccc", linewidth=0.5, alpha=0.92, pad=3),
    )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="lower right")
    return fig, ax


def deployment_map(
    candidates: ArrayLike,
    grid: ArrayLike,
    chosen: Sequence[int],
    *,
    reach: float = 3.2,
    xlabel: str = "",
    ylabel: str = "",
    title: str = "",
    preset: str | style.Preset = "cn-thesis",
    ax: Axes | None = None,
    annotations: Sequence[Mapping[str, object]] | None = None,
) -> tuple[Figure, Axes]:
    """部署示意图：候选位置 + 已选节点 + 感知半径 + 中文标注。

    annotations 例：[{"index": 12, "text": "最优节点", "xytext": (0.7, 0.85)}]
    """
    fig, ax = _figure(ax, preset)
    colors = _colors()
    cand = _points(candidates, "candidates")
    pts = _points(grid, "grid")
    picked = np.atleast_1d(np.asarray(chosen, dtype=int))
    if picked.size == 0:
        raise ValueError("chosen 不能为空")
    if picked.min() < 0 or picked.max() >= len(cand):
        raise ValueError(f"chosen 索引必须在 0~{len(cand) - 1} 之间，当前为 {picked.min()}~{picked.max()}")
    if not math.isfinite(float(reach)) or float(reach) <= 0:
        raise ValueError(f"reach 必须是有限正数，当前为 {reach!r}")

    ax.scatter(pts[:, 0], pts[:, 1], s=9, marker="s", color="#cfcfcf", linewidth=0, label="监测点")
    ax.scatter(
        cand[:, 0], cand[:, 1], s=36, facecolor="white",
        edgecolor=colors[1], linewidth=0.9, label="候选位置", zorder=2,
    )

    for idx in picked:
        ax.add_patch(
            Circle(cand[idx], reach, facecolor=colors[0], alpha=0.10, linewidth=0, clip_on=True)
        )
    ax.scatter(
        cand[picked, 0], cand[picked, 1], s=44, color=colors[0],
        edgecolor="white", linewidth=0.7, label="已部署节点", zorder=3,
    )

    ax.set_xlim(cand[:, 0].min() - 0.8, cand[:, 0].max() + 0.8)
    ax.set_ylim(cand[:, 1].min() - 0.8, cand[:, 1].max() + 0.8)

    for item in annotations or []:
        ax.annotate(
            str(item["text"]),
            xy=tuple(cand[int(item["index"])]),
            xytext=item.get("xytext"),
            textcoords="axes fraction",
            fontsize=plt.rcParams["font.size"] - 1,
            arrowprops=dict(arrowstyle="->", lw=0.7, color="#555555", shrinkB=4),
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.5),
        )

    ax.set_aspect("equal")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False)
    return fig, ax
