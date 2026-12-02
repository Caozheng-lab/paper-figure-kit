"""命令行入口：pfk fonts / gallery / doctor / presets。"""

from __future__ import annotations

import argparse
import sys
import warnings

import matplotlib

matplotlib.use("Agg")  # 无 GUI（服务器 / 远程 / 精简 Python）也能出图

import matplotlib.pyplot as plt  # noqa: E402

from . import __version__, fonts, gallery, style  # noqa: E402


def _cmd_fonts(args: argparse.Namespace) -> int:
    if args.add:
        family = fonts.add_file(args.add)
        print(f"已注册并启用：{family}")
        return 0

    names = fonts.available()
    if not names:
        print("没有检测到中文字体。运行 `pfk doctor` 查看修复建议。")
        return 1

    current = fonts.setup()
    print(f"可用中文字体 {len(names)} 款：")
    for name in names:
        print(f"  {'*' if name == current else ' '} {name}")
    print(f"\n当前使用：{current}")
    return 0


def _cmd_gallery(args: argparse.Namespace) -> int:
    written = gallery.build(args.out, seed=args.seed)
    print(f"已生成 {len(written)} 个文件，输出目录：{args.out}")
    for path in written:
        print(f"  {path}")
    return 0


def _cmd_doctor(_: argparse.Namespace) -> int:
    try:
        fonts.setup()
    except fonts.FontNotFoundError:
        pass

    info = fonts.describe()
    print("环境诊断")
    print(f"  平台        : {info['platform']}")
    print(f"  Python      : {info['python']}")
    print(f"  中文字体数  : {len(info['known_fonts'])}")
    print(f"  当前 sans   : {info['current_sans']}")
    print(f"  PDF 字体类型: {info['pdf_fonttype']}（42 = TrueType，已嵌入）")

    if not info["known_fonts"]:
        print("\n[FAIL] 没找到中文字体，中文会渲染成方块。")
        print(fonts._HELP)
        return 1

    # 真正画一遍，捕获 matplotlib 的缺字警告
    style.apply("cn-thesis")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig = plt.figure(figsize=(3.2, 1.0))
        fig.text(0.03, 0.55, "中文渲染测试：覆盖率 ±0.5%，$R^2$=0.98", fontsize=9)
        fig.canvas.draw()
        missing = [
            str(item.message)
            for item in caught
            if "Glyph" in str(item.message) or "missing from font" in str(item.message)
        ]
        plt.close(fig)

    if missing:
        print(f"\n[FAIL] 渲染时有 {len(missing)} 处缺字：")
        for msg in missing[:3]:
            print(f"  {msg}")
        return 1

    print("\n[ OK ] 中文渲染正常，字体已嵌入 PDF。")
    print("提示：投稿前用 `style.save(fig, 'fig')` 会同时输出 300 dpi PNG 与矢量 PDF。")
    return 0


def _cmd_presets(_: argparse.Namespace) -> int:
    print("尺寸预设（宽度按投稿要求定，字号随之联动）")
    for key, preset in style.PRESETS.items():
        print(f"  {key:<12} {preset.width:.2f} in × {preset.height:.2f} in  {preset.base_font:>4.1f} pt  {preset.label}")
    print("\n配色：", "、".join(style.PALETTES))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pfk",
        description="论文级图表工具箱：中文字体 + 物理尺寸 + 8 类图模板",
    )
    parser.add_argument("-v", "--version", action="version", version=f"pfk {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    p_fonts = sub.add_parser("fonts", help="列出可用中文字体")
    p_fonts.add_argument("--add", metavar="PATH", help="手动注册一个字体文件并启用")
    p_fonts.set_defaults(func=_cmd_fonts)

    p_gallery = sub.add_parser("gallery", help="生成 8 张示例图")
    p_gallery.add_argument("--out", default="figures", help="输出目录（默认 figures）")
    p_gallery.add_argument("--seed", type=int, default=42, help="随机种子")
    p_gallery.set_defaults(func=_cmd_gallery)

    p_doctor = sub.add_parser("doctor", help="环境自检：字体 / 缺字 / PDF 嵌入")
    p_doctor.set_defaults(func=_cmd_doctor)

    p_preset = sub.add_parser("presets", help="列出尺寸预设与配色")
    p_preset.set_defaults(func=_cmd_presets)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
