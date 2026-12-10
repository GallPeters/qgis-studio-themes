r"""Draw the icon masks shipped in the plugin (masks/<key>-<outline>/), so the
finished icons show at the first start instead of the brighter SVG
stand-ins while the profile's masks are drawn in the background (minutes),
and the ribbon's tabs switch without drawing icons on the spot.

    python-qgis tools/build_masks.py            all sizes, both densities, in parallel
    python-qgis tools/build_masks.py 24 0       one size (0: standard, 1: low-density screens)

(OSGeo4W: bin\python-qgis.bat: it loads qgis.core, the qt6 one does not). Run it after the LAST change to any icon
module (the folder name is a digest of them: masks of other code are
ignored), before building the release zip; it removes masks of other
versions. masks/ is not in git: the release zip adds it from disk.
"""
import importlib
import shutil
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 100 % screens: every size the plugin asks for there (PNG_SIZES), and the
# ribbon's large buttons at QGIS icon size 32 (44 px).
SIZES = (16, 20, 24, 28, 32, 44)


def plugin():
    pkg = types.ModuleType("qgis_studio_themes")
    pkg.__path__ = [str(ROOT)]
    sys.modules["qgis_studio_themes"] = pkg
    return importlib.import_module("qgis_studio_themes.qgis_studio_themes")


def one(size, low):
    import threading  # pylint: disable=import-outside-toplevel
    from qgis.PyQt.QtWidgets import QApplication  # pylint: disable=import-outside-toplevel
    _app = QApplication([])
    qst = plugin()
    qst.studio_pro.LOW_DENSITY = bool(low)
    outline = qst.studio_icons.PRO_OUTLINE   # Colourful Pro, the default style
    folder = qst.BUNDLED_MASKS / f"{qst.masks_key()}-{outline}"
    width = qst.studio_icons.screen_stroke_px(1.0)
    if not qst.render_masks(folder, size, width, qst.studio_icons.SCALE, threading.Event(), outline):
        raise SystemExit(f"stopped: {size} {low}")
    print("done", size, low, folder.name, flush=True)


def main():
    if len(sys.argv) == 3:
        one(int(sys.argv[1]), int(sys.argv[2]))
        return
    from qgis.PyQt.QtWidgets import QApplication  # pylint: disable=import-outside-toplevel
    _app = QApplication([])
    qst = plugin()
    keep = f"{qst.masks_key()}-"
    if qst.BUNDLED_MASKS.is_dir():
        for other in qst.BUNDLED_MASKS.iterdir():
            if not other.name.startswith(keep):
                shutil.rmtree(other, ignore_errors=True)
    jobs = [subprocess.Popen([sys.executable, __file__, str(size), str(low)])
            for size in SIZES for low in (0, 1)]
    failed = [job.args[2:] for job in jobs if job.wait() != 0]
    if failed:
        raise SystemExit(f"failed: {failed}")
    print("all masks in", qst.BUNDLED_MASKS)


if __name__ == "__main__":
    main()
