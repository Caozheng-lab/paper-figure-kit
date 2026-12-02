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


def test_grouped_bar_handles_all_negative():
    style.apply("cn-thesis")
    fig, ax = plots.grouped_bar(["a", "b"], {"负值 A": [-1.0, -2.0], "负值 B": [-3.0, -4.0]})
    low, high = ax.get_ylim()
    assert low < -4.0
    assert high <= 0.0


def test_cjk_renders_without_missing_glyphs():
    """真正渲染一遍中文并捕获缺字警告，避免"测试通过但满屏方块"。"""
    import warnings

    if not fonts.available():
        pytest.skip("本机没有中文字体")

    style.apply("cn-thesis")
    fig, ax = style.new_figure("cn-thesis")
    ax.set_title("覆盖率对比")
    ax.set_xlabel("迭代代数")
    ax.text(0.5, 0.5, "中文渲染")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.canvas.draw()

    messages = [str(w.message) for w in caught]
    assert not any("missing from font" in m or "Glyph" in m for m in messages), messages


def test_font_list_is_a_list():
    found = fonts.available()
    assert isinstance(found, list)



def test_line_with_band_rejects_mismatched_lengths():
    style.apply("cn-thesis")
    with pytest.raises(ValueError, match="长度"):
        plots.line_with_band([0, 1, 2], {"GA": [0.1, 0.2]}, xlabel="x")


def test_grouped_bar_rejects_empty_series():
    style.apply("cn-thesis")
    with pytest.raises(ValueError, match="不能为空"):
        plots.grouped_bar(["A", "B"], {})


def test_scatter_fit_rejects_insufficient_or_nonfinite_data():
    style.apply("cn-thesis")
    with pytest.raises(ValueError):
        plots.scatter_fit([1.0, 1.0], [2.0, 3.0])
    with pytest.raises(ValueError, match="NaN"):
        plots.scatter_fit([0.0, 1.0, 2.0], [1.0, float("nan"), 3.0])
