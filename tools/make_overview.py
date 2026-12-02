"""把 8 张示例图拼成一张总览图，给 README 首屏用。

    python tools/make_overview.py
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "figures"
OUT = ROOT / "docs" / "overview.png"

CELL_W = 560
GAP = 22
PAD = 26
BG = (255, 255, 255)


def main() -> None:
    files = sorted(FIG_DIR.glob("[0-9][0-9]_*.png"))
    if not files: 
        raise SystemExit("figures/ 下没有示例图，先跑 `pfk gallery`")

    cells = []
    for f in files:
        im = Image.open(f).convert("RGB")
        h = round(im.height * CELL_W / im.width)
        cells.append(im.resize((CELL_W, h), Image.Resampling.LANCZOS))

    cols = 2
    rows = (len(cells) + cols - 1) // cols
    row_h = max(c.height for c in cells)

    width = PAD * 2 + CELL_W * cols + GAP * (cols - 1)
    height = PAD * 2 + row_h * rows + GAP * (rows - 1)

    canvas = Image.new("RGB", (width, height), BG)
    for i, cell in enumerate(cells):
        r, c = divmod(i, cols)
        x = PAD + c * (CELL_W + GAP)
        y = PAD + r * (row_h + GAP) + (row_h - cell.height) // 2
        canvas.paste(cell, (x, y))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT, optimize=True)
    print(f"已生成 {OUT}（{canvas.width}×{canvas.height}）")


if __name__ == "__main__":
    main()
