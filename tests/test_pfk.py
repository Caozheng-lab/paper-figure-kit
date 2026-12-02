"""pytest 用例：尺寸精度、模板可用性、字体配置。"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # 无显示环境（CI）也能跑

import numpy as np
import pytest
from PIL import Image

from pfk import fonts, gallery, plots, style


def test_presets_match_physical_width():
    assert style.get_preset("ieee-single").width == 3.5
    assert style.get_preset("ieee-double").width == 7.16
    # 14 cm 正文宽
    assert abs(style.get_preset("cn-thesis").width * 2.54 - 14) < 0.01


def test_figsize_helpers():
    assert style.figsize("ieee-single") == (3.5, style.get_preset("ieee-single").height)
    assert style.figsize("ieee-double", ratio=2)[1] == pytest.approx(7.16 / 2)


def test_unknown_preset_raises():
    with pytest.raises(KeyError):
        style.get_preset("nope")


def test_png_keeps_exact_width(tmp_path):
    """导出的 PNG 宽度必须严格等于物理预设，不能被 tight bbox 裁小。"""
    preset = style.apply("ieee-single")
    fig, ax = style.new_figure("ieee-single")
    ax.plot([0, 1], [0, 1])
    ax.set_xlabel("x")
    ax.set_ylabel("y")

    files = style.save(fig, tmp_path / "fig")
    png = tmp_path / "fig.png"
    assert png.exists() and (tmp_path / "fig.pdf").exists()

    width, _height = Image.open(png).size
    assert width == pytest.approx(preset.width * preset.dpi, abs=2)
    assert len(files) == 2


def test_line_with_band_returns_axes():
    style.apply("cn-thesis")
    x = np.arange(0, 21)
    y = 0.5 + 0.4 * (1 - np.exp(-x / 5))
    fig, ax = plots.line_with_band(x, {"GA": y}, {"GA": np.full_like(y, 0.01)},
                                   xlabel="代数", ylabel="覆盖率")
    assert ax.get_xlabel() == "代数"
    assert len(ax.lines) >= 2


def test_explicit_font_skips_autodetect():
    """显式指定字体时不依赖本机中文环境，CI 上也能过。"""
    style.apply("cn-thesis", font="DejaVu Sans")
    assert matplotlib.rcParams["font.sans-serif"][0] == "DejaVu Sans"
    assert matplotlib.rcParams["pdf.fonttype"] == 42


def test_gallery_generates_all_files(tmp_path):
    # CI 上没有中文字体时跳过（优先让测试在任何机器都能跑）
    if not fonts.available():
        pytest.skip("本机没有中文字体")
    files = gallery.build(tmp_path)
    assert len(files) == 16
    assert {p.suffix for p in files} == {".png", ".pdf"}
    for png in tmp_path.glob("*.png"):
        assert png.stat().st_size > 1000


def test_font_list_is_a_list():
    found = fonts.available()
    assert isinstance(found, list)
