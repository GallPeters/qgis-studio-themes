r"""Which icons have lines hardly standing off the fills they lie in.

    python-qgis tools/icon_contrast.py 16,24,36        (about a minute)

A line is listed when it is short of the contrast rule (studio_pro.CONTRAST_MIN)
with every fill it touches. Some are meant: small coloured dots (seen by their
hue), white lines parting coloured cells (mesh), the checkers of transparency.
Look at the others with tools/icon_sheet.py. OSGeo4W: bin\python-qgis.bat.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from qgis.PyQt.QtWidgets import QApplication

SHORT = 2.2     # a little under the rule: rounding
APP = []


def check(job):
    if QApplication.instance() is None:
        APP.append(QApplication([]))
    import numpy as np
    import studio_icons as si
    import studio_pro as sp
    spec, size, mode = job
    faint = []
    rule = sp._contrast_rule

    def watched(new, q, solid, fill, keymap, outer, halo):
        out = rule(new, q, solid, fill, keymap, outer, halo)
        if not fill.any():
            return out
        pad = np.pad(solid, 1)
        edge = ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        marks = solid & ~fill & ~edge & ~halo
        code = np.round(out * 255).astype(np.int64) @ np.array([65536, 256, 1])
        for tone in np.unique(code[marks]):
            line, best = marks & (code == tone), 0
            for key in np.unique(keymap[fill]):
                beside = sum(sp._moved(keymap == key, dy, dx).astype(int) for dy, dx in sp._FOUR) > 0
                if (line & beside).sum() >= max(2, .2 * line.sum()):
                    best = max(best, sp._ratio(tuple(np.median(out[line], 0)), tuple(np.median(out[keymap == key], 0))))
            if line.sum() >= 4 and 1.04 < best < SHORT:
                faint.append(f"#{int(tone):06x} {best:.2f} ({int(line.sum())} px)")
        return out
    sp._contrast_rule = watched
    try:
        si.render_icon_color_px(spec, size, outline=si.PRO_OUTLINE, mode=mode, width=1)
    finally:
        sp._contrast_rule = rule
    return job, faint


def main():
    app = QApplication([])
    import studio_icons as si
    sizes = [int(s) for s in (sys.argv[1] if len(sys.argv) > 1 else "16,24,36").split(",")]
    jobs = [(spec, size, mode) for spec in sorted(set(si.ICON_MAP.values())) for size in sizes
            for mode in ("light", "dark")]
    listed = {}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) - 2)) as pool:
        for (spec, size, mode), faint in pool.map(check, jobs, chunksize=8):
            if faint:
                listed.setdefault(spec, []).append((f"{size}{mode[0]}", faint))
    for spec, found in listed.items():
        print(spec, "|", " ".join(where for where, _faint in found), "|", ", ".join(found[0][1][:2]))
    print(len(jobs), "drawings,", len(listed), "icons listed")


if __name__ == "__main__":
    main()
