"""期刊与学位论文的物理尺寸预设。

关键点：图的宽度应该按投稿要求来定，而不是凭感觉调 figsize。
本模块把「单栏 3.5 in」「双栏 7.16 in」「毕设正文宽 14 cm」变成预设，
字号、线宽、留白随之联动，保证插图缩放到 100% 时字还是这么大。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from cycler import cycler
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.figure import Figure
from matplotlib.axes import Axes

from . import fonts


@dataclass(frozen=True)
class Preset:
    key: str
    label: str
    width: float       # 英寸（1 in = 2.54 cm）
    height: float
    base_font: float   # pt
    linewidth: float = 0.9
    dpi: int = 300


PRESETS: dict[str, Preset] = {
    "cn-thesis": Preset(
        "cn-thesis",
        "国内学位论文 / 课程报告（正文宽 14 cm，五号字 10.5 pt）",
        width=14 / 2.54,
        height=3.6,
        base_font=10.5,
    ),
    "ieee-single": Preset(
        "ieee-single",
        "IEEE 单栏（3.5 in，8 pt）",
        width=3.5,
        height=2.4,
        base_font=8.0,
        linewidth=0.8,
    ),
    "ieee-double": Preset(
        "ieee-double",
        "IEEE 双栏通栏（7.16 in，9 pt）",
        width=7.16,
        height=2.6,
        base_font=9.0,
        linewidth=0.8,
    ),
    "slide-16x9": Preset(
        "slide-16x9",
        "答辩 PPT 全屏（16:9，18 pt）",
        width=13.333,
        height=7.5,
        base_font=18.0,
        linewidth=1.4,
        dpi=200,
    ),
}

PALETTES: dict[str, list[str]] = {
    # Okabe-Ito：对色盲友好，印刷也不易糊在一起
    "okabe-ito": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000"],
    "muted": ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3", "#937860"],
    "mono": ["#1a1a1a", "#555555", "#8c8c8c", "#bdbdbd"],
}


def get_preset(name: str | Preset = "cn-thesis") -> Preset:
    if isinstance(name, Preset):
        return name
    if name not in PRESETS:
        raise KeyError(f"未知预设 {name!r}，可选：{', '.join(PRESETS)}")
    return PRESETS[name]


def apply(
    preset: str | Preset = "cn-thesis",
    palette: str = "okabe-ito",
    *,
    font: str | None = None,
    grid: bool = True,
    despine: bool = True,
    tight: bool = False,
) -> Preset:
    """应用一整套样式：中文字体 + 物理尺寸 + 字号 + 配色。

    在画图前调用一次即可，返回所用预设，方便后续取 figsize。
    tight=True 会裁掉多余留白，但导出宽度就不再严格等于预设宽度。
    """
    p = get_preset(preset)
    if palette not in PALETTES:
        raise ValueError(f"未知配色 {palette!r}，可选：{', '.join(PALETTES)}")
    fonts.setup(font)

    rcParams.update(
        {
            "figure.figsize": (p.width, p.height),
            "figure.dpi": 120,
            "savefig.dpi": p.dpi,
            # 关键：默认不裁剪。投稿要求 3.5 in 宽，裁剪后就不是 3.5 in 了
            "savefig.bbox": "tight" if tight else None,
            "savefig.pad_inches": 0.02,
            "font.size": p.base_font,
            "axes.titlesize": p.base_font + 1,
            "axes.labelsize": p.base_font,
            "xtick.labelsize": p.base_font - 1,
            "ytick.labelsize": p.base_font - 1,
            "legend.fontsize": p.base_font - 1,
            "legend.frameon": False,
            "legend.handlelength": 1.6,
            "legend.borderaxespad": 0.3,
            "lines.linewidth": p.linewidth,
            "lines.markersize": 4,
            "axes.linewidth": p.linewidth,
            "axes.grid": grid,
            "axes.axisbelow": True,
            "axes.spines.top": not despine,
            "axes.spines.right": not despine,
            "grid.linewidth": 0.5,
            "grid.alpha": 0.35,
            "grid.linestyle": ":",
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.major.size": 3,
            "ytick.major.size": 3,
            "xtick.major.width": p.linewidth,
            "ytick.major.width": p.linewidth,
            "axes.prop_cycle": cycler(color=PALETTES[palette]),
            "image.cmap": "YlGnBu",
        }
    )

    # 投稿硬要求：PDF 里字体必须嵌入，否则会被退稿
    rcParams["pdf.fonttype"] = 42
    rcParams["ps.fonttype"] = 42

    return p


def _positive(value: float | int, name: str) -> float:
    """校验正数入参，错误信息带出实际值和期望范围。"""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} 必须是数字，当前为 {value!r}") from None
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{name} 必须是有限正数（> 0），当前为 {value!r}")
    return number


def figsize(
    preset: str | Preset = "cn-thesis",
    *,
    height: float | None = None,
    ratio: float | None = None,
) -> tuple[float, float]:
    """取预设宽度，按需覆盖高度或按宽高比算高度。

    height 优先于 ratio；两者都必须是有限正数，否则直接报错而不是静默忽略。
    """
    p = get_preset(preset)
    if height is not None:
        height = _positive(height, "height")
    elif ratio is not None:
        height = p.width / _positive(ratio, "ratio")
    else:
        height = p.height
    return (p.width, height)


def new_figure(
    preset: str | Preset = "cn-thesis",
    nrows: int = 1,
    ncols: int = 1,
    *,
    height: float | None = None,
    ratio: float | None = None,
    sharex: bool = False,
    sharey: bool = False,
) -> tuple[Figure, Axes | Sequence[Axes]]:
    """按预设尺寸建画布，默认 constrained 布局（不用手动 tight_layout）。"""
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=figsize(preset, height=height, ratio=ratio),
        layout="constrained",
        sharex=sharex,
        sharey=sharey,
    )
    return fig, axes


def save(
    fig: Figure,
    path: str | Path,
    *,
    formats: Iterable[str] = ("png", "pdf"),
    dpi: int | None = None,
    transparent: bool = False,
    tight: bool | None = None,
) -> list[Path]:
    """保存图：默认同时出 PNG（预览）+ PDF（投稿矢量）。

    path 给 stem（不带后缀）时按 formats 逐个写；带后缀时只写该格式。
    tight=None 跟随全局设置（默认不裁剪，保证物理尺寸精确）；
    tight=False 即使全局开了裁剪也强制保持画布尺寸。
    """
    target = Path(path)
    written: list[Path] = []

    if target.suffix.lower().lstrip(".") in {"png", "pdf", "svg", "jpg", "jpeg", "tif", "tiff", "eps"}:
        targets = [target]
    else:
        targets = [target.with_suffix(f".{fmt}") for fmt in formats]

    for t in targets:
        t.parent.mkdir(parents=True, exist_ok=True)
        bbox = "tight" if tight else (None if tight is False else rcParams["savefig.bbox"])
        fig.savefig(
            t,
            dpi=dpi if dpi is not None else rcParams["savefig.dpi"],
            transparent=transparent,
            bbox_inches=bbox,
        )
        written.append(t)

    return written
