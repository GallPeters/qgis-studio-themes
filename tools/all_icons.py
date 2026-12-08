r"""The README's icon sheets: every Colourful Pro icon at 16, 24 and 32 px,
each icon pixel 2x2 screen pixels.

    python-qgis tools/all_icons.py docs/icons/all-icons-light.png light
    python-qgis tools/all_icons.py docs/icons/all-icons-dark.png dark

(OSGeo4W: bin\python-qgis.bat). Regenerate both after icon changes.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from qgis.PyQt.QtWidgets import QApplication
from qgis.PyQt.QtGui import QImage, QPainter, QColor, QFont
from qgis.PyQt.QtCore import QByteArray, QRectF, Qt
from qgis.PyQt.QtSvg import QSvgRenderer
app = QApplication([])
import studio_icons as si
out, mode = sys.argv[1], sys.argv[2]
ver = [l.split("=")[1].strip() for l in open(ROOT / "metadata.txt", encoding="utf-8") if l.startswith("version=")][0]
specs = sorted(set(si.ICON_MAP.values()))
BG, INK, SUB = (("#f3f3f3", "#1f2328", "#59636e") if mode == "light" else ("#24272b", "#e6e8ea", "#9aa1a9"))
SIZES, Z, COLS = (16, 24, 32), 2, 16
GAP = 8
cw = sum(s * Z for s in SIZES) + GAP * 2 + 24
ch = 32 * Z + 30
top = 92
rows = (len(specs) + COLS - 1) // COLS
W, H = COLS * cw + 24, top + rows * ch + 16
img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied); img.fill(QColor(BG))
p = QPainter(img); p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
f = QFont("Inter", 22); f.setWeight(QFont.Weight.DemiBold); p.setFont(f); p.setPen(QColor(INK))
p.drawText(20, 40, f"QGIS Studio Themes v{ver}, Colourful Pro: all {len(specs)} icons at 16, 24 and 32 px ({mode} theme)")
p.setFont(QFont("Inter", 11)); p.setPen(QColor(SUB))
p.drawText(20, 68, "Each icon pixel shown as 2x2 screen pixels  |  per cell, left to right: 16 px, 24 px, 32 px (bottom-aligned)")
lab = QFont("Inter", 7)
for i, spec in enumerate(specs):
    X, Y = 20 + (i % COLS) * cw, top + (i // COLS) * ch
    x = X
    for s in SIZES:
        svg = si.render_icon_color_px(spec, s, outline=si.PRO_OUTLINE, mode=mode)
        im = QImage(s, s, QImage.Format.Format_ARGB32_Premultiplied); im.fill(0)
        q = QPainter(im); QSvgRenderer(QByteArray(svg.encode())).render(q, QRectF(0, 0, s, s)); q.end()
        p.drawImage(x, Y + 32 * Z - s * Z, im.scaled(s * Z, s * Z, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation))
        x += s * Z + GAP
    p.setFont(lab); p.setPen(QColor(SUB)); p.drawText(X, Y + 32 * Z + 14, spec)
p.end(); img.save(out); print(out, len(specs), W, H)
