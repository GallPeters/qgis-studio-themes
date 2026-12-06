"""Write the README's theme colour swatches: docs/themes/<theme folder>.svg,
one rounded rectangle per main colour of each theme (window, fields,
selection, text, accent), read from themes/<folder>/variables.qss.

    python tools/theme_swatches.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = ("premium", "web", "dark", "pro", "light_orange", "qgis_light")
SWATCHES = ("bg_window", "bg_base", "bg_selected", "text", "accent")
WIDTH, HEIGHT, GAP = 40, 24, 4


def tokens(folder):
    text = (ROOT / "themes" / folder / "variables.qss").read_text(encoding="utf-8")
    return dict(re.findall(r"^@(\w+):\s*(#[0-9A-Fa-f]{6})\s*;", text, re.M))


def swatch_svg(colours):
    total = len(colours) * WIDTH + (len(colours) - 1) * GAP
    rects = "".join(
        f'<rect x="{i * (WIDTH + GAP) + .5}" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="4" '
        f'fill="{c}" stroke="#8c959f" stroke-opacity=".6"><title>{name}: {c}</title></rect>'
        for i, (name, c) in enumerate(colours))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="{HEIGHT}" '
            f'viewBox="0 0 {total} {HEIGHT}">{rects}</svg>\n')


def main():
    out = ROOT / "docs" / "themes"
    out.mkdir(parents=True, exist_ok=True)
    for folder in THEMES:
        found = tokens(folder)
        colours = [(name, found[name].lower()) for name in SWATCHES]
        (out / f"{folder}.svg").write_text(swatch_svg(colours), encoding="utf-8", newline="\n")
        print(folder, " ".join(c for _n, c in colours))


if __name__ == "__main__":
    main()
