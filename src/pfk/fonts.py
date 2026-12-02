"""跨平台中文字体探测与注册。

matplotlib 默认字体不含汉字，中文标签会渲染成方块（tofu）。
本模块负责：在系统里找到可用的中文字体 → 注册进 matplotlib → 失败时给出可执行的修复建议。
"""

from __future__ import annotations

import os
import platform
from pathlib import Path
from typing import Optional

from matplotlib import font_manager, rcParams

# 以家族名匹配（不依赖具体路径），覆盖 Windows / macOS / Linux 常见中文字体
KNOWN_NAMES: tuple[str, ...] = (
    "Microsoft YaHei",
    "Microsoft YaHei UI",
    "SimHei",
    "SimSun",
    "KaiTi",
    "FangSong",
    "DengXian",
    "PingFang SC",
    "PingFang TC",
    "Hiragino Sans GB",
    "Heiti SC",
    "STHeiti",
    "Songti SC",
    "Noto Sans CJK SC",
    "Noto Serif CJK SC",
    "Noto Sans SC",
    "Noto Serif SC",
    "Source Han Sans SC",
    "Source Han Sans CN",
    "Source Han Serif SC",
    "WenQuanYi Micro Hei",
    "WenQuanYi Zen Hei",
    "Droid Sans Fallback",
    "AR PL UMing CN",
    "Alibaba PuHuiTi",
    "HarmonyOS Sans SC",
    # Linux 上 fonts-noto-cjk 只给一个 .ttc 合集，matplotlib 读合集只认第 0 个字面，
    # 家族名会落成 JP；字形是全球统一码，简繁日韩只是字形变体，先能用再谈偏好。
    "Noto Sans CJK JP",
    "Noto Sans CJK KR",
    "Noto Sans CJK TC",
    "Noto Sans CJK HK",
    "Noto Serif CJK JP",
)

# 家族名没命中时，按文件名兜底
_FILE_CANDIDATES: tuple[tuple[str, str], ...] = (
    ("Microsoft YaHei", "msyh.ttc"),
    ("Microsoft YaHei", "msyhbd.ttc"),
    ("SimHei", "simhei.ttf"),
    ("SimSun", "simsun.ttc"),
    ("KaiTi", "simkai.ttf"),
    ("DengXian", "Deng.ttf"),
    ("PingFang SC", "PingFang.ttc"),
    ("Hiragino Sans GB", "Hiragino Sans GB.ttc"),
    ("Songti SC", "Songti.ttc"),
    ("STHeiti", "STHeiti Light.ttc"),
    ("Noto Sans CJK SC", "NotoSansCJK-Regular.ttc"),
    ("Noto Sans CJK SC", "NotoSansCJKsc-Regular.otf"),
    ("Source Han Sans SC", "SourceHanSansSC-Regular.otf"),
    ("WenQuanYi Micro Hei", "wqy-microhei.ttc"),
)

_HELP = """没有找到任何可用的中文字体。

三种修复方式，任选其一：
1. Windows：安装「微软雅黑」（系统自带，通常已存在）
2. 下载思源黑体（免费开源）：
   https://github.com/adobe-fonts/source-han-sans/releases
   解压后把 .otf 双击安装，或复制到用户字体目录
3. 临时指定字体文件：
   pfk fonts --add "D:/fonts/SourceHanSansSC-Regular.otf"
"""


class FontNotFoundError(RuntimeError):
    """系统里没有可用中文字体，或指定的字体不存在。"""


def _font_dirs() -> list[Path]:
    """各平台常见字体目录（只返回真实存在的）。"""
    system = platform.system()
    candidates: list[Path] = []

    if system == "Windows":
        windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
        candidates += [
            windir / "Fonts",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts",
        ]
    elif system == "Darwin":
        candidates += [
            Path("/System/Library/Fonts"),
            Path("/Library/Fonts"),
            Path.home() / "Library" / "Fonts",
        ]
    else:
        candidates += [
            Path("/usr/share/fonts"),
            Path("/usr/local/share/fonts"),
            # Debian/Ubuntu 的字体包通常放进子目录，顶层只有一个空的 /usr/share/fonts
            Path("/usr/share/fonts/opentype/noto"),
            Path("/usr/share/fonts/truetype/noto"),
            Path("/usr/share/fonts/opentype"),
            Path("/usr/share/fonts/truetype"),
            Path.home() / ".fonts",
            Path.home() / ".local" / "share" / "fonts",
        ]

    return [p for p in candidates if p.exists()]


def _registered_families() -> dict[str, Path]:
    """matplotlib 已注册字体中，家族名属于常见中文体的那些。"""
    found: dict[str, Path] = {}
    for entry in font_manager.fontManager.ttflist:
        if entry.name in KNOWN_NAMES and entry.name not in found:
            found[entry.name] = Path(entry.fname)
    return found


def _register_file(path: Path) -> Optional[str]:
    """把字体文件注册进 matplotlib，返回它的家族名。"""
    try:
        font_manager.fontManager.addfont(str(path))
    except Exception:  # 字体文件损坏 / 格式不支持
        return None

    target = str(path).casefold()
    for entry in font_manager.fontManager.ttflist:
        if str(entry.fname).casefold() == target:
            return entry.name
    return None


def _locate_font_file(filename: str) -> Optional[Path]:
    """在字体目录里按文件名找文件，允许向下两级（Debian 包常放在 .../opentype/noto/）。"""
    for directory in _font_dirs():
        direct = directory / filename
        if direct.exists():
            return direct
        for pattern in (f"*/{filename}", f"*/*/{filename}"):
            for hit in directory.glob(pattern):
                if hit.is_file():
                    return hit
    return None


def find(preferred: Optional[str] = None) -> tuple[str, Optional[Path]]:
    """找一款可用中文字体，返回 (家族名, 文件路径)。

    preferred 可以是家族名（如 "SimHei"），也可以是字体文件路径。
    """
    if preferred:
        family = _registered_families().get(preferred)
        if family:
            return preferred, family

        # 显式指定的也可能是不含中文的字体（比如英文论文统一用 Times），照办
        for entry in font_manager.fontManager.ttflist:
            if entry.name == preferred:
                return preferred, Path(entry.fname)

        path = Path(preferred)
        if path.exists():
            name = _register_file(path)
            if name:
                return name, path
        raise FontNotFoundError(f"指定的字体 {preferred!r} 不存在或无法加载。\n\n{_HELP}")

    # 1）先查 matplotlib 已注册的字体，按 KNOWN_NAMES 的偏好顺序挑
    #    （ttflist 的遍历顺序不可控，直接迭代会把宋体当成首选）
    registered = _registered_families()
    for name in KNOWN_NAMES:
        if name in registered:
            return name, registered[name]

    # 2）再按各平台字体目录 + 常见文件名兜底
    for name, filename in _FILE_CANDIDATES:
        path = _locate_font_file(filename)
        if path is not None:
            registered = _register_file(path)
            if registered:
                return registered, path

    raise FontNotFoundError(_HELP)


def available() -> list[str]:
    """当前环境可用的中文字体家族名（按 KNOWN_NAMES 顺序）。"""
    found = _registered_families()
    return [name for name in KNOWN_NAMES if name in found]


def setup(preferred: Optional[str] = None) -> str:
    """设置 matplotlib 全局中文字体，返回选中的家族名。

    同时关闭 unicode 负号问题、打开 PDF/PS 字体嵌入（投稿要求）。
    """
    family, _ = find(preferred)

    rcParams["font.family"] = "sans-serif"
    rcParams["font.sans-serif"] = [family] + [
        name for name in rcParams["font.sans-serif"] if name != family
    ]
    rcParams["axes.unicode_minus"] = False
    rcParams["pdf.fonttype"] = 42   # TrueType，字体会嵌入 PDF
    rcParams["ps.fonttype"] = 42
    rcParams["mathtext.fontset"] = "dejavusans"

    return family


def add_file(path: str | Path) -> str:
    """手动注册一个字体文件，返回家族名并立即启用。"""
    p = Path(path).expanduser()
    if not p.exists():
        raise FontNotFoundError(f"字体文件不存在：{p}")
    name = _register_file(p)
    if not name:
        raise FontNotFoundError(f"无法解析字体文件：{p}")
    return setup(name)


def describe() -> dict[str, object]:
    """环境诊断信息，pfk doctor 用。"""
    return {
        "platform": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "known_fonts": available(),
        "current_sans": list(rcParams["font.sans-serif"][:3]),
        "pdf_fonttype": rcParams["pdf.fonttype"],
        "font_dirs": [str(p) for p in _font_dirs()],
    }
