"""Capture screenshots of QGIS with each theme, for review and the README.

Run inside QGIS (the plugin must be installed and enabled in the profile),
best in a profile of its own (--profiles-path) so nothing of yours changes:

    STUDIO_THEMES="Studio Premium Dark,Studio Pro Light" STUDIO_OUT=shots \\
        qgis --nologo --noversioncheck --code tools/screenshots.py

It waits until the plugin has drawn its final icons (STUDIO_SHOT_WAIT
seconds at most, 600 by default), then saves, named like docs/screenshots:

- for every theme (premium-dark.png...): the main window (1600 x 1000) with
  the countries layer drawn in the theme's colours (the canvas in the
  theme background for dark themes, white for light ones; countries in a
  tint of the accent, labelled) and the Browser, Layers, Layer Styling and
  Processing panels open; for review also the layer properties dialog on
  its Symbology page, the attribute table and an open menu;
- with STUDIO_ICON_STYLES="mono,color_pro,classic": the ribbon's Home tab
  in each icon style (<theme>_icons-mono.png, _icons-color.png,
  _icons-classic.png), cropped to its buttons, for the README's Icons
  section;
- with STUDIO_HERO=1: hero-project.png, the opening shot (STUDIO_HERO_THEME,
  Studio Pro Light by default: countries, provinces and disputed borders
  over Europe, labelled);
- with STUDIO_SETTINGS=1: settings.png, the plugin's settings dialog.
"""
import os
import time
import traceback

from qgis.core import (
    QgsApplication, QgsFillSymbol, QgsLineSymbol, QgsPalLayerSettings, QgsProject, QgsRectangle,
    QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
)
from qgis.gui import QgsVectorLayerProperties
from qgis.PyQt.QtCore import QPoint, QRect, Qt, QTimer
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtWidgets import QApplication, QDockWidget, QToolBar, QToolButton
from qgis.utils import iface, plugins

from qgis_studio_themes.qgis_studio_themes import QgisStudioThemesPlugin, load_tokens, missing_masks
from qgis_studio_themes.studio_tokens import is_dark, parse_color

DATA = os.environ.get("STUDIO_DATA", "/usr/share/qgis/resources/data/world_map.gpkg")
LAYER = os.environ.get("STUDIO_LAYER", f"{DATA}|layername=countries")
THEMES = [t for t in os.environ.get("STUDIO_THEMES", "").split(",") if t]
OUT = os.environ.get("STUDIO_OUT", "screenshots")
# Icon styles to show the ribbon in as well (STUDIO_ICON_STYLES=
# "mono,color_pro,classic"): <theme>_icons-<style>.png, for the README's
# Icons section (color_pro is saved as "color").
ICON_STYLES = [s for s in os.environ.get("STUDIO_ICON_STYLES", "").split(",") if s]
HERO = os.environ.get("STUDIO_HERO") == "1"
# The opening shot from a project of your own instead (its saved view), in
# STUDIO_HERO_THEME (Studio Pro Light by default); nothing else is taken.
HERO_PROJECT = os.environ.get("STUDIO_HERO_PROJECT", "")
HERO_THEME = os.environ.get("STUDIO_HERO_THEME", "Studio Pro Light")
# Its view, if not the saved one: "west,south,east,north" in degrees.
HERO_EXTENT = os.environ.get("STUDIO_HERO_EXTENT", "")
SETTINGS = os.environ.get("STUDIO_SETTINGS") == "1"
# The ribbon's Data tab (provider icons) for each theme: <theme>_data.png.
DATA_TAB = os.environ.get("STUDIO_DATA_TAB") == "1"
WAIT = float(os.environ.get("STUDIO_SHOT_WAIT", "600"))
PANELS = ("Layers", "Browser", "LayerStyling", "ProcessingToolbox")


def dock_map(window):
    """The main window's panels by name; Processing's under its QGIS 3 name
    too (QGIS 4.4 calls it ProcessingToolboxDockWidget)."""
    docks = {dock.objectName(): dock for dock in window.findChildren(QDockWidget)}
    if "ProcessingToolbox" not in docks and "ProcessingToolboxDockWidget" in docks:
        docks["ProcessingToolbox"] = docks["ProcessingToolboxDockWidget"]
    return docks


def pump(count=10):
    for _ in range(count):
        QApplication.processEvents()


def color(tokens, name):
    r, g, b, _alpha = parse_color(tokens[name])
    return QColor(r, g, b)


def mix(a, b, t):
    return QColor(*(round(x * (1 - t) + y * t) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


def theme_colours(theme):
    tokens = load_tokens(QgisStudioThemesPlugin.THEMES[theme.removeprefix("Studio ")])
    accent, text = color(tokens, "@accent"), color(tokens, "@text")
    dark = is_dark(tokens["@bg_window"])
    canvas = color(tokens, "@bg_window") if dark else QColor("#ffffff")
    return accent, text, dark, canvas


def label(layer, field, colour, size=9, buffer=None):
    labels = QgsPalLayerSettings()
    labels.fieldName = field
    text_format = QgsTextFormat()
    text_format.setFont(QFont("Inter", size))
    text_format.setSize(size)
    text_format.setColor(colour)
    if buffer is not None:
        settings = QgsTextBufferSettings()
        settings.setEnabled(True)
        settings.setSize(0.8)
        settings.setColor(buffer)
        text_format.setBuffer(settings)
    labels.setFormat(text_format)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(labels))
    layer.setLabelsEnabled(True)


def style(layer, theme):
    """Draw `layer` and the canvas in the colours of Studio `theme`."""
    accent, text, dark, canvas = theme_colours(theme)
    layer.renderer().setSymbol(QgsFillSymbol.createSimple({
        "color": mix(canvas, accent, 0.45 if dark else 0.3).name(),
        "outline_color": mix(canvas, accent, 0.9 if dark else 0.6).name(),
        "outline_width": "0.2",
    }))
    label(layer, "NAME", text)
    layer.triggerRepaint()
    iface.mapCanvas().setCanvasColor(canvas)
    # Panels showing the symbol (Layers swatch, Layer Styling) redraw it.
    layer.emitStyleChanged()
    view = iface.layerTreeView()
    view.refreshLayerSymbology(layer.id())
    view.setCurrentLayer(None)
    pump()
    view.setCurrentLayer(layer)


def settle():
    canvas = iface.mapCanvas()
    canvas.refreshAllLayers()
    canvas.waitWhileRendering()
    pump(30)
    # Labels and the status bar's render progress settle a moment later.
    for _ in range(3):
        time.sleep(0.5)
        canvas.waitWhileRendering()
        pump(30)
    # No notices over the map (QGIS's startup messages).
    iface.messageBar().clearWidgets()
    pump()


def ribbon_rect(window):
    """The ribbon's buttons (tab row and groups, up to the last group's
    right edge), in window coordinates; the whole window width if there
    is no ribbon."""
    from qgis.PyQt.QtWidgets import QWidget  # pylint: disable=import-outside-toplevel
    top = window.findChild(QWidget, "studioRibbon")
    if top is None or not top.isVisible() or top.height() <= 0:
        return QRect(0, 0, window.width(), 130)
    bottom = top.mapTo(window, QPoint(0, top.height())).y()
    right = 0
    for button in top.findChildren(QToolButton):
        if button.isVisible():
            corner = button.mapTo(window, QPoint(button.width(), button.height()))
            # Buttons in the tab row (Help, collapse) stay out of the width.
            if button.mapTo(window, QPoint(0, 0)).y() > 30:
                right = max(right, corner.x())
    return QRect(0, 0, min(window.width(), right + 24) if right else window.width(), bottom)


def capture(theme, layer):
    tag = theme.removeprefix("Studio ").lower().replace(" ", "-")
    QgsApplication.setUITheme(theme)
    pump()
    style(layer, theme)
    window = iface.mainWindow()
    # The Home tab whatever tab the profile restored (a Data tab run saves
    # Data as the last tab).
    ribbon_tab(window, "Home")
    settle()
    window.grab().save(os.path.join(OUT, f"{tag}.png"))
    if ICON_STYLES:
        plugin = plugins["qgis_studio_themes"]
        chosen = plugin.icon_style()
        for icon_style in ICON_STYLES:
            plugin.set_icon_style(icon_style)
            wait_for_icons()
            style(layer, theme)
            settle()
            name = "color" if icon_style.startswith("color") else icon_style
            window.grab(ribbon_rect(window)).save(os.path.join(OUT, f"{tag}_icons-{name}.png"))
        plugin.set_icon_style(chosen)
        wait_for_icons()

    if DATA_TAB:
        ribbon_tab(window, "Data")
        settle()
        window.grab(ribbon_rect(window)).save(os.path.join(OUT, f"{tag}_data.png"))
        ribbon_tab(window, "Home")
        settle()

    menu = window.menuBar().actions()[1].menu()
    menu.popup(window.mapToGlobal(QPoint(120, 40)))
    pump()
    menu.grab().save(os.path.join(OUT, f"{tag}_menu.png"))
    menu.hide()

    table = iface.showAttributeTable(layer)
    table.resize(1000, 560)
    table.activateWindow()
    pump()
    table.grab().save(os.path.join(OUT, f"{tag}_table.png"))
    table.close()

    dialog = QgsVectorLayerProperties(iface.mapCanvas(), iface.messageBar(), layer, window)
    dialog.resize(1100, 720)
    dialog.setCurrentPage("mOptsPage_Style")
    dialog.show()
    dialog.activateWindow()
    pump(20)
    dialog.grab().save(os.path.join(OUT, f"{tag}_properties.png"))
    dialog.close()
    dialog.deleteLater()
    pump()


def ribbon_tab(window, name):
    """Show the ribbon's tab `name` (Home, Data...)."""
    from qgis.PyQt.QtWidgets import QTabBar  # pylint: disable=import-outside-toplevel
    tabs = window.findChild(QTabBar, "studioRibbonTabs")
    if tabs is None:
        return
    for index in range(tabs.count()):
        if tabs.tabText(index).replace("&", "") == name:
            tabs.setCurrentIndex(index)
            pump(20)
            return


def hero(layer):
    """The opening shot in HERO_THEME (Studio Pro Light by default):
    provinces under countries and disputed borders over Europe, the
    countries labelled; the Layers panel on the left, Processing on the
    right."""
    theme = HERO_THEME
    QgsApplication.setUITheme(theme)
    pump()
    accent, text, _dark, canvas = theme_colours(theme)
    window = iface.mainWindow()
    project = QgsProject.instance()
    provinces = QgsVectorLayer(f"{DATA}|layername=states_provinces", "Provinces", "ogr")
    borders = QgsVectorLayer(f"{DATA}|layername=disputed_borders", "Disputed borders", "ogr")
    provinces.renderer().setSymbol(QgsFillSymbol.createSimple({
        "color": mix(canvas, accent, 0.28).name(), "outline_color": mix(canvas, accent, 0.5).name(),
        "outline_width": "0.1",
    }))
    borders.renderer().setSymbol(QgsLineSymbol.createSimple({
        "color": "#d9534a", "width": "0.4", "line_style": "dash",
    }))
    layer.renderer().setSymbol(QgsFillSymbol.createSimple({
        "color": "0,0,0,0", "outline_color": mix(canvas, accent, 0.95).name(), "outline_width": "0.35",
    }))
    label(layer, "NAME", text, 10, canvas)
    for extra in (provinces, borders):
        project.addMapLayer(extra)
    root = project.layerTreeRoot()
    for node, index in ((root.findLayer(layer.id()), 0), (root.findLayer(borders.id()), 0)):
        clone = node.clone()
        root.insertChildNode(index, clone)
        root.removeChildNode(node)
    iface.mapCanvas().setCanvasColor(canvas)
    iface.mapCanvas().setExtent(QgsRectangle(-12, 34, 42, 62))
    docks = dock_map(window)
    docks["Browser"].hide()
    docks["LayerStyling"].hide()
    pump()
    # The map wide: narrow panels either side.
    window.resizeDocks([docks["Layers"], docks["ProcessingToolbox"]], [300, 330], Qt.Orientation.Horizontal)
    iface.mapCanvas().setExtent(QgsRectangle(-12, 34, 42, 62))
    iface.layerTreeView().setCurrentLayer(layer)
    settle()
    pump(30)
    ribbon_tab(window, "Home")
    settle()
    window.grab().save(os.path.join(OUT, "hero-project.png"))
    project.removeMapLayer(provinces.id())
    project.removeMapLayer(borders.id())
    docks["Browser"].show()
    docks["LayerStyling"].show()
    layout(window)
    pump()


def hero_project(window):
    """The opening shot from HERO_PROJECT in HERO_THEME: the Layers panel
    on the left, Processing on the right, the project's saved view."""
    QgsApplication.setUITheme(HERO_THEME)
    pump()
    QgsProject.instance().read(HERO_PROJECT)
    pump(30)
    layout(window)
    docks = dock_map(window)
    docks["Browser"].hide()
    docks["LayerStyling"].hide()
    pump()
    window.resizeDocks([docks["Layers"], docks["ProcessingToolbox"]], [330, 330], Qt.Orientation.Horizontal)
    pump()
    if HERO_EXTENT:
        from qgis.core import (  # pylint: disable=import-outside-toplevel
            QgsCoordinateReferenceSystem, QgsCoordinateTransform,
        )
        west, south, east, north = (float(v) for v in HERO_EXTENT.split(","))
        canvas = iface.mapCanvas()
        transform = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"),
                                           canvas.mapSettings().destinationCrs(), QgsProject.instance())
        canvas.setExtent(transform.transformBoundingBox(QgsRectangle(west, south, east, north)))
    wait_for_icons()
    # Big projects load their layers a while after reading.
    for _ in range(8):
        settle()
        time.sleep(2)
    # No stale "Loading layer..." notice in the status bar.
    window.statusBar().clearMessage()
    iface.statusBarIface().clearMessage()
    from qgis.PyQt.QtWidgets import QLabel, QLineEdit  # pylint: disable=import-outside-toplevel
    for field in window.statusBar().findChildren(QLineEdit) + window.statusBar().findChildren(QLabel):
        if field.text().startswith("Loading layer"):
            field.setText("")
    pump()
    ribbon_tab(window, "Home")
    settle()
    window.grab().save(os.path.join(OUT, "hero-project.png"))


def settings_dialog():
    plugin = plugins["qgis_studio_themes"]
    QgsApplication.setUITheme("Studio Premium Dark")
    pump()
    plugin._show_settings()  # pylint: disable=protected-access
    pump(20)
    dialog = plugin._settings_dialog  # pylint: disable=protected-access
    dialog.adjustSize()
    pump(10)
    dialog.grab().save(os.path.join(OUT, "settings.png"))
    dialog.close()
    pump()


def wait_for_icons():
    """Until every icon size these screens need is drawn (the final icons,
    not their stand-ins), at most WAIT seconds."""
    plugin = plugins["qgis_studio_themes"]
    icons = plugin._icons  # pylint: disable=protected-access
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        pump(5)
        folders = icons.mask_folders
        if folders and not missing_masks(folders, icons.needed_png_sizes(), icons.scale):
            break
        time.sleep(0.5)
    pump(30)
    time.sleep(1)
    pump(30)


def layout(window):
    """The same window layout whatever the profile saved: Browser over
    Layers on the left, Layer Styling over Processing on the right, and
    only the toolbars docked at the top."""
    docks = dock_map(window)
    for dock in docks.values():
        if dock not in (docks.get(name) for name in PANELS):
            dock.hide()
    for name, area in (("Browser", Qt.DockWidgetArea.LeftDockWidgetArea),
                       ("Layers", Qt.DockWidgetArea.LeftDockWidgetArea),
                       ("LayerStyling", Qt.DockWidgetArea.RightDockWidgetArea),
                       ("ProcessingToolbox", Qt.DockWidgetArea.RightDockWidgetArea)):
        dock = docks[name]
        dock.setFloating(False)
        window.addDockWidget(area, dock, Qt.Orientation.Vertical)
        dock.show()
    for toolbar in window.findChildren(QToolBar):
        if toolbar.parent() is window and window.toolBarArea(toolbar) != Qt.ToolBarArea.TopToolBarArea:
            toolbar.hide()
    pump()
    left, right = [docks["Browser"], docks["Layers"]], [docks["LayerStyling"], docks["ProcessingToolbox"]]
    window.resizeDocks([left[0], right[0]], [345, 710], Qt.Orientation.Horizontal)
    window.resizeDocks(left, [240, 600], Qt.Orientation.Vertical)
    window.resizeDocks(right, [500, 400], Qt.Orientation.Vertical)


def run():
    os.makedirs(OUT, exist_ok=True)
    window = iface.mainWindow()
    window.showNormal()
    window.resize(1600, 1000)
    if HERO_PROJECT:
        hero_project(window)
        leave(0)
    layer = QgsVectorLayer(LAYER, "Countries", "ogr")
    QgsProject.instance().addMapLayer(layer)
    layout(window)
    pump()
    iface.mapCanvas().setExtent(layer.extent())
    wait_for_icons()
    if SETTINGS:
        settings_dialog()
    if HERO:
        hero(layer)
        iface.mapCanvas().setExtent(layer.extent())
    for theme in THEMES or QgsApplication.applicationThemeRegistry().themes():
        if theme.removeprefix("Studio ") in QgisStudioThemesPlugin.THEMES:
            capture(theme, layer)
    leave(0)


def leave(code):
    """Quit at once: every image is written by now, and QGIS's own
    shutdown from a --code script can crash (an access violation in its
    teardown, after the images are saved)."""
    os._exit(code)  # pylint: disable=protected-access


def safe_run():
    try:
        run()
    except Exception:  # pylint: disable=broad-except
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "error.txt"), "w", encoding="utf-8") as handle:
            traceback.print_exc(file=handle)
        leave(1)


QTimer.singleShot(5000, safe_run)
