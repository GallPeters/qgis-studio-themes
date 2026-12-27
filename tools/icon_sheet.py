r"""A zoomed sheet of icons on a light and a dark background, for reviewing.

    python-qgis tools/icon_sheet.py OUT.png 16,24,36 notes,database   (or @all)

Env: ZOOM (default 4), COLUMNS (default 3). OSGeo4W: bin\python-qgis.bat.
@all at ZOOM=2 COLUMNS=8 takes about a minute per two sizes; it is long, split
it (@1/4 ... @4/4).
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from qgis.PyQt.QtCore import QByteArray, QRectF, Qt
from qgis.PyQt.QtGui import QColor, QFont, QImage, QPainter
from qgis.PyQt.QtSvg import QSvgRenderer
from qgis.PyQt.QtWidgets import QApplication

PAGES = (("light", "#f2f2f2", "#222222"), ("dark", "#2b2c2c", "#dddddd"))
APP = []


def draw(job):
    if QApplication.instance() is None:
        APP.append(QApplication([]))
    import studio_icons as si
    spec, size, mode = job
    return job, si.render_icon_color_px(spec, size, outline=si.PRO_OUTLINE, mode=mode, width=1)


def main():
    out, sizes, wanted = sys.argv[1:4]
    app = QApplication([])
    import studio_icons as si
    sizes = [int(s) for s in sizes.split(",")]
    specs = sorted(set(si.ICON_MAP.values()))
    if wanted.startswith("@") and "/" in wanted:
        part, parts = (int(n) for n in wanted[1:].split("/"))
        specs = specs[len(specs) * (part - 1) // parts:len(specs) * part // parts]
    elif wanted != "@all":
        specs = wanted.split(",")
    zoom, columns = int(os.environ.get("ZOOM", 4)), int(os.environ.get("COLUMNS", 3))
    jobs = [(spec, size, page[0]) for spec in specs for size in sizes for page in PAGES]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) - 2)) as pool:
        drawn = dict(pool.map(draw, jobs, chunksize=4))
    wide, high = sum(s * zoom + 10 for s in sizes) + 10, max(sizes) * zoom + 26
    sheet = QImage(columns * wide * 2, -(-len(specs) // columns) * high, QImage.Format.Format_ARGB32_Premultiplied)
    sheet.fill(QColor("#ffffff"))
    painter = QPainter(sheet)
    painter.setFont(QFont("Arial", 9))
    for i, spec in enumerate(specs):
        for m, (mode, page, ink) in enumerate(PAGES):
            x, y = (i % columns) * 2 * wide + m * wide, (i // columns) * high
            painter.fillRect(x, y, wide, high, QColor(page))
            painter.setPen(QColor(ink))
            painter.drawText(x + 8, y + high - 8, spec)
            x += 8
            for size in sizes:
                icon = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
                icon.fill(0)
                pen = QPainter(icon)
                QSvgRenderer(QByteArray(drawn[(spec, size, mode)].encode())).render(pen, QRectF(0, 0, size, size))
                pen.end()
                painter.drawImage(x, y + 4 + (max(sizes) - size) * zoom, icon.scaled(
                    size * zoom, size * zoom, Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.FastTransformation))
                x += size * zoom + 10
    painter.end()
    sheet.save(out)
    print(out, len(specs), "icons")


if __name__ == "__main__":
    main()
