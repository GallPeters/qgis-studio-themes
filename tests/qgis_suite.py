"""Tests of the plugin in a running QGIS: started by tests/run_in_qgis.sh.

QGIS runs this file (--code) while it starts. The tests begin once its
window is ready, write their report to $STUDIO_TEST_RESULT and end QGIS.
They share that one QGIS, so they run in the order of their names and each
leaves a Studio theme on.
"""
import os
import sys
import time
import traceback
import unittest

from qgis.core import (
    Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsProject, QgsRasterLayer, QgsRendererCategory, QgsSymbol,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import QCoreApplication, QEvent, QTimer
from qgis.PyQt.QtGui import QPalette
from qgis.PyQt.QtWidgets import QAbstractSpinBox, QApplication, QComboBox, QTreeView, QTreeWidgetItemIterator
from qgis.utils import iface, loadPlugin, plugins, reloadPlugin, startPlugin, unloadPlugin

PLUGIN = "qgis_studio_themes"
DEFAULT_THEME = "default"
# Python errors and the plugin's own error messages, from QGIS's start on.
ERRORS = []


def note_exception(kind, value, trace):
    ERRORS.append("".join(traceback.format_exception(kind, value, trace)))


def note_message(message, tag, level):
    if level == Qgis.MessageLevel.Critical or tag == "Python error":
        ERRORS.append(f"[{tag}] {message}")


def wait(seconds=0.3):
    """Let QGIS work: timers, repaints and deleteLater() included."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        time.sleep(0.01)


def wait_for(condition, seconds=30):
    """True as soon as `condition()` holds, False after `seconds`."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        wait(0.05)
    return bool(condition())


class PluginTest(unittest.TestCase):
    def setUp(self):
        ERRORS.clear()
        self.use("Studio Pro Light")

    def tearDown(self):
        wait()
        self.assertEqual(ERRORS, [], "errors reported by QGIS")

    @property
    def plugin(self):
        # Looked up each time: a reload makes another instance.
        return plugins[PLUGIN]

    def use(self, theme):
        QgsApplication.setUITheme(theme)
        wait()
        self.assertEqual(QgsApplication.themeName(), theme)

    def test_every_theme_shows(self):
        for name in self.plugin.THEMES:
            with self.subTest(theme=name):
                self.use(f"Studio {name}")
                self.assertTrue(self.plugin.ribbon_shown())
                # The real stylesheet, not the placeholder QGIS gets.
                self.assertGreater(len(QApplication.instance().styleSheet()), 10000)

    def test_every_tab_shows(self):
        ribbon = self.plugin._ribbon._ribbon  # pylint: disable=protected-access
        self.assertGreater(ribbon.tabs.count(), 10)
        for index in range(ribbon.tabs.count()):
            with self.subTest(tab=ribbon.tabs.tabText(index)):
                ribbon.tabs.setCurrentIndex(index)
                wait(0.1)
                self.assertEqual(ribbon.tabs.currentIndex(), index)

    def test_texts_are_translated(self):
        # run_in_qgis.sh starts QGIS in French.
        titles = dict(self.plugin._ribbon.tab_entries())  # pylint: disable=protected-access
        self.assertEqual(titles["Home"], "Accueil")

    def test_customize_window_opens(self):
        self.plugin.customize_ribbon()
        wait()
        dialog = next((w for w in QApplication.topLevelWidgets()
                       if w.objectName() == "studioCustomizeRibbon"), None)
        self.assertIsNotNone(dialog)
        self.assertTrue(dialog.isVisible())
        dialog.close()

    def test_default_theme_restores_qgis(self):
        self.use(DEFAULT_THEME)
        self.assertFalse(self.plugin.ribbon_shown())
        original = self.plugin._original_palette  # pylint: disable=protected-access
        self.assertEqual(QApplication.palette().window().color(), original.window().color())

    def test_list_by_data_source(self):
        project = QgsProject.instance()
        # A tile service with a password in its address (never contacted:
        # nothing listens there) and a layer with two legend entries.
        web = QgsRasterLayer("type=xyz&url=http://someone:s3cret@127.0.0.1:9/{z}/{x}/{y}.png", "tiles", "wms")
        points = QgsVectorLayer("Point?field=kind:string", "points", "memory")
        points.setRenderer(QgsCategorizedSymbolRenderer("kind", [
            QgsRendererCategory(value, QgsSymbol.defaultSymbol(points.geometryType()), value)
            for value in ("a", "b")]))
        self.assertTrue(web.isValid() and points.isValid())
        project.addMapLayers([web, points])
        panel = self.plugin._layers  # pylint: disable=protected-access
        try:
            panel._action.setChecked(True)  # pylint: disable=protected-access
            wait(1)
            tree = panel._tree  # pylint: disable=protected-access

            def items():
                walk = QTreeWidgetItemIterator(tree)
                while walk.value() is not None:
                    yield walk.value()
                    walk += 1

            shown = [text for item in items() for text in (item.text(0), item.toolTip(0))]
            self.assertIn("127.0.0.1:9", " ".join(shown))
            self.assertNotIn("s3cret", " ".join(shown))

            def layer_item():
                return next(item for item in items() if item.text(0) == "points")

            self.assertEqual(layer_item().childCount(), 2)
            self.assertFalse(layer_item().child(0).icon(0).isNull(), "legend symbol missing")
            layer_item().setExpanded(True)
            points.setName("renamed")
            wait(1)
            points.setName("points")
            wait(1)
            self.assertTrue(layer_item().isExpanded(), "legend closed by the update")
        finally:
            panel._action.setChecked(False)  # pylint: disable=protected-access
            project.removeAllMapLayers()

    def test_size_connections_are_dropped(self):
        def connections():
            found = []
            for widget in iface.mainWindow().findChildren(QTreeView):
                if widget.inherits("QgsBrowserTreeView") or widget.inherits("QgsLayerTreeView"):
                    found.append(widget.receivers(widget.iconSizeChanged))
            return found

        self.use(DEFAULT_THEME)
        before = connections()
        for _turn in range(3):
            self.use("Studio Pro Light")
            self.use(DEFAULT_THEME)
        self.assertEqual(connections(), before)

    def test_layer_search_ends_with_the_project(self):
        search = self.plugin._layers._search  # pylint: disable=protected-access
        search.setText("nothing matches this")
        QgsProject.instance().clear()
        wait()
        self.assertEqual(search.text(), "")

    def assert_trees_readable(self, when):
        """The Browser and Layers panels without focus (Qt's "inactive"
        colours) must show the same text colour as with it."""
        role, group = QPalette.ColorRole.Text, QPalette.ColorGroup
        trees = [view for view in iface.mainWindow().findChildren(QTreeView)
                 if view.inherits("QgsBrowserTreeView") or view.inherits("QgsLayerTreeView")]
        self.assertGreaterEqual(len(trees), 2)
        for view in trees:
            with self.subTest(when=when, view=view.metaObject().className()):
                palette = view.palette()
                self.assertEqual(palette.color(group.Inactive, role).name(),
                                 palette.color(group.Active, role).name())

    def test_text_follows_the_theme(self):
        # Light to dark, dark to light, and both ways with QGIS's own.
        for theme in ("Studio Premium Dark", "Studio Pro Light", "Studio Web Dark", DEFAULT_THEME,
                      "Studio Orange Dark"):
            self.use(theme)
            self.assert_trees_readable(theme)

    def test_text_is_restored_when_the_plugin_is_turned_off(self):
        self.use("Studio Premium Dark")
        unloadPlugin(PLUGIN)
        try:
            wait(1)
            self.assert_trees_readable("plugin off")
        finally:
            loadPlugin(PLUGIN)
            startPlugin(PLUGIN)
            self.assertTrue(wait_for(lambda: self.plugin.ribbon_shown()))

    def test_plugin_reloads(self):
        before = self.plugin
        reloadPlugin(PLUGIN)
        wait()
        self.assertIsNot(self.plugin, before)
        self.assertTrue(wait_for(self.plugin.ribbon_shown))

    # The widgets the ribbon borrows from toolbars must survive being given
    # back: when their action is hidden then shown again (the snapping fields
    # in advanced configuration), and when the ribbon goes.
    def test_snapping_fields_come_back(self):
        ribbon = self.plugin._ribbon._ribbon  # pylint: disable=protected-access
        names = [name for name, _title in self.plugin._ribbon.tab_entries()]  # pylint: disable=protected-access
        ribbon.tabs.setCurrentIndex(names.index("Edit"))
        config = QgsProject.instance().snappingConfig()
        config.setEnabled(True)
        QgsProject.instance().setSnappingConfig(config)
        wait(1)

        def fields():
            # The number boxes of the Edit tab: the snapping tolerance.
            return [w for w in ribbon.findChildren(QAbstractSpinBox) if w.isVisible()]

        before = len(fields())
        self.assertGreater(before, 0, "no snapping field on the ribbon")
        for mode in (Qgis.SnappingMode.AdvancedConfiguration, Qgis.SnappingMode.AllLayers):
            config.setMode(mode)
            QgsProject.instance().setSnappingConfig(config)
            wait(1)
        self.assertEqual(len(fields()), before)

    def test_toolbars_get_their_widgets_back(self):
        # A toolbar as another plugin adds it, with a widget between buttons.
        bar = iface.addToolBar("Studio test")
        bar.setObjectName("studioTestToolbar")
        first = bar.addAction("first")
        combo = QComboBox()
        combo.addItem("a choice long enough to take room")
        middle = bar.addWidget(combo)
        last = bar.addAction("last")
        try:
            ribbon = self.plugin._ribbon._ribbon  # pylint: disable=protected-access
            names = [name for name, _title in self.plugin._ribbon.tab_entries()]  # pylint: disable=protected-access
            ribbon.tabs.setCurrentIndex(names.index("Plugins"))
            self.assertTrue(wait_for(lambda: ribbon.isAncestorOf(combo)), "not borrowed")
            # Each change of visibility builds the page again.
            for visible in (False, True, False, True):
                middle.setVisible(visible)
                wait()
            self.assertTrue(ribbon.isAncestorOf(combo), "lost by the ribbon")
            self.use(DEFAULT_THEME)
            self.assertEqual(bar.actions(), [first, middle, last])
            self.assertIs(bar.widgetForAction(middle), combo)
            bar.show()
            wait()
            # Between its neighbours again, not lying over them.
            left, right = bar.widgetForAction(first).geometry(), bar.widgetForAction(last).geometry()
            self.assertFalse(combo.geometry().intersects(left))
            self.assertFalse(combo.geometry().intersects(right))
            self.assertTrue(combo.isVisible())
        finally:
            iface.mainWindow().removeToolBar(bar)
            bar.deleteLater()


def run():
    passed = False
    # Written as the tests go, so that a QGIS stopped by the time limit
    # still says how far they got.
    with open(os.environ["STUDIO_TEST_RESULT"], "w", encoding="utf-8", buffering=1) as report:
        try:
            report.write(f"QGIS {Qgis.version()}: waiting for the ribbon\n")
            # The ribbon is built once QGIS has finished starting.
            ready = wait_for(lambda: PLUGIN in plugins and plugins[PLUGIN].ribbon_shown(), 90)
            if not ready:
                report.write(f"The plugin did not start. Loaded: {sorted(plugins)}\n")
            if ERRORS:
                report.write("Errors while QGIS started:\n" + "\n".join(ERRORS) + "\n")
            if ready and not ERRORS:
                tests = unittest.defaultTestLoader.loadTestsFromTestCase(PluginTest)
                passed = unittest.TextTestRunner(stream=report, verbosity=2).run(tests).wasSuccessful()
        except Exception:  # pylint: disable=broad-except
            report.write(traceback.format_exc())
        report.write(("PASSED" if passed else "FAILED") + "\n")
    # Not QGIS's own exit: it may ask to save the project.
    os._exit(0 if passed else 1)


sys.excepthook = note_exception
QgsApplication.messageLog().messageReceived[str, str, Qgis.MessageLevel].connect(note_message)
QTimer.singleShot(0, run)
