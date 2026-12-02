"""pytest 用例：尺寸精度、模板可用性、字体配置。"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # 无显示环境（CI）也能跑

import numpy as np
import pytest
from PIL import Image

from pfk import fonts, gallery, plots, style


def _apply(preset: str = "cn-thesis", **kwargs):
    """优先用本机中文字体；没有就退回 DejaVu Sans，让逻辑用例在无中文字体的 CI 上也能跑。"""
    try:
        return style.apply(preset, **kwargs)
    except fonts.FontNotFoundError:
        return style.apply(preset, font="DejaVu Sans", **kwargs)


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
    preset = _apply("ieee-single")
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
    _apply("cn-thesis")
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
    _apply("cn-thesis")
    fig, ax = plots.grouped_bar(["a", "b"], {"负值 A": [-1.0, -2.0], "负值 B": [-3.0, -4.0]})
    low, high = ax.get_ylim()
    assert low < -4.0
    assert high <= 0.0


def test_cjk_renders_without_missing_glyphs():
    """真正渲染一遍中文并捕获缺字警告，避免"测试通过但满屏方块"。"""
    import warnings

    if not fonts.available():
        pytest.skip("本机没有中文字体")

    _apply("cn-thesis")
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
    _apply("cn-thesis")
    with pytest.raises(ValueError, match="长度"):
        plots.line_with_band([0, 1, 2], {"GA": [0.1, 0.2]}, xlabel="x")


def test_grouped_bar_rejects_empty_series():
    _apply("cn-thesis")
    with pytest.raises(ValueError, match="不能为空"):
        plots.grouped_bar(["A", "B"], {})


def test_scatter_fit_rejects_insufficient_or_nonfinite_data():
    _apply("cn-thesis")
    with pytest.raises(ValueError):
        plots.scatter_fit([1.0, 1.0], [2.0, 3.0])
    with pytest.raises(ValueError, match="NaN"):
        plots.scatter_fit([0.0, 1.0, 2.0], [1.0, float("nan"), 3.0])


def test_unknown_palette_raises_instead_of_falling_back():
    """拼错的配色要报错并列出可选值，不能悄悄退回默认配色。"""
    with pytest.raises(ValueError, match="可选"):
        style.apply("cn-thesis", palette="ookabe-ito")


def test_figsize_rejects_nonpositive_ratio_and_height():
    for kwargs in ({"ratio": 0}, {"ratio": -2}, {"height": 0.0}, {"height": float("nan")}):
        with pytest.raises(ValueError, match="正数"):
            style.figsize("ieee-single", **kwargs)


def test_heatmap_validates_matrix_and_labels():
    _apply("cn-thesis")
    with pytest.raises(ValueError, match="二维"):
        plots.heatmap([1.0, 2.0], ["a", "b"], ["r"])
    with pytest.raises(ValueError, match="列"):
        plots.heatmap([[1.0, 2.0]], ["a"], ["r"])
    with pytest.raises(ValueError, match="行"):
        plots.heatmap([[1.0, 2.0]], ["a", "b"], ["r", "r2"])
    with pytest.raises(ValueError, match="NaN"):
        plots.heatmap([[1.0, float("nan")]], ["a", "b"], ["r"])


def test_errorbar_line_validates_err_mapping():
    _apply("cn-thesis")
    with pytest.raises(ValueError, match="缺少"):
        plots.errorbar_line([0, 1], {"A": [1, 2]}, {"B": [0.1, 0.2]})
    with pytest.raises(ValueError, match="长度"):
        plots.errorbar_line([0, 1], {"A": [1, 2]}, {"A": [0.1]})
    with pytest.raises(ValueError, match="负值"):
        plots.errorbar_line([0, 1], {"A": [1, 2]}, {"A": [0.1, -0.2]})


def test_dual_axis_rejects_length_mismatch():
    _apply("ieee-double")
    with pytest.raises(ValueError, match="长度"):
        plots.dual_axis([0, 1, 2], {"a": [1, 2]}, {"b": [3, 4]})


def test_deployment_map_rejects_bad_shapes_and_indices():
    _apply("cn-thesis")
    with pytest.raises(ValueError, match="N×2"):
        plots.deployment_map([1, 2, 3], [[0, 0], [1, 1]], [0])
    with pytest.raises(ValueError, match="chosen"):
        plots.deployment_map([[0, 0], [1, 1]], [[0, 0], [1, 1]], [2])


def test_save_honours_explicit_suffix(tmp_path):
    _apply("ieee-single")
    fig, ax = style.new_figure("ieee-single")
    ax.plot([0, 1], [0, 1])
    files = style.save(fig, tmp_path / "only.pdf")
    assert len(files) == 1 and files[0].suffix == ".pdf"


def test_exported_pdf_embeds_font(tmp_path):
    """投稿要的是「PDF 里真的有字体文件」，不是 rcParams 写了 42。"""
    style.apply("ieee-single", font="DejaVu Sans")
    fig, ax = style.new_figure("ieee-single")
    ax.set_title("Coverage")
    ax.plot([0, 1], [0, 1])
    style.save(fig, tmp_path / "fd", formats=("pdf",))
    data = (tmp_path / "fd.pdf").read_bytes()
    assert data.startswith(b"%PDF")
    assert b"/FontFile2" in data or b"/FontFile3" in data


def test_doctor_reports_real_pdf_embedding(capsys):
    if not fonts.available():
        pytest.skip("本机没有中文字体")
    from pfk import cli

    assert cli.main(["doctor"]) == 0
    output = capsys.readouterr().out
    assert "[ OK ]" in output
    assert "已嵌入 TrueType 字体" in output

