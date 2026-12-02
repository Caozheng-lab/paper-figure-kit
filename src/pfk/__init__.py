"""paper-figure-kit：论文级图表工具箱。

三层能力，按需用：
    字体   fonts.setup()            跨平台中文字体自动探测
    尺寸   style.apply("ieee-single") 期刊/学位论文物理尺寸预设
    模板   plots.line_with_band()    8 类常用图，开箱即用
"""

__version__ = "0.2.0"

from . import fonts, plots, style  # noqa: F401
