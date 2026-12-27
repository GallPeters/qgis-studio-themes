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

from qgis.core import Qgis, QgsApplication, QgsProject
from qgis.PyQt.QtCore import QCoreApplication, QEvent, QTimer
from qgis.PyQt.QtWidgets import QAbstractSpinBox, QApplication
from qgis.utils import plugins, reloadPlugin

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

    def test_plugin_reloads(self):
        before = self.plugin
        reloadPlugin(PLUGIN)
        wait()
        self.assertIsNot(self.plugin, before)
        self.assertTrue(wait_for(self.plugin.ribbon_shown))

    # Run first ("0"): the defect below may strike in any earlier test.
    #
    # Known defect: the ribbon loses the snapping fields once their
    # visibility changes (StudioRibbon._give_back). The day it is fixed this
    # test is reported as an "unexpected success": remove the decorator then.
    @unittest.expectedFailure
    def test_0_snapping_fields_come_back(self):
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
