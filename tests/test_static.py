"""Checks of the plugin's files that need neither QGIS nor Qt.

    python3 -m unittest tests/test_static.py

The translations have their own check: tools/update_translations.py --check.
"""
import ast
import configparser
import importlib.util
import re
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT / "themes"


def load(name):
    """A module of the plugin by its file, without importing the package
    (whose other modules need QGIS)."""
    spec = importlib.util.spec_from_file_location(name, ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def theme_folders():
    """{display name: folder} of QgisStudioThemesPlugin.THEMES, read from
    the source since the module itself needs QGIS."""
    tree = ast.parse((ROOT / "qgis_studio_themes.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "QgisStudioThemesPlugin":
            for item in node.body:
                if isinstance(item, ast.Assign) and item.targets[0].id == "THEMES":
                    return ast.literal_eval(item.value)
    raise AssertionError("QgisStudioThemesPlugin.THEMES not found")


class MetadataTest(unittest.TestCase):
    """metadata.txt, which QGIS and the plugin repository read."""

    @classmethod
    def setUpClass(cls):
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(ROOT / "metadata.txt", encoding="utf-8")
        cls.general = parser["general"]

    def test_required_fields(self):
        for field in ("name", "description", "about", "version", "author", "email",
                      "qgisMinimumVersion", "repository", "tracker"):
            with self.subTest(field=field):
                self.assertTrue(self.general.get(field, "").strip())

    def test_qgis_versions(self):
        self.assertEqual(self.general["qgisMinimumVersion"], "4.0")
        self.assertEqual(self.general["qgisMaximumVersion"], "4.99")

    def test_icon_exists(self):
        self.assertTrue((ROOT / self.general["icon"]).is_file())


class ThemesTest(unittest.TestCase):
    """The six themes' tokens and the shared stylesheet."""

    def test_folders_match_the_registered_themes(self):
        on_disk = {path.parent.name for path in THEMES_DIR.glob("*/variables.qss")}
        self.assertEqual(on_disk, set(theme_folders().values()))

    def test_tokens_resolve(self):
        # resolve_tokens raises on an unknown or circular reference.
        tokens = load("studio_tokens")
        shared = (THEMES_DIR / "base.qss").read_text(encoding="utf-8")
        names = {}
        for folder in theme_folders().values():
            with self.subTest(theme=folder):
                own = (THEMES_DIR / folder / "variables.qss").read_text(encoding="utf-8")
                names[folder] = set(tokens.resolve_tokens(tokens.parse_tokens(shared, own)))
        # A token missing from one theme only shows when that theme is used.
        self.assertEqual(len({frozenset(found) for found in names.values()}), 1)

    def test_hint_text_is_readable(self):
        # WCAG's 4.5:1 for text, on the fields' background.
        tokens = load("studio_tokens")
        shared = (THEMES_DIR / "base.qss").read_text(encoding="utf-8")

        def luminance(value):
            channels = [c / 255 for c in tokens.parse_color(value)[:3]]
            red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
            return 0.2126 * red + 0.7152 * green + 0.0722 * blue

        for folder in theme_folders().values():
            with self.subTest(theme=folder):
                own = (THEMES_DIR / folder / "variables.qss").read_text(encoding="utf-8")
                found = tokens.resolve_tokens(tokens.parse_tokens(shared, own))
                light, dark = sorted((luminance(found["@text_placeholder"]), luminance(found["@bg_base"])),
                                     reverse=True)
                self.assertGreaterEqual((light + 0.05) / (dark + 0.05), 4.5)

    def test_no_colour_function_in_the_stylesheet(self):
        # mix() and alpha() are only computed in token definitions: left in
        # style.qss, Qt ignores the rule (a see-through ribbon arrow).
        sheet = (THEMES_DIR / "style.qss").read_text(encoding="utf-8")
        sheet = re.sub(r"/\*.*?\*/", "", sheet, flags=re.S)
        self.assertEqual(re.findall(r"\b(?:mix|alpha)\([^)]*\)", sheet), [])

    def test_icons_of_the_stylesheet_exist(self):
        # The themes' build copies themes/icons to icons/studio.
        sheet = (THEMES_DIR / "style.qss").read_text(encoding="utf-8")
        used = set(re.findall(r"icons/studio/([\w.-]+)", sheet))
        self.assertTrue(used)
        missing = [name for name in sorted(used) if not (THEMES_DIR / "icons" / name).is_file()]
        self.assertEqual(missing, [])


class SvgTest(unittest.TestCase):
    def test_svg_files_are_valid_xml(self):
        files = [*(ROOT / "icons").rglob("*.svg"), *(THEMES_DIR / "icons").glob("*.svg")]
        self.assertTrue(files)
        for path in files:
            with self.subTest(file=path.name):
                ElementTree.parse(path)


if __name__ == "__main__":
    unittest.main()
