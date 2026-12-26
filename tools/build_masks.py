r"""Draw the icon masks shipped in the plugin (masks/<key>-<outline>/), so the
finished icons show from the first start, at every common screen scaling,
and the ribbon's tabs switch without drawing icons on the spot.

    python-qgis tools/build_masks.py              all sizes and styles, in parallel
    python-qgis tools/build_masks.py 24 1 pro     one size (pixels, line width, outline)

(OSGeo4W: bin\python-qgis.bat: it loads qgis.core, the qt6 one does not). Run it after the LAST change to any icon
module (the folder name is a digest of them: masks of other code are
ignored), before building the release zip; it removes masks of other
versions. masks/ is not in git: the release zip adds it from disk.
"""
import concurrent.futures
import importlib
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Logical sizes per screen scaling: at 100 % every size the plugin asks for
# (PNG_SIZES) and the ribbon's large buttons at QGIS icon size 32 (44 px);
# on scaled screens, where its icons are a step smaller, SCALED_PNG_SIZES.
SIZES = {1.0: (16, 20, 24, 28, 32, 44), 1.25: (16, 20, 24), 1.5: (16, 20, 24), 1.75: (16, 20, 24), 2.0: (16, 20, 24)}


def plugin():
    pkg = types.ModuleType("qgis_studio_themes")
    pkg.__path__ = [str(ROOT)]
    sys.modules["qgis_studio_themes"] = pkg
    return importlib.import_module("qgis_studio_themes.qgis_studio_themes")


def one(size, width, outline):
    import threading  # pylint: disable=import-outside-toplevel
    from qgis.PyQt.QtGui import QFontDatabase  # pylint: disable=import-outside-toplevel
    from qgis.PyQt.QtWidgets import QApplication  # pylint: disable=import-outside-toplevel
    _app = QApplication([])
    for font in sorted((ROOT / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(font))
    qst = plugin()
    folder = qst.BUNDLED_MASKS / f"{qst.masks_key()}-{outline}"
    if not qst.render_masks(folder, size, width, qst.studio_icons.SCALE, threading.Event(), outline):
        raise SystemExit(f"stopped: {size} {width} {outline}")
    print("done", size, width, folder.name, flush=True)


def main():
    if len(sys.argv) == 4:
        one(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
        return
    from qgis.PyQt.QtWidgets import QApplication  # pylint: disable=import-outside-toplevel
    _app = QApplication([])
    qst = plugin()
    keep = f"{qst.masks_key()}-"
    if qst.BUNDLED_MASKS.is_dir():
        for other in qst.BUNDLED_MASKS.iterdir():
            if not other.name.startswith(keep):
                shutil.rmtree(other, ignore_errors=True)
    pairs = {pair for ratio, sizes in SIZES.items() for pair in qst.device_sizes({ratio}, sizes)}
    icons = qst.studio_icons
    # Colourful Pro, the default style, then the single-colour icons;
    # the largest first, so the last ones to finish are short.
    jobs = [(size, width, outline) for outline in (icons.PRO_OUTLINE, icons.DEFAULT_OUTLINE)
            for size, width in sorted(pairs, reverse=True)]

    def run(job):
        return job, subprocess.run([sys.executable, __file__, *map(str, job)], check=False).returncode
    with concurrent.futures.ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
        failed = [job for job, code in pool.map(run, jobs) if code]
    if failed:
        raise SystemExit(f"failed: {failed}")
    print("all masks in", qst.BUNDLED_MASKS)


if __name__ == "__main__":
    main()
