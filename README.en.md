# paper-figure-kit

[![tests](https://github.com/Caozheng-lab/paper-figure-kit/actions/workflows/test.yml/badge.svg)](https://github.com/Caozheng-lab/paper-figure-kit/actions/workflows/test.yml)
[![python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)

**[中文](README.md)** | English

**Publication-ready matplotlib figures: CJK font autodetection, journal-correct physical sizes, 8 plot templates.**

If you write papers with matplotlib, three things usually go wrong: Chinese/Japanese/Korean labels render as tofu boxes, figure widths don't match the journal's column spec, and every new plot needs its own `rcParams` ritual. This kit fixes all three: one `style.apply()` sets fonts, exact figure size in inches, matching font sizes and line widths — then eight template functions take your data and return a ready-to-export figure.

![8 templates overview](docs/overview.png)

> All eight figures above are produced by a single `pfk gallery` run from fixed-seed synthetic data. Swap in your own data.

## What it solves

| Pain | Usual workaround | Here |
|---|---|---|
| CJK labels become boxes | Copy `rcParams['font.sans-serif'] = ['SimHei']` everywhere, breaks on another machine | Cross-platform font discovery, with actionable fix instructions when nothing is found |
| Figure width rejected by the journal | Trial-and-error `figsize`, scaled at paste time anyway | Presets: `ieee-single` (3.5 in), `ieee-double` (7.16 in), `cn-thesis` (14 cm) |
| Fonts not embedded in PDF | Submission system complains "fonts not embedded" | `pdf.fonttype = 42` by default — TrueType embedded |
| Width silently trimmed | `bbox_inches="tight"` turns 3.5 in into ~3.36 in | No tight cropping by default: exported width equals the preset |
| Rewriting boilerplate per plot | Copy-pasting old scripts | 8 template functions, data in, figure out |

## Install

Not on PyPI yet — install straight from GitHub (requires `git`):

```bash
pip install "paper-figure-kit @ git+https://github.com/Caozheng-lab/paper-figure-kit.git"
```

For development:

```bash
git clone https://github.com/Caozheng-lab/paper-figure-kit.git
cd paper-figure-kit
pip install -e ".[dev]"
```

Then sanity-check the environment (it really renders CJK text and catches missing-glyph warnings):

```bash
pfk doctor
```

`[ OK ]` means fonts are found and embedded.

## Three steps to a figure

```python
import numpy as np
from pfk import plots, style

style.apply("ieee-single")      # 1. size preset (fonts, sizes, palette follow)

x = np.arange(0, 201)
y = 0.62 + 0.375 * (1 - np.exp(-x / 11))
band = 0.02 * np.exp(-x / 45) + 0.004

fig, ax = plots.line_with_band( # 2. template + your data
    x, {"GA": y}, {"GA": band},
    xlabel="Generation", ylabel="Coverage",
)

style.save(fig, "figures/convergence")   # 3. 300 dpi PNG + vector PDF
```

## Size presets

Width comes from the venue spec; font sizes are "as printed at 100%" — never rescale afterwards.

| Preset | Canvas | Base font | Use |
|---|---|---|---|
| `cn-thesis` | 5.51 × 3.60 in (14 cm text width) | 10.5 pt | Chinese thesis / course report |
| `ieee-single` | 3.50 × 2.40 in | 8 pt | IEEE single column |
| `ieee-double` | 7.16 × 2.60 in | 9 pt | IEEE double column |
| `slide-16x9` | 13.33 × 7.50 in | 18 pt | Slides |

Three palettes: `okabe-ito` (colour-blind safe, default), `muted`, `mono`.

### Widths are actually exact

Most templates default to `savefig.bbox="tight"`, which trims whitespace — the PNG looks fuller but is no longer 3.5 in wide, and the font size stops matching the caption once it lands in LaTeX or Word.

This kit does **not** crop by default:

```python
preset = style.apply("ieee-single")   # 3.5 × 2.4 in, 8 pt
fig, ax = style.new_figure("ieee-single")
...
style.save(fig, "fig1")               # 300 dpi -> exactly 1050 px wide
```

`1050 px ÷ 300 dpi = 3.5 in`, exactly. Opt into cropping with `style.apply(..., tight=True)` or `style.save(..., tight=True)` when you really want it — and check the resulting width yourself.

## Eight templates

| Function | What it draws |
|---|---|
| `line_with_band` | mean ± std band — convergence curves, repeated runs |
| `grouped_bar` | grouped bars with value labels |
| `heatmap` | parameter sensitivity grid with in-cell values |
| `dual_axis` | two y-axes, different units on one plot |
| `errorbar_line` | line with error bars, small-sample comparisons |
| `grid_subplots` | 2×2 / n×m panels |
| `scatter_fit` | scatter + fitted line + R² annotation |
| `deployment_map` | node deployment sketch with sensing radii and labels |

Regenerate everything with:

```bash
pfk gallery --out figures
```

Each figure ships as `.png` (preview) and `.pdf` (vector, for submission).

## CLI

```bash
pfk fonts                 # list CJK fonts found on this machine (* = in use)
pfk fonts --add FONT.otf  # register a font file and switch to it
pfk gallery --out figures # regenerate the 8 examples
pfk presets               # list size presets and palettes
pfk doctor                # environment check: fonts / glyphs / PDF embedding
```

## Use just one layer

```python
# fonts only
from pfk import fonts
fonts.setup("SimHei")

# sizes only
from pfk import style
figsize = style.figsize("ieee-double", ratio=16 / 9)   # (width_in, height_in)

# templates only (you keep control of rcParams)
from pfk import plots
fig, ax = plots.heatmap(matrix, x_labels, y_labels, cbar_label="Coverage")
```

## FAQ

**Tofu boxes everywhere** — run `pfk doctor`; if nothing is found, install Noto Sans CJK / Source Han Sans ([download](https://github.com/adobe-fonts/source-han-sans/releases)), or point at a file: `pfk fonts --add "path/to/font.otf"`.

**Journal requires embedded fonts** — already `pdf.fonttype = 42` (TrueType). Do not switch to 3 (Type 3 is not embedded and gets rejected).

**Tcl error on a server / headless box** — set `MPLBACKEND=Agg`; the `pfk` CLI forces Agg itself.

**CJK plus math in one label** — CJK fonts handle glyphs, mathtext handles `$R^2$`; they coexist. `axes.unicode_minus = False` avoids a tofu minus sign.

**Figure gets stretched in Word** — generate at target width (`cn-thesis` is 14 cm) and never drag its handles afterwards. Export is uncropped (`bbox_inches=None`), so PNG width is the physical width.

**Want a tighter crop** — `tight=True` at `style.apply` / `style.save` level; verify the final width still meets the venue spec.

## Layout

```text
paper-figure-kit/
├── src/pfk/
│   ├── fonts.py      # cross-platform discovery, registration, diagnostics
│   ├── style.py      # presets, palettes, save (PNG + PDF, exact size)
│   ├── plots.py      # 8 templates
│   ├── gallery.py    # example data + generation
│   └── cli.py        # the pfk command
├── examples/quickstart.py
├── figures/          # example outputs
├── docs/overview.png # 8-figure overview (tools/make_overview.py)
├── tests/            # pytest: size accuracy / templates / fonts
└── pyproject.toml
```

Tests: `pip install -e ".[dev]" && pytest -q` — 10 cases including a CJK missing-glyph check, no display needed; CI runs 3.9 and 3.12.

## Notes

- Example data is synthetic and does not represent any real experiment; replace it with yours.
- CJK fonts remain the property of their foundries. This project detects and calls them, and never bundles font files.

## License

[MIT](LICENSE)
