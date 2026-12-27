"""The ribbon: QGIS's toolbars as tabs of grouped buttons (Plugins > QGIS
Studio Themes > Settings > Interface).

A row in place of the menu bar holds the tabs (Project, Home, Layer...),
with Help and a collapse button at their right, and under them the current tab's
page, a surface of its own the current tab opens into (a folder tab, its
name underlined in the accent): groups of large buttons (a 28 px icon, the
label under it) and small ones (20 px icons, labelled or not) in rows,
each group named in small capitals beneath. The sizes are ones the icons
are pre-rendered at, so every icon is pixel-sharp.

Every action of every main window toolbar is on the ribbon, by
construction: TABS places QGIS's toolbars, a group listing no actions
takes those of its toolbar no group names (so actions plugins add to
QGIS's toolbars land there too), and any other toolbar (a plugin's, added
at any time) gets a group of its own on the Plugins tab. So is every
command of QGIS's menus: TABS places the ones on no toolbar, each menu's
"More" group shows what else it holds (what plugins add, at any time),
and menus plugins add to the menu bar get groups on the Plugins tab;
commands QGIS gives no icon get one of the theme's (ICON_FALLBACKS). The
menu bar itself is folded away. The buttons are
the toolbars' own actions (QToolButton.setDefaultAction), so their icons
(the theme's, swapped by the plugin), checked, enabled and visible states
follow QGIS's at no cost. QGIS's tool buttons that switch between tools
(Select, Measure, Vertex Tool...) are cloned, the chosen tool passed back
to QGIS's button, and widgets other than buttons (the snapping tolerance
and units) are borrowed from their hidden toolbar while the ribbon shows
and given back after.

The toolbars are hidden, not removed, so QGIS keeps their places: turning
the ribbon off shows the ones it hid (remembered across sessions, as QGIS
saves them hidden). Pages are built when first shown and again when their
toolbars change, so startup builds one page and nothing runs while the
ribbon simply shows; all styling comes from the theme's stylesheet
(style.qss, object names and the studioRibbon property).
"""
import re

from qgis.core import QgsSettings
from qgis.PyQt import sip
from qgis.PyQt.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer
from qgis.PyQt.QtGui import QFont, QFontInfo, QFontMetrics, QIcon, QPainter, QPalette, QPixmap
from qgis.PyQt.QtWidgets import (
    QAction, QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QScrollArea, QSizePolicy, QStackedWidget, QTabBar,
    QToolBar, QToolButton, QVBoxLayout, QWidget, QWidgetAction,
)

from . import studio_toolbars
from .studio_events import menu_of
from .studio_i18n import BUTTON, GROUP, TAB, tr
from .studio_layout import CustomizeDialog, RibbonLayout

HOST_NAME = "studioRibbonHost"
# The tab shown, whether the ribbon is collapsed to its tabs, and the
# toolbars it hid (shown again when the ribbon is turned off, also in a
# later session: QGIS saves them hidden).
TAB_SETTING = "studio_themes/ribbonTab"
COLLAPSED_SETTING = "studio_themes/ribbonCollapsed"
HIDDEN_SETTING = "studio_themes/ribbonHiddenToolbars"
# Qt's "no maximum" widget size.
QWIDGETSIZE_MAX = (1 << 24) - 1

# Sizes (logical px): icons, the rows of small buttons and the groups'
# room. They follow QGIS's toolbar icon size (Settings > Options > General
# > Icon size) by one rule (size_for), the density setting (DENSITIES)
# sets the room around them. Set by set_sizes; the values here are only
# initial.
LARGE_ICON = 32
SMALL_ICON = 20
ROW_HEIGHT = 24
ROWS = 3
SPACING = 2
# The gap between rows of small buttons: SPACING, or more where a large
# button's two-line label needs the room (see ribbon_sizes).
ROW_SPACING = SPACING
BODY = ROWS * ROW_HEIGHT + (ROWS - 1) * ROW_SPACING
LARGE_MIN_WIDTH = 56
# A large button's room besides its icon and two label lines: its padding
# (style.qss) and the gap Qt leaves under the icon.
LABEL_ROOM = 7
# The height of a two-line label in the UI font at the default size.
DEFAULT_LABEL = 30
# One label line (set_sizes): a large button with a one-line label moves its
# icon down by half of it, so icon and label sit centred on the rows instead
# of hanging from the top.
LABEL_LINE = DEFAULT_LABEL // 2
# style.qss's padding above and below a large button's icon and label, per
# density (QToolButton[studioRibbon="large"]).
LARGE_PADDING = {"standard": (4, 3), "compact": (3, 2)}
# Room around a group's buttons (left, top, right, bottom), per density:
# compact keeps less space above and below them, but enough that the icons
# and names do not touch the page's edges.
STANDARD_MARGINS = (6, 9, 6, 7)
COMPACT_MARGINS = (6, 6, 6, 6)
GROUP_MARGINS = COMPACT_MARGINS
# Its density (Settings > Ribbon density): compact by default, keeping the
# icons' sizes and taking less room around them (rows, group margins, tabs),
# about as high as other ribbons; standard gives them more room.
DENSITIES = ("compact", "standard")
DEFAULT_DENSITY = "compact"
DENSITY = "compact"
# Compact tabs: their names at most this size (px), as other ribbons'.
COMPACT_TAB_FONT = 12
# Where the groups' names go and which name shows (Settings, in ribbon
# mode): the toolbar names' choices (studio_toolbars.POSITIONS,
# NAME_STYLES), names below the buttons by default, in full where they fit.
CAPTION_POSITION = "bottom"
CAPTION_NAMES = "auto"
# The gap between a name left of the buttons and the buttons.
SIDE_GAP = 6
# The largest icon of the buttons right of the tabs (Help), so a large
# ribbon size keeps the tab row low.
CORNER_ICON = 20


# On scaled screens (125 % and up: laptops, high resolution monitors) an
# icon of the same logical size has many more pixels and reads huge: every
# size a step smaller there (20 -> 16, 32 -> 24). Set by the plugin from the
# main window's screen.
SCALED = False
SCALED_FROM = 1.2
SCALED_SHARE = 0.8


def size_for(base, toolbar):
    """An icon `base` px at QGIS's default icon size (24) for QGIS's icon
    size `toolbar`: in proportion, on a 4 px step, at least 16. The one
    rule for every icon the plugin sizes."""
    share = SCALED_SHARE if SCALED else 1
    return max(16, round(base * share * toolbar / 24 / 4) * 4)


# The ribbon's icons at QGIS's default icon size: small buttons 20 and
# large ones 32 (Fluent sizes, pixel-snapped); the corner's buttons (Help)
# the small ones' size. ROW_AIR: px each row of small buttons has beyond
# its icon and padding, so stacked icons stand apart (with 24 px icons
# and no air they read as one cluster; 20 px icons in the rows 24 px
# icons had keep the ribbon's height).
SMALL_BASE, LARGE_BASE, CORNER_BASE, ROW_AIR = 20, 32, 20, 2
# On low-density screens (big pixels: a desktop monitor, set by the plugin
# from its compact screen check) one Fluent size step smaller large
# buttons (28), a little less air (the ribbon lower there).
LOW_DENSITY_BASES = (20, 32, 20, 2)  # the same since 1.12.2026 (user: one set)
LOW_DENSITY = False


def _bases():
    """(small, large, corner, row air) at QGIS's default icon size."""
    return LOW_DENSITY_BASES if LOW_DENSITY else (SMALL_BASE, LARGE_BASE, CORNER_BASE, ROW_AIR)


def ribbon_sizes(toolbar, compact=False, label=DEFAULT_LABEL):
    """(small icon, large icon, row height, row spacing, large button
    minimum width) for QGIS's toolbar icon size `toolbar` (size_for: 24
    gives 20 and 32, 32 gives 28 and 44, 48 gives 40 and 64); rows 4 px
    taller than their icons (2 px when `compact`) and their air (ROW_AIR). The rows are set further apart only where a large
    button's icon and two-line label (`label` px high, by the UI font) need
    more than their height, so a label is never cut short; compact rows
    have no gap otherwise (the ribbon no higher than its buttons need)."""
    small_base, large_base, _corner, air = _bases()
    small = size_for(small_base, toolbar)
    large = max(size_for(large_base, toolbar), small + 4)
    row = small + (2 if compact else 4) + round(air * toolbar / 24 / 2) * 2
    need = large + LABEL_ROOM + label
    spacing = max(0 if compact else SPACING, -(-(need - ROWS * row) // (ROWS - 1)))
    return small, large, row, spacing, large + 24


def set_sizes(toolbar, density="standard", label=DEFAULT_LABEL):
    """Use the sizes for toolbar icon size `toolbar` in `density` with
    two-line labels `label` px high (see ribbon_sizes); True when they
    changed."""
    global SMALL_ICON, LARGE_ICON, ROW_HEIGHT, ROW_SPACING, BODY, LARGE_MIN_WIDTH  # pylint: disable=global-statement
    global GROUP_MARGINS, DENSITY, LABEL_LINE, CORNER_ICON  # pylint: disable=global-statement
    LABEL_LINE = label // 2
    compact = density == "compact"
    sizes = ribbon_sizes(toolbar, compact, label)
    if sizes == (SMALL_ICON, LARGE_ICON, ROW_HEIGHT, ROW_SPACING, LARGE_MIN_WIDTH) and density == DENSITY:
        return False
    CORNER_ICON = size_for(_bases()[2], toolbar)
    SMALL_ICON, LARGE_ICON, ROW_HEIGHT, ROW_SPACING, LARGE_MIN_WIDTH = sizes
    BODY = ROWS * ROW_HEIGHT + (ROWS - 1) * ROW_SPACING
    GROUP_MARGINS = COMPACT_MARGINS if compact else STANDARD_MARGINS
    DENSITY = density
    return True


# The current tab's top margin in style.qss (studioRibbonTabs::tab:top:selected),
# per density, and the room above the tab row.
TAB_TOP = 4
COMPACT_TAB_TOP = 2
BAR_TOP = 5
COMPACT_BAR_TOP = 2

# Layouts of a group's small buttons: labelled, or icons only; or (plugins'
# groups) large labelled buttons for up to AUTO_LARGE actions, else icons.
LABELS, ICONS, AUTO = "labels", "icons", "auto"
AUTO_LARGE = 3
# The most used commands of icon-only groups: labelled small buttons, in
# their own column(s) before the group's other (icon-only) buttons.
LABELLED_SMALL = frozenset(("mActionZoomIn", "mActionZoomOut", "mActionZoomFullExtent"))
# A group: (title, sources, large, layout[, rows]). Sources are (toolbar
# objectName, action objectNames, or None for those of the toolbar no
# group names); ("@", objectNames) for actions of the main window not on
# a toolbar (Raster Calculator...) or menus, shown as a button opening the
# menu; or ("menu", menu objectNames) for what those menus hold that the
# ribbon has nowhere else (see StudioRibbon._covered: QGIS's commands
# missed here, and what plugins add). Large: objectNames shown as large
# buttons. Rows: explicit rows of small buttons (lists of objectNames)
# instead of columns of ROWS. Every command of QGIS's menus is on some tab,
# so the menu bar is folded away (set_menu_bar_folded).
# QGIS's Select and Deselect tool buttons, as large split buttons: a click
# runs the tool last chosen, the arrow picks another; and Reselect, only in
# Edit > Select otherwise (that menu is left out, SKIPPED_MENU_ITEMS). On
# Home and also on Edit and Modify, whose tools work on selected features.
SELECT_TOOLS = ("mSelectionToolBar", ("ActionSelect", "ActionDeselection"))
RESELECT = ("@", ("mActionReselect",))
SELECT_LARGE = ("ActionSelect", "ActionDeselection")
SELECT_GROUP = ("Select", (SELECT_TOOLS, RESELECT), SELECT_LARGE, LABELS)
TABS = (
    ("Project", (
        ("Project", (("@", (
            "mActionNewProject", "mActionOpenProject", "mActionSaveProject", "mProjectFromTemplateMenu",
            "mRecentProjectsMenu", "mProjectFromStorageMenu", "mActionSaveProjectAs", "mProjectToStorageMenu",
            "mActionRevertProject", "mActionCloseProject", "mActionExit")),),
         ("mActionNewProject", "mActionOpenProject", "mActionSaveProject"), LABELS),
        ("Settings", (("@", ("mActionProjectProperties", "mActionSnappingOptions", "mActionStyleManager")),),
         ("mActionProjectProperties",), LABELS),
        ("Import and Export", (("@", (
            "mActionSaveMapAsImage", "mActionSaveMapAsPdf", "mActionDxfExport", "mActionDwgImport")),), (), LABELS),
        ("Layouts", (("@", ("mActionNewPrintLayout", "mActionNewReport", "mActionShowLayoutManager", "mLayoutsMenu")),),
         ("mActionNewPrintLayout",), LABELS),
        ("More", (("menu", ("mProjectMenu",)),), (), LABELS),
    )),
    ("Home", (
        ("Project", (("mFileToolBar", None),),
         ("mActionNewProject", "mActionOpenProject", "mActionSaveProject"), LABELS),
        ("Navigate", (("mMapNavToolBar", (
            "mActionPan", "mActionPanToSelected", "mActionZoomIn", "mActionZoomOut", "mActionZoomFullExtent",
            "mActionZoomToSelected", "mActionZoomToLayers", "mActionZoomActualSize", "mActionZoomLast",
            "mActionZoomNext", "mActionDraw")),), ("mActionPan",), ICONS),
        ("Select", (SELECT_TOOLS, ("mSelectionToolBar", None), RESELECT), SELECT_LARGE, ICONS),
        ("Inspect", (("mAttributesToolBar", None),), ("mActionIdentify", "ActionOpenTable"), LABELS),
    )),
    ("Data", (
        ("Add Data", (("mDataSourceManagerToolBar", ("mActionDataSourceManager",)),),
         ("mActionDataSourceManager",), LABELS),
        ("Add Layer", (("mLayerToolBar", (
            "mActionAddOgrLayer", "mActionAddRasterLayer", "mActionAddMeshLayer", "mActionAddDelimitedText",
            "mActionAddSpatiaLiteLayer", "mActionAddVirtualLayer", "ActionAddDbLayer", "mActionAddWmsLayer",
            "mActionAddWcsLayer", "mActionAddWfsLayer", "mActionAddStacLayer")),), (), LABELS),
        ("Create Layer", (("mDataSourceManagerToolBar", None), ("mLayerToolBar", None)),
         ("mActionNewGeoPackageLayer",), LABELS),
        ("More Data", (("@", (
            "mAddLayerMenu", "mNewLayerMenu", "mActionEmbedLayers", "mActionAddLayerDefinition")),), (), LABELS),
    )),
    ("Layer", (
        ("Layer", (("@", (
            "mActionLayerProperties", "mActionLayerSubsetString", "mActionDuplicateLayer", "mActionSetLayerCRS",
            "mActionSetProjectCRSFromLayer", "mActionSetLayerScaleVisibility", "mActionLayerSaveAs",
            "mActionSaveLayerDefinition", "mActionRemoveLayer")),), ("mActionLayerProperties",), LABELS),
        ("Copy and Paste", (("@", (
            "mActionCopyStyle", "mActionPasteStyle", "mActionCopyLayer", "mActionPasteLayer")),), (), LABELS),
        ("Overview", (("@", ("mActionAddToOverview", "mActionAddAllToOverview", "mActionRemoveAllFromOverview")),),
         (), LABELS),
        ("More", (("menu", ("mLayerMenu",)),), (), LABELS),
    )),
    ("Edit", (
        ("Editing", (("mDigitizeToolBar", ("mActionToggleEditing", "mActionSaveLayerEdits", "mActionAllEdits")),),
         ("mActionToggleEditing",), LABELS),
        ("Digitize", (("mDigitizeToolBar", ("mActionAddFeature", "ActionVertexTool", "mDigitizeModeToolButton")),),
         ("mActionAddFeature", "ActionVertexTool"), LABELS),
        SELECT_GROUP,
        ("Features", (("mDigitizeToolBar", (
            "mActionMultiEditAttributes", "mActionDeleteSelected", "mActionCutFeatures", "mActionCopyFeatures",
            "mActionPasteFeatures")), ("@", ("mMenuPasteAs",))), (), LABELS),
        ("History", (("mDigitizeToolBar", None),), (), LABELS),
        ("Snapping", (("mSnappingToolBar", None),), (), ICONS, (
            ("EnableSnappingAction", "mModeAction", "mEditAdvancedConfigAction", "mTypeAction", "mToleranceAction",
             "mUnitAction"),
            ("TopologicalEditingAction", "mAvoidIntersectionsModeAction", "IntersectionSnappingAction",
             "EnableTracingAction", "SelfSnappingAction"),
        )),
        ("Shapes", (("mShapeDigitizeToolBar", None),), (), ICONS),
        ("More", (("menu", ("mEditMenu",)),), (), LABELS),
    )),
    ("Modify", (
        SELECT_GROUP,
        ("Advanced", (("mAdvancedDigitizeToolBar", ("mEnableAction",)),), ("mEnableAction",), LABELS),
        ("Transform", (("mAdvancedDigitizeToolBar", (
            "ActionMoveFeatureTool", "mActionRotateFeature", "mActionScaleFeature", "mActionSimplifyFeature",
            "mActionOffsetCurve", "mActionReverseLine")),), (), LABELS),
        ("Rings and Parts", (("mAdvancedDigitizeToolBar", (
            "mActionAddRing", "mActionAddPart", "mActionFillRing", "mActionDeleteRing", "mActionDeletePart")),),
         (), LABELS),
        ("Reshape", (("mAdvancedDigitizeToolBar", (
            "mActionReshapeFeatures", "mActionChamferFillet", "mActionTrimExtendFeature", "mActionSplitFeatures",
            "mActionSplitParts", "mActionMergeFeatures", "mActionMergeFeatureAttributes")),), (), LABELS),
        ("Point Symbols", (("mAdvancedDigitizeToolBar", None),), (), LABELS),
    )),
    ("Annotate", (
        ("Labels", (("mLabelToolBar", ("mActionLabeling", "mActionDiagramProperties")),),
         ("mActionLabeling", "mActionDiagramProperties"), LABELS),
        ("Label Tools", (("mLabelToolBar", None),), (), LABELS),
        ("Annotations", (("mAnnotationsToolBar", (
            "annotationLayerToolButtonAction", "mActionSelectAnnotation", "mActionModifyAnnotation")),),
         ("annotationLayerToolButtonAction",), LABELS),
        ("Draw", (("mAnnotationsToolBar", (
            "mActionPolygonAnnotation", "mActionLineAnnotation", "mActionMarkerAnnotation",
            "mActionTextAnnotationatPoint", "mActionTextAnnotationalongLine", "mActionTextAnnotationinRectangle",
            "mActionPictureAnnotation")),), (), ICONS),
        ("Map Annotations", (("mAnnotationsToolBar", None),), (), LABELS),
    )),
    ("View", (
        ("Map Views", (("mMapNavToolBar", ("mActionNewMapCanvas", "mActionNew3DMapCanvas")),
                       ("@", ("mActionNew3DMapCanvasGlobe", "mActionManage3DMapViews"))),
         ("mActionNewMapCanvas", "mActionNew3DMapCanvas"), LABELS),
        ("Bookmarks", (("mMapNavToolBar", ("mActionNewBookmark", "mActionShowBookmarks")),
                       ("@", ("mActionShowBookmarkManager",))), (), LABELS),
        ("Time", (("mMapNavToolBar", None),), ("mActionTemporalController",), LABELS),
        ("Elevation", (("@", (
            "mActionElevationProfile", "mActionManageElevationProfiles", "mActionElevationController")),),
         ("mActionElevationProfile",), LABELS),
        ("Map Display", (("@", ("mMenuDecorations", "mMenuPreviewMode", "mMenuLayerVisibility")),), (), LABELS),
        ("Window", (("@", (
            "mPanelMenu", "mActionToggleFullScreen", "mActionTogglePanelsVisibility", "mActionToggleMapOnly")),),
         (), LABELS),
        ("More", (("menu", ("mViewMenu",)),), (), LABELS),
    )),
    ("Vector", (
        ("Vector Tools", (("menu", ("mVectorMenu",)),), (), LABELS),
        ("Vector Plugins", (("mVectorToolBar", None),), (), AUTO),
    )),
    ("Raster", (
        ("Tools", (("@", ("mActionShowRasterCalculator", "mActionShowGeoreferencer")),),
         ("mActionShowRasterCalculator", "mActionShowGeoreferencer"), LABELS),
        ("Raster Tools", (("menu", ("mRasterMenu",)),), (), LABELS),
        ("Stretch", (("mRasterToolBar", (
            "mActionLocalCumulativeCutStretch", "mActionFullCumulativeCutStretch", "mActionLocalHistogramStretch",
            "mActionFullHistogramStretch")),), (), ICONS, (
            ("mActionLocalCumulativeCutStretch", "mActionLocalHistogramStretch"),
            ("mActionFullCumulativeCutStretch", "mActionFullHistogramStretch"),
        )),
        ("Adjust", (("mRasterToolBar", (
            "mActionIncreaseBrightness", "mActionDecreaseBrightness", "mActionIncreaseContrast",
            "mActionDecreaseContrast", "mActionIncreaseGamma", "mActionDecreaseGamma")),), (), ICONS, (
            ("mActionIncreaseBrightness", "mActionIncreaseContrast", "mActionIncreaseGamma"),
            ("mActionDecreaseBrightness", "mActionDecreaseContrast", "mActionDecreaseGamma"),
        )),
        ("Raster Plugins", (("mRasterToolBar", None),), (), ICONS),
    )),
    ("Mesh", (
        ("Calculator", (("@", ("mActionShowMeshCalculator", "mActionReindexMesh")),),
         ("mActionShowMeshCalculator",), LABELS),
        ("Mesh Editing", (("mMeshToolBar", None),), (), LABELS),
        ("More", (("menu", ("mMeshMenu",)),), (), LABELS),
    )),
    ("Processing", (
        ("Toolbox", (("@", ("toolboxAction", "modelerAction", "mMenuProjectModels")),),
         ("toolboxAction", "modelerAction"), LABELS),
        ("Results", (("@", ("historyAction", "resultsViewer", "editInPlaceFeatures")),), (), LABELS),
        ("More", (("menu", ("processing",)),), (), LABELS),
    )),
    ("GPS", (
        ("Connection", (("mGpsToolBar", ("mConnectAction", "mRecenterAction")),), ("mConnectAction",), LABELS),
        ("Tracking", (("mGpsToolBar", (
            "mDestinationLayerButtonAction", "mAddTrackVertexAction", "mCreateFeatureAction",
            "mResetFeatureAction")),), (), LABELS),
        ("Display", (("mGpsToolBar", None),), (), LABELS),
    )),
    ("Plugins", (
        ("Plugins", (("@", ("mActionManagePlugins",)),), ("mActionManagePlugins",), LABELS),
        ("Python", (("mPluginToolBar", None),), (), AUTO),
        ("Plugin Menus", (("menu", ("mPluginMenu",)),), (), LABELS),
        ("Database", (("mDatabaseToolBar", None), ("menu", ("mDatabaseMenu",))), ("dbManager",), LABELS),
        ("Web", (("mWebToolBar", None), ("menu", ("mWebMenu",))), ("action_run",), LABELS),
    )),
    ("Settings", (
        ("Options", (("@", ("mActionOptions",)),), ("mActionOptions",), LABELS),
        ("Customize", (("@", (
            "mActionConfigureShortcuts", "mActionCustomization", "mActionStyleManager", "mActionCustomProjection")),),
         (), LABELS),
        ("Profiles", (("@", ("mUserProfileMenu",)),), (), LABELS),
        ("More", (("menu", ("mSettingsMenu",)),), (), LABELS),
    )),
    ("Help", (
        ("Help", (("@", ("mActionHelpContents", "mActionHelpAPI", "mActionHelpPyQgisAPI", "mMenuPluginHelp")),),
         ("mActionHelpContents",), LABELS),
        ("QGIS", (("@", ("mActionQgisHomePage", "mActionCheckQgisVersion", "mActionAbout")),), ("mActionAbout",),
         LABELS),
        ("Community", (("@", (
            "mActionReportaBug", "mActionGetInvolved", "mActionNeedSupport", "mActionDonate", "mActionSponsors")),),
         (), LABELS),
        ("More", (("menu", ("mHelpMenu",)),), (), LABELS),
    )),
)
# The tabs' and groups' names stay in English here: the code compares them
# (PLUGIN_TAB) and QGIS's settings keep the tab shown by its name
# (TAB_SETTING), whatever the language. They are translated where shown.
# The Plugins tab's last group, for the menus plugins add to the menu bar.
MENUS_GROUP = "menus"
# The tab shown when none was chosen yet.
DEFAULT_TAB = "Home"
# Milliseconds before the tab shown is saved, after the last click.
TAB_SAVE_DELAY = 1000
# The pages not shown are built after startup (PREBUILD_DELAY ms), one
# every PREBUILD_STEP ms, so the first click on a tab needs no building.
PREBUILD_DELAY = 4000
PREBUILD_STEP = 60
# Menu items the ribbon leaves out: View > Toolbars (the ribbon stands for
# the toolbars) and submenus whose commands QGIS's tool buttons on the
# ribbon already offer (Measure, Select...).
SKIPPED_MENU_ITEMS = (
    "mToolbarMenu", "menuData_Filtering", "mMenuMeasure", "mMenuSelect", "mMenuEditAttributes", "m3DMapViewsMenu",
    "mMenuElevationProfiles", "menuImport_Export",
    # Web > MetaSearch: its button is on the Web toolbar, its help in Help >
    # Plugins.
    "MetaSearch",
)
# Icons for commands QGIS gives none (studio_icons ICON_MAP names), by
# action or menu objectName; GENERIC_MENU_ICON for other icon-less menus.
ICON_FALLBACKS = {
    "mActionCloseProject": "ribbon/close.svg", "mActionExit": "ribbon/exit.svg",
    "mActionRevertProject": "ribbon/revert.svg", "mActionSnappingOptions": "ribbon/snapping.svg",
    "mActionReselect": "ribbon/reselect.svg",
    "mActionDxfExport": "ribbon/export.svg", "mActionDwgImport": "ribbon/import.svg",
    "mProjectFromTemplateMenu": "ribbon/template.svg", "mRecentProjectsMenu": "ribbon/recent.svg",
    "mProjectFromStorageMenu": "ribbon/open-from.svg", "mProjectToStorageMenu": "ribbon/save-to.svg",
    "mLayoutsMenu": "ribbon/layouts.svg", "mMenuProjectModels": "ribbon/models.svg",
    "mMenuPasteAs": "ribbon/paste-as.svg", "mMenuAnnotation": "ribbon/annotation.svg",
    "mActionManage3DMapViews": "ribbon/manage.svg", "mActionManageElevationProfiles": "ribbon/manage.svg",
    "mMenuDecorations": "ribbon/decorations.svg", "mMenuPreviewMode": "ribbon/preview.svg",
    "mMenuLayerVisibility": "ribbon/preview.svg", "mPanelMenu": "ribbon/panels.svg",
    "mActionToggleFullScreen": "ribbon/full-screen.svg", "mActionTogglePanelsVisibility": "ribbon/panels.svg",
    "mActionToggleMapOnly": "ribbon/map-only.svg",
    "mAddLayerMenu": "ribbon/add-layer.svg", "mNewLayerMenu": "ribbon/create-layer.svg",
    "mActionEmbedLayers": "ribbon/embed.svg", "mActionAddLayerDefinition": "ribbon/layer-definition.svg",
    "mMenuFilterTable": "ribbon/filter.svg", "mActionLayerSaveAs": "ribbon/export.svg",
    "mActionSaveLayerDefinition": "ribbon/layer-definition.svg", "mActionSetLayerScaleVisibility": "ribbon/scale-visibility.svg",
    "mActionSetLayerCRS": "ribbon/crs.svg", "mActionSetProjectCRSFromLayer": "ribbon/project-crs.svg",
    "mActionLayerProperties": "ribbon/properties.svg", "mActionLayerSubsetString": "ribbon/filter.svg",
    "mUserProfileMenu": "ribbon/profiles.svg", "mActionShowMeshCalculator": "ribbon/calculator.svg",
    "mActionHelpAPI": "ribbon/docs.svg", "mActionHelpPyQgisAPI": "ribbon/docs.svg", "mMenuPluginHelp": "ribbon/docs.svg",
    "mActionReportaBug": "ribbon/bug.svg", "mActionDonate": "ribbon/donate.svg",
    "mActionGetInvolved": "ribbon/community.svg", "mActionNeedSupport": "ribbon/support.svg",
    "MetaSearch": "ribbon/web.svg",
}
# Icon-less menus (mostly plugins' menus) get a gear, as this plugin's own.
GENERIC_MENU_ICON = "ribbon/manage.svg"
# The tab other toolbars (plugins') get a group on, and the toolbar whose
# actions are the buttons right of the tabs.
PLUGIN_TAB = "Plugins"
CORNER_TOOLBAR = "mHelpToolBar"

# Shorter labels than the actions' own (tooltips keep the full text), by
# objectName; for QGIS's tool buttons, the group's name for whichever tool
# is chosen. In English, translated by own_label().
LABELS_BY_NAME = {
    "mActionNewProject": "New", "mActionOpenProject": "Open", "mActionSaveProject": "Save",
    "mActionNewPrintLayout": "New Layout", "mActionShowLayoutManager": "Layouts",
    "mActionStyleManager": "Style Manager",
    "ActionSelect": "Select", "ActionDeselection": "Deselect", "mActionReselect": "Reselect",
    "mActionZoomIn": "Zoom In", "mActionZoomOut": "Zoom Out", "mActionZoomFullExtent": "Full Extent",
    "mActionIdentify": "Identify", "ActionOpenTable": "Attribute Table", "mActionOpenFieldCalc": "Field Calculator",
    "mActionStatisticalSummary": "Statistics", "mActionShowProcessingToolbox": "Toolbox",
    "ActionMeasure": "Measure", "mActionMapTips": "Map Tips", "ActionFeatureAction": "Actions",
    "mActionDataSourceManager": "Data Source Manager",
    "mActionAddOgrLayer": "Vector", "mActionAddRasterLayer": "Raster", "mActionAddMeshLayer": "Mesh",
    "mActionAddDelimitedText": "Delimited Text", "mActionAddSpatiaLiteLayer": "SpatiaLite",
    "mActionAddVirtualLayer": "Virtual", "ActionAddDbLayer": "Database", "mActionAddWmsLayer": "WMS/WMTS",
    "mActionAddWcsLayer": "WCS", "mActionAddWfsLayer": "WFS", "mActionAddStacLayer": "STAC",
    "ActionNewLayer": "Other Layer",
    "mActionNewGeoPackageLayer": "GeoPackage Layer", "mActionNewVectorLayer": "Shapefile",
    "mActionNewSpatiaLiteLayer": "SpatiaLite", "mActionNewMemoryLayer": "Scratch Layer",
    "mActionNewMeshLayer": "Mesh Layer", "mActionNewVirtualLayer": "Virtual Layer",
    "mActionToggleEditing": "Toggle Editing", "mActionSaveLayerEdits": "Save Edits", "mActionAllEdits": "All Edits",
    "mActionAddFeature": "Add Feature", "ActionVertexTool": "Vertex Tool", "mDigitizeModeToolButton": "Digitize Mode",
    "mActionMultiEditAttributes": "Edit Attributes", "mActionDeleteSelected": "Delete",
    "mActionCutFeatures": "Cut", "mActionCopyFeatures": "Copy", "mActionPasteFeatures": "Paste",
    "mActionUndo": "Undo", "mActionRedo": "Redo",
    "mEnableAction": "Advanced Digitizing",
    "ActionMoveFeatureTool": "Move", "mActionRotateFeature": "Rotate", "mActionScaleFeature": "Scale",
    "mActionSimplifyFeature": "Simplify", "mActionOffsetCurve": "Offset Curve", "mActionReverseLine": "Reverse Line",
    "mActionAddRing": "Add Ring", "mActionAddPart": "Add Part", "mActionFillRing": "Fill Ring",
    "mActionDeleteRing": "Delete Ring", "mActionDeletePart": "Delete Part",
    "mActionReshapeFeatures": "Reshape", "mActionChamferFillet": "Chamfer/Fillet",
    "mActionTrimExtendFeature": "Trim/Extend", "mActionSplitFeatures": "Split Features",
    "mActionSplitParts": "Split Parts", "mActionMergeFeatures": "Merge Features",
    "mActionMergeFeatureAttributes": "Merge Attributes", "ActionPointSymbolTools": "Point Symbols",
    "mActionLabeling": "Labels", "mActionDiagramProperties": "Diagrams",
    "mActionShowPinnedLabels": "Pinned Labels", "mActionShowUnplacedLabels": "Unplaced Labels",
    "mActionPinLabels": "Pin/Unpin", "mActionShowHideLabels": "Show/Hide", "mActionMoveLabel": "Move",
    "mActionRotateLabel": "Rotate", "mActionChangeLabelProperties": "Properties",
    "annotationLayerToolButtonAction": "Annotation Layer", "mActionSelectAnnotation": "Select",
    "mActionModifyAnnotation": "Edit Nodes", "ActionAnnotation": "Map Annotations",
    "mActionNewMapCanvas": "New Map View", "mActionNew3DMapCanvas": "New 3D Map View",
    "mActionNewBookmark": "New Bookmark", "mActionShowBookmarks": "Bookmarks",
    "mActionTemporalController": "Temporal Controller",
    "mActionShowRasterCalculator": "Raster Calculator", "mActionShowGeoreferencer": "Georeferencer",
    "mActionShowMeshCalculator": "Mesh Calculator",
    "mConnectAction": "Connect", "mRecenterAction": "Recenter",
    "mDestinationLayerButtonAction": "Destination Layer", "mAddTrackVertexAction": "Add Vertex",
    "mCreateFeatureAction": "Create Feature", "mResetFeatureAction": "Reset Track",
    "mShowInfoAction": "Information", "mSettingsMenuAction": "Settings",
    "mActionShowPythonDialog": "Python Console",
    # Menu commands and menus (by the menu's objectName).
    "mActionSaveProjectAs": "Save As", "mActionRevertProject": "Revert", "mActionCloseProject": "Close",
    "mActionExit": "Exit QGIS", "mProjectFromTemplateMenu": "From Template", "mRecentProjectsMenu": "Recent",
    "mProjectFromStorageMenu": "Open From", "mProjectToStorageMenu": "Save To",
    "mActionProjectProperties": "Properties", "mActionSnappingOptions": "Snapping Options",
    "mActionSaveMapAsImage": "Export Image", "mActionSaveMapAsPdf": "Export PDF", "mActionDxfExport": "Export DXF",
    "mActionDwgImport": "Import DWG/DXF", "mActionNewReport": "New Report", "mLayoutsMenu": "Open Layout",
    "mMenuProjectModels": "Project Models", "mMenuPasteAs": "Paste As",
    "mActionNew3DMapCanvasGlobe": "New 3D Globe", "mActionManage3DMapViews": "Manage 3D Views",
    "mActionShowBookmarkManager": "Bookmark Manager", "mActionElevationProfile": "Elevation Profile",
    "mActionManageElevationProfiles": "Manage Profiles", "mActionElevationController": "Elevation Controller",
    "mMenuDecorations": "Decorations", "mMenuPreviewMode": "Preview Mode", "mMenuLayerVisibility": "Layer Visibility",
    "mPanelMenu": "Panels", "mActionToggleFullScreen": "Full Screen", "mActionTogglePanelsVisibility": "Hide Panels",
    "mActionToggleMapOnly": "Map Only",
    "mAddLayerMenu": "All Layer Types", "mNewLayerMenu": "All New Layers", "mActionEmbedLayers": "Embed Layers",
    "mActionAddLayerDefinition": "Layer Definition", "mActionLayerProperties": "Layer Properties",
    "mActionLayerSubsetString": "Filter", "mActionDuplicateLayer": "Duplicate", "mActionSetLayerCRS": "Set Layer CRS",
    "mActionSetProjectCRSFromLayer": "Set Project CRS", "mActionSetLayerScaleVisibility": "Scale Visibility",
    "mActionLayerSaveAs": "Save As", "mActionSaveLayerDefinition": "Save as Definition",
    "mActionRemoveLayer": "Remove", "mActionCopyStyle": "Copy Style", "mActionPasteStyle": "Paste Style",
    "mActionCopyLayer": "Copy Layer", "mActionPasteLayer": "Paste Layer",
    "mActionAddToOverview": "Show in Overview", "mActionAddAllToOverview": "Show All",
    "mActionRemoveAllFromOverview": "Hide All", "mActionReindexMesh": "Reindex",
    "toolboxAction": "Processing", "modelerAction": "Model Designer", "historyAction": "History",
    "resultsViewer": "Results Viewer", "editInPlaceFeatures": "Edit In-Place", "optionsAction": "Options",
    "mActionManagePlugins": "Manage Plugins", "dbManager": "DB Manager", "mActionQueryHistory": "Query History",
    "mActionOptions": "Options", "mActionConfigureShortcuts": "Shortcuts", "mActionCustomization": "Customization",
    "mActionCustomProjection": "Custom CRS", "mUserProfileMenu": "User Profiles",
    "mActionHelpContents": "Help", "mActionHelpAPI": "C++ API", "mActionHelpPyQgisAPI": "PyQGIS API",
    "mMenuPluginHelp": "Plugin Help", "mActionQgisHomePage": "Home Page", "mActionCheckQgisVersion": "Check Version",
    "mActionAbout": "About", "mActionReportaBug": "Report Issue", "mActionGetInvolved": "Get Involved",
    "mActionNeedSupport": "Support", "mActionDonate": "Donate", "mActionSponsors": "Sponsors",
}
# Widgets QGIS puts on toolbars that the ribbon leaves out: the snapping
# widget's own container (its buttons and fields are on the ribbon).
SKIPPED_WIDGETS = ("QgsSnappingWidget",)


def own_label(name):
    """The shorter label of the action or menu called `name`, translated;
    None without one."""
    label = LABELS_BY_NAME.get(name)
    return tr(label, BUTTON) if label else None


def clean(text):
    """An action's text as a label: no mnemonic, ellipsis or markup."""
    text = re.sub(r"<[^>]+>", "", (text or "").replace("&&", "\0").replace("&", "").replace("\0", "&"))
    return text.replace("…", "").replace("...", "").strip()


def two_lines(text):
    """A large button's label on at most two lines, broken at the space
    nearest the middle."""
    if len(text) <= 9 or " " not in text:
        return text
    middle = len(text) / 2
    spaces = [i for i, char in enumerate(text) if char == " "]
    cut = min(spaces, key=lambda i: abs(i - middle))
    return text[:cut] + "\n" + text[cut + 1:]


def _uses_widget_actions(menu):
    return menu is not None and any(isinstance(a, QWidgetAction) for a in menu.actions())


def _key(action):
    """An action's name in TABS and the tables above: its objectName, or for
    a menu's own action (which has none) the menu's."""
    if action.objectName():
        return action.objectName()
    menu = menu_of(action)
    return menu.objectName() if menu is not None else ""


# Small buttons: a space before the label, so it does not touch an icon
# that fills its square (Qt leaves about 2 px between them).
LABEL_LEAD = " "


class _Button(QToolButton):
    """A ribbon button. With a fixed `label`, it keeps it when its action
    changes (QToolButton takes the action's text again on every change)."""

    def __init__(self, kind, label="", parent=None):
        super().__init__(parent)
        self._label = label
        self._lead = LABEL_LEAD if kind == "small" else ""
        self._placeholder = None
        self.setProperty("studioRibbon", kind)
        # Compact rows are 2 px lower: less padding (style.qss). Set before
        # the stylesheet first polishes the button.
        if DENSITY == "compact":
            self.setProperty("studioDensity", "compact")
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def actionEvent(self, event):  # pylint: disable=invalid-name
        super().actionEvent(event)
        if event.type() != QEvent.Type.ActionChanged:
            return
        if self._label and self.text() != self._lead + self._label:
            self.setText(self._lead + self._label)
        if self._placeholder is not None and self.icon().isNull():
            self.setIcon(self._placeholder)

    def set_placeholder(self, size):
        """An empty icon for an action without one, so its label lines up
        with its neighbours'."""
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        self._placeholder = QIcon(pixmap)
        self.setIcon(self._placeholder)

    def set_fallback_icon(self, icon):
        """An icon for an action without one, kept when the action changes."""
        self._placeholder = icon
        self.setIcon(icon)

    def set_label(self, label):
        self._label = label
        if label:
            self.setText(self._lead + label)

    def follow(self, source):
        """As a clone of QGIS's tool button `source`: show the tool it holds
        whenever another is chosen, also on another tab's clone of it."""
        self._source = source
        source.triggered.connect(self.sync)

    def sync(self, *_args):
        source = getattr(self, "_source", None)
        if source is None or sip.isdeleted(source):
            return
        current = source.defaultAction()
        if current is None:
            return
        mine = self.defaultAction()
        if mine is None or sip.unwrapinstance(mine) != sip.unwrapinstance(current):
            self.setDefaultAction(current)
            self.set_label(self._label)


class _BorrowingMenu(QMenu):
    """A menu showing another menu's actions while it is open. A menu
    holding widgets (QWidgetAction: a spin box...) closes again at once when
    shown for a button other than its own, and a widget can only be in one
    menu: the actions move here while this one is open and go back when it
    closes. A command picked here is announced by the source menu too
    (QMenu.triggered), as if picked there: QGIS acts on some menus' signal,
    not the command's (Digitize Mode switches the digitizing technique
    that way, issue #11)."""

    def __init__(self, source, parent):
        super().__init__(parent)
        self._source = source
        self._borrowed = []
        self.aboutToShow.connect(self._borrow)
        self.aboutToHide.connect(lambda: QTimer.singleShot(0, self._give_back))
        self.triggered.connect(self._announce)

    def _announce(self, action):
        if not sip.isdeleted(self._source):
            self._source.triggered.emit(action)
        # the ribbon button showing it follows the tool QGIS now holds
        button = self.parent()
        if hasattr(button, "sync"):
            QTimer.singleShot(0, button.sync)

    def _borrow(self):
        if self._borrowed or sip.isdeleted(self._source):
            return
        self._borrowed = self._source.actions()
        for action in self._borrowed:
            self._source.removeAction(action)
        self.addActions(self._borrowed)

    def _give_back(self):
        if sip.isdeleted(self) or sip.isdeleted(self._source) or not self._borrowed:
            return
        for action in self._borrowed:
            self.removeAction(action)
        self._source.addActions(self._borrowed)
        self._borrowed = []


class _Tabs(QTabBar):
    """The ribbon's tabs: the current one's name underlined in the accent
    (the palette's Link colour), as wide as the name, which a stylesheet
    cannot size."""

    UNDERLINE = 2
    GAP = 3  # between the underline and the tab's bottom edge
    # Compact tabs: lower, so a pixel row stays clear between it and the
    # name (style.qss gives compact tabs a pixel more below the name), as
    # in standard tabs; at 2 it touched the name.
    COMPACT_GAP = 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self.gap = self.GAP
        # Tabs can be dragged into another order; their data is the index
        # of their page, which never changes.
        self.setMovable(True)
        self._pressed = None
        self._dragged = False

    def initStyleOption(self, option, index):  # pylint: disable=invalid-name
        """The Project tab is the coloured one (style.qss, :first), wherever
        it was moved, and no other."""
        super().initStyleOption(option, index)
        place = option.TabPosition
        option.position = place.Beginning if self.tabData(index) == 0 else place.Middle

    def mousePressEvent(self, event):  # pylint: disable=invalid-name
        self._pressed = event.pos() if event.button() == Qt.MouseButton.LeftButton else None
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # pylint: disable=invalid-name
        if self._pressed is not None and not self._dragged:
            self._dragged = ((event.pos() - self._pressed).manhattanLength() > QApplication.startDragDistance())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):  # pylint: disable=invalid-name
        self._pressed, self._dragged = None, False
        super().mouseReleaseEvent(event)
        self.update()

    def paintEvent(self, event):  # pylint: disable=invalid-name
        super().paintEvent(event)
        index = self.currentIndex()
        # The Project tab is a coloured button (style.qss): no underline on
        # it; none either while a tab is dragged (it is away from its place).
        if index < 0 or self.tabData(index) == 0 or self._dragged:
            return
        tab = self.tabRect(index)
        width = self.fontMetrics().horizontalAdvance(self.tabText(index)) + 4
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.palette().color(QPalette.ColorRole.Link))
        y = tab.bottom() + 1 - self.gap - self.UNDERLINE
        painter.drawRoundedRect(tab.center().x() + 1 - width // 2, y, width, self.UNDERLINE, 1, 1)
        painter.end()


# The arrows over a page too wide for the window: width (px) and the
# repeat interval (ms) while one is held down.
SCROLL_ARROW = 18
SCROLL_REPEAT = 120


class Ribbon(QWidget):
    """The tabs and the current page (see the module docstring). Pages
    are built by `build(index, page)` when first shown and after
    invalidate(). A page's index is its place in TABS; its tab's place on
    the tab bar is the user's choice (see page_at, arrange)."""

    def __init__(self, titles, build, corner, parent=None):
        super().__init__(parent)
        self.setObjectName("studioRibbon")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._build = build
        self._built = set()
        # A page's height (see page_height), set by the ribbon's owner.
        self.page_height = page_height(studio_toolbars.title_font())
        layout = QVBoxLayout(self)
        # Room under the page for the ribbon's bottom line (none when
        # collapsed: the tab row's line closes the ribbon off then).
        layout.setContentsMargins(0, 0, 0, 1)
        layout.setSpacing(0)
        # The tab row draws the line over the page; the current tab, a
        # child drawn after it, covers the line where it opens into the page.
        bar = QWidget()
        bar.setObjectName("studioRibbonBar")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._top = top = QHBoxLayout(bar)
        # Room above the tabs: the ribbon is the window's top row.
        top.setContentsMargins(6, BAR_TOP, 6, 0)
        top.setSpacing(2)
        self.tabs = _Tabs()
        self.tabs.setObjectName("studioRibbonTabs")
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for index, title in enumerate(titles):
            self.tabs.setTabData(self.tabs.addTab(title), index)
        top.addWidget(self.tabs, 0, Qt.AlignmentFlag.AlignBottom)
        top.addStretch(1)
        # Help and collapse centred on the tabs' names, which sit below
        # the row's middle (the tabs' top margin).
        self._buttons = buttons = QHBoxLayout()
        buttons.setContentsMargins(0, TAB_TOP, 0, 0)
        buttons.setSpacing(2)
        buttons.addWidget(corner)
        self.collapse = QToolButton()
        self.collapse.setObjectName("studioRibbonCollapse")
        self.collapse.setAutoRaise(True)
        self.collapse.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.collapse.setCheckable(True)
        self.collapse.setToolTip(tr("Collapse the ribbon to its tabs (double-click a tab)"))
        self.collapse.toggled.connect(self.set_collapsed)
        buttons.addWidget(self.collapse)
        top.addLayout(buttons)
        layout.addWidget(bar)
        self.pages = QStackedWidget()
        self.pages.setObjectName("studioRibbonPages")
        for _title in titles:
            page = QScrollArea()
            page.setObjectName("studioRibbonPage")
            page.setFrameShape(QFrame.Shape.NoFrame)
            page.setWidgetResizable(True)
            # No scroll bar: the ribbon keeps one height (a change would lay
            # the whole window out again); the wheel scrolls a wide page.
            page.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            page.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.pages.addWidget(page)
        layout.addWidget(self.pages)
        # A page wider than the window: arrows over its ends, each shown
        # while there is more to see on its side (the wheel scrolls too).
        self._arrows = {}
        for side, step in (("left", -1), ("right", 1)):
            arrow = QToolButton(self.pages)
            arrow.setObjectName("studioRibbonScroll")
            arrow.setProperty("side", side)
            arrow.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            arrow.setAutoRepeat(True)
            arrow.setAutoRepeatInterval(SCROLL_REPEAT)
            arrow.setToolTip(tr("More commands"))
            arrow.clicked.connect(lambda _checked=False, step=step: self._scroll_by(step))
            arrow.hide()
            self._arrows[side] = arrow
        for index in range(self.pages.count()):
            bar = self.pages.widget(index).horizontalScrollBar()
            bar.rangeChanged.connect(self._place_arrows)
            bar.valueChanged.connect(self._place_arrows)
        self.pages.currentChanged.connect(self._place_arrows)
        self.pages.installEventFilter(self)
        self.tabs.currentChanged.connect(self._show_page)
        self.tabs.tabBarDoubleClicked.connect(lambda _index: self.collapse.toggle())
        self.tabs.tabBarClicked.connect(self._tab_clicked)

    def page_at(self, place):
        """The page of the tab at `place` on the tab bar (-1: none)."""
        page = self.tabs.tabData(place)
        return -1 if page is None else page

    def order(self):
        """The pages in the tabs' order."""
        return [self.page_at(place) for place in range(self.tabs.count())]

    def arrange(self, pages):
        """Put the tabs in the order of their `pages`, without a signal."""
        blocked = self.tabs.blockSignals(True)
        for place, page in enumerate(pages):
            now = self.order().index(page)
            if now != place:
                self.tabs.moveTab(now, place)
        self.tabs.blockSignals(blocked)

    def show_tab(self, index):
        place = self.order().index(max(0, min(index, self.tabs.count() - 1)))
        if self.tabs.currentIndex() != place:
            self.tabs.setCurrentIndex(place)
        else:
            self._show_page(place)

    def invalidate(self, index):
        """The page's toolbars changed: built again now if it shows, else
        when it is next shown."""
        self._built.discard(index)
        if index == self.page_at(self.tabs.currentIndex()):
            self._show_page(self.tabs.currentIndex())

    def _show_page(self, place):
        index = self.page_at(place)
        if index < 0:
            return
        self._ensure_built(index)
        self.pages.setCurrentIndex(index)
        self._fit_height()

    def _ensure_built(self, index):
        if index not in self._built:
            self._built.add(index)
            page = self.pages.widget(index)
            old = page.takeWidget()
            page.setWidget(self._build(index, old))

    def prebuild_next(self):
        """Build one page not built yet (in idle time, so the first click
        on each tab shows it at once); False when every page is built."""
        for index in range(self.pages.count()):
            if index not in self._built:
                self._ensure_built(index)
                return True
        return False

    def _tab_clicked(self, _index):
        # Collapsed: a tab shows its page again.
        if self.collapse.isChecked():
            self.collapse.setChecked(False)

    def set_collapsed(self, collapsed):
        if self.collapse.isChecked() != collapsed:
            self.collapse.setChecked(collapsed)
            return
        self.collapse.setProperty("collapsed", "true" if collapsed else None)
        self.collapse.style().unpolish(self.collapse)
        self.collapse.style().polish(self.collapse)
        # Collapsed, the current tab opens into no page: a plain tab, its
        # name still underlined (style.qss, [collapsed]).
        self.tabs.setProperty("collapsed", "true" if collapsed else None)
        self.tabs.style().unpolish(self.tabs)
        self.tabs.style().polish(self.tabs)
        self.layout().setContentsMargins(0, 0, 0, 0 if collapsed else 1)
        self.pages.setVisible(not collapsed)
        self._fit_height()

    def set_density(self, density):
        """Tabs in `density` (DENSITIES): compact ones have less padding
        (style.qss, [density=\"compact\"]) and less room above them."""
        compact = density == "compact"
        value = "compact" if compact else None
        if self.tabs.property("density") == value:
            return
        self._top.setContentsMargins(6, COMPACT_BAR_TOP if compact else BAR_TOP, 6, 0)
        self._buttons.setContentsMargins(0, COMPACT_TAB_TOP if compact else TAB_TOP, 0, 0)
        self.tabs.gap = _Tabs.COMPACT_GAP if compact else _Tabs.GAP
        for widget in (self.tabs, self.collapse):
            widget.setProperty("density", value)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            # A tab bar keeps its tabs' sizes until its style changes.
            QApplication.sendEvent(widget, QEvent(QEvent.Type.StyleChange))
        # Compact tabs' names at most COMPACT_TAB_FONT px (the UI font's
        # otherwise, as before).
        self.tabs.setFont(QFont())
        if compact:
            font = QFont(self.tabs.font())
            if QFontInfo(font).pixelSize() > COMPACT_TAB_FONT:
                font.setPixelSize(COMPACT_TAB_FONT)
                self.tabs.setFont(font)
        self.tabs.update()

    def eventFilter(self, watched, event):  # pylint: disable=invalid-name
        if watched is self.pages and event.type() == QEvent.Type.Resize:
            self._place_arrows()
        return False

    def _current_bar(self):
        page = self.pages.currentWidget()
        return page.horizontalScrollBar() if page is not None else None

    def _place_arrows(self, *_args):
        if sip.isdeleted(self.pages):
            return
        bar = self._current_bar()
        width, height = self.pages.width(), self.pages.height()
        left, right = self._arrows["left"], self._arrows["right"]
        left.setGeometry(0, 0, SCROLL_ARROW, height)
        right.setGeometry(width - SCROLL_ARROW, 0, SCROLL_ARROW, height)
        left.setVisible(bar is not None and bar.value() > bar.minimum())
        right.setVisible(bar is not None and bar.value() < bar.maximum())
        left.raise_()
        right.raise_()

    def _scroll_by(self, step):
        bar = self._current_bar()
        if bar is not None:
            bar.setValue(bar.value() + step * max(bar.pageStep() // 3, 40))

    def wheelEvent(self, event):  # pylint: disable=invalid-name
        """The wheel scrolls a page wider than the window sideways."""
        page = self.pages.currentWidget()
        bar = page.horizontalScrollBar() if page is not None else None
        if bar is None or bar.maximum() <= 0:
            super().wheelEvent(event)
            return
        delta = event.angleDelta().y() or event.angleDelta().x()
        bar.setValue(bar.value() - delta)
        event.accept()

    def fit_height(self):
        """Take a new page_height at once."""
        self._fit_height()

    def _fit_height(self):
        """The pages' one height (see page_height)."""
        if self.pages.height() != self.page_height or self.pages.minimumHeight() != self.page_height:
            self.pages.setFixedHeight(self.page_height)


def set_menu_bar_folded(window, folded):
    """The menu bar folded away while the ribbon shows (its commands are on
    the ribbon's tabs): no height and no line (style.qss,
    QMenuBar[studioRibbon]). Not hidden: Alt with a menu's letter (Alt+P
    for Project...) opens it only from a visible menu bar."""
    menu_bar = window.menuBar()
    if menu_bar is None or bool(menu_bar.property("studioRibbon")) == folded:
        return
    menu_bar.setProperty("studioRibbon", True if folded else None)
    menu_bar.style().unpolish(menu_bar)
    menu_bar.style().polish(menu_bar)
    # After polishing, which restores the size limits a stylesheet saw.
    menu_bar.setMaximumHeight(0 if folded else QWIDGETSIZE_MAX)


def page_height(caption_font, position="bottom"):
    """A page's height: a group's buttons and margins, and its name's line
    when the name goes above or below them (a name left of the buttons, or
    none, takes no height)."""
    caption = SPACING + QFontMetrics(caption_font).height() if position in ("top", "bottom") else 0
    return GROUP_MARGINS[1] + BODY + caption + GROUP_MARGINS[3]


class _Caption(QLabel):
    """A group's name: across, or reading upwards left of the buttons
    (`upright`: a column as wide as a line of text, at the group's left
    edge), in the stylesheet's caption colour (QLabel#studioRibbonCaption)."""

    def __init__(self, text, upright, font, parent=None):
        super().__init__(text, parent)
        self.setObjectName("studioRibbonCaption")
        self.setFont(font)
        self._upright = upright
        if upright:
            metrics = QFontMetrics(font)
            self._upright_size = QSize(metrics.height(), metrics.horizontalAdvance(text) + 2)
            self.setFixedWidth(self._upright_size.width())

    def sizeHint(self):  # pylint: disable=invalid-name
        return self._upright_size if self._upright else super().sizeHint()

    def minimumSizeHint(self):  # pylint: disable=invalid-name
        return self._upright_size if self._upright else super().minimumSizeHint()

    def paintEvent(self, event):  # pylint: disable=invalid-name
        if not self._upright:
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.translate(0, self.height())
        painter.rotate(-90)
        painter.drawText(QRect(0, 0, self.height(), self.width()), Qt.AlignmentFlag.AlignCenter, self.text())
        painter.end()


class StudioRibbon(QObject):
    """Shows the ribbon in place of the main window's toolbars and keeps it
    up to date (see the module docstring)."""

    WINDOW_EVENTS = (QEvent.Type.ChildPolished,)
    MENU_BAR_EVENTS = (QEvent.Type.StyleChange, QEvent.Type.ActionAdded, QEvent.Type.ActionRemoved)
    MENU_EVENTS = (QEvent.Type.ActionAdded, QEvent.Type.ActionRemoved)
    TOOLBAR_EVENTS = (QEvent.Type.ActionAdded, QEvent.Type.ActionRemoved, QEvent.Type.ActionChanged)

    def __init__(self, iface, hub, icons=None):
        super().__init__()
        self._iface = iface
        self._hub = hub
        # The plugin's IconSwapper: the theme's icons for the commands
        # placed (swap_action), also those QGIS gives none (adopt); the
        # actions given one.
        self._icons = icons
        self._adopted = []
        self._window = None
        self._host = None
        self._ribbon = None
        # The order of the tabs and their groups (activate reads it), and
        # the dialog changing it while open.
        self._layout = None
        self._customize = None
        # The tab shown, saved when the tabs rest (see _tab_changed).
        self._tab = None
        self._tab_timer = QTimer(self)
        self._tab_timer.setSingleShot(True)
        self._tab_timer.setInterval(TAB_SAVE_DELAY)
        self._tab_timer.timeout.connect(self._save_tab)
        # Toolbars hidden for the ribbon (by objectName, so they survive a
        # session), toolbars watched, and the tab index of each toolbar's
        # groups (QGIS's own; others are on PLUGIN_TAB).
        self._hidden = []
        self._watched = []
        self._tab_of = {}
        # The tab indexes of each menu whose items a group shows ("menu"
        # sources), the menus watched, and every name TABS places itself.
        self._menu_tabs = {}
        self._menus = {}
        self._placed_names = set()
        for index, (_title, groups) in enumerate(TABS):
            for group in groups:
                for source, names in group[1]:
                    if source == "menu":
                        for name in names:
                            self._menu_tabs.setdefault(name, set()).add(index)
                        continue
                    self._placed_names.update(names or ())
                    if source != "@":
                        self._tab_of.setdefault(source, set()).add(index)
        # Actions named in TABS, per toolbar: a group listing none takes
        # the others.
        self._named = {}
        for _title, groups in TABS:
            for group in groups:
                for toolbar, names in group[1]:
                    if toolbar not in ("@", "menu"):
                        self._named.setdefault(toolbar, set()).update(names or ())
        # Names already on the ribbon while a page is built (see _covered).
        self._covered = set()
        self._on_toolbars = set()   # every toolbar action (see _build_page)
        # Widgets borrowed from toolbars: [(widget, toolbar, action)].
        self._borrowed = []
        # True while _reinsert takes a toolbar's action out and back in.
        self._reinserting = False
        # Action visibility as last seen, by C++ object (ActionChanged is
        # frequent; only a visibility change changes a page). Python ids
        # are no keys: QGIS's objects get a new wrapper on each access.
        self._visible = {}
        self._dirty = set()
        # The actions on the ribbon (by C++ object), as last built.
        self.placed = set()
        self._caption_font = studio_toolbars.title_font()
        # The groups' names: where they go and which name shows (see
        # set_style); the short names given on the page being built.
        self._caption_position = CAPTION_POSITION
        self._caption_names = CAPTION_NAMES
        self._shorts_taken = set()
        # The ribbon's density setting (DENSITIES).
        self._density = DEFAULT_DENSITY
        self._corner = None

    @property
    def active(self):
        return self._ribbon is not None

    def set_style(self, position, names, size, weight, ribbon_size="auto", density=DEFAULT_DENSITY):
        """The groups' names (where they go, which name shows, their font:
        studio_toolbars.POSITIONS, NAME_STYLES, TITLE_SIZES, WEIGHTS) and
        the ribbon's density (DENSITIES), as the plugin sets them
        (`ribbon_size`: no longer used, sizes follow QGIS's icon size). Pages
        are built again when any changed."""
        position = position if position in studio_toolbars.POSITIONS else CAPTION_POSITION
        names = names if names in studio_toolbars.NAME_STYLES else CAPTION_NAMES
        font = studio_toolbars.title_font(size, weight)
        density = density if density in DENSITIES else DEFAULT_DENSITY
        changed = (font, position, names) != (self._caption_font, self._caption_position, self._caption_names)
        self._caption_font, self._caption_position, self._caption_names = font, position, names
        self._density = density
        if self._ribbon is not None:
            self._apply_sizes(force=changed)

    def _toolbar_size(self):
        """QGIS's toolbar icon size, which the ribbon's sizes follow."""
        window = self._window
        return window.iconSize().width() if window is not None and not sip.isdeleted(window) else 24

    @staticmethod
    def _label_height():
        """The height of a large button's two-line label: in the font the
        stylesheet gives ribbon buttons (QGIS's font size setting)."""
        probe = QToolButton()
        probe.setProperty("studioRibbon", "large")
        probe.ensurePolished()
        height = 2 * probe.fontMetrics().height()
        probe.deleteLater()
        return height

    def _apply_sizes(self, force=False):
        """Use the sizes and density set (set_sizes); every page is built
        again when they changed (or `force`)."""
        changed = set_sizes(self._toolbar_size(), self._density, self._label_height())
        if self._ribbon is None:
            return
        self._ribbon.set_density(self._density)
        if changed or force:
            self._ribbon.page_height = page_height(self._caption_font, self._caption_position)
            self._ribbon.fit_height()
            if changed:
                self._fill_corner()  # Help's buttons, in the new row height
            for index in range(self._ribbon.tabs.count()):
                self._ribbon.invalidate(index)

    def refresh_sizes(self):
        """The screen's scaling changed (SCALED): the ribbon follows."""
        self._apply_sizes()

    def _icon_size_changed(self, *_args):
        """QGIS's toolbar icon size changed: the buttons and rows follow
        (unless the ribbon has a size of its own) and every page is built
        again in the new sizes."""
        window = self._window
        if self._ribbon is None or window is None or sip.isdeleted(window):
            return
        self._apply_sizes()

    # ---- Showing and hiding -----------------------------------------------

    def activate(self):
        if self._ribbon is not None:
            return
        window = self._iface.mainWindow()
        self._window = window
        # Buttons in the sizes of QGIS's toolbar icon size (followed live)
        # or the ribbon's own size, in the density set.
        set_sizes(self._toolbar_size(), self._density, self._label_height())
        window.iconSizeChanged.connect(self._icon_size_changed)
        self._hidden = []
        hidden_before = QgsSettings().value(HIDDEN_SETTING, [], type=list) or []
        for toolbar in self._toolbars():
            if toolbar.isVisible() or toolbar.objectName() in hidden_before:
                self._hidden.append(toolbar.objectName())
            toolbar.hide()
        QgsSettings().setValue(HIDDEN_SETTING, self._hidden)
        for toolbar in self._toolbars():
            self._watch(toolbar)
        self._hub.watch(window, self, self.WINDOW_EVENTS, self._window_event)
        self._corner = QWidget()
        self._corner.setObjectName("studioRibbonCorner")
        corner_layout = QHBoxLayout(self._corner)
        corner_layout.setContentsMargins(0, 0, 0, 0)
        corner_layout.setSpacing(2)
        self._watch_menus()
        self._ribbon = Ribbon([tr(title, TAB) for title, _groups in TABS], self._build_page, self._corner)
        self._layout = RibbonLayout()
        self._ribbon.arrange(self._page_order())
        self._ribbon.set_density(self._density)
        self._ribbon.page_height = page_height(self._caption_font, self._caption_position)
        self._fill_corner()
        host = self._host = QToolBar(tr("Ribbon"), window)
        host.setObjectName(HOST_NAME)
        host.setMovable(False)
        host.setFloatable(False)
        host.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        host.toggleViewAction().setVisible(False)
        host.addWidget(self._ribbon)
        # No room around the ribbon: the layout took the margins of a
        # plain toolbar (style.qss QToolBar padding) before the host had
        # its name and rule (QToolBar#studioRibbonHost).
        host.layout().setContentsMargins(0, 0, 0, 0)
        host.layout().setSpacing(0)
        first = next((t for t in self._toolbars() if window.toolBarArea(t) == Qt.ToolBarArea.TopToolBarArea), None)
        if first is not None:
            window.insertToolBar(first, host)
            window.insertToolBarBreak(first)
        else:
            window.addToolBar(Qt.ToolBarArea.TopToolBarArea, host)
        host.show()
        set_menu_bar_folded(window, True)
        if window.menuBar() is not None:
            self._hub.watch(window.menuBar(), self, self.MENU_BAR_EVENTS, self._menu_bar_event)
        settings = QgsSettings()
        self._ribbon.set_collapsed(settings.value(COLLAPSED_SETTING, False, type=bool))
        # The tab by its title (before 1.2's last tabs: by its index).
        titles = [title for title, _groups in TABS]
        tab = settings.value(TAB_SETTING, DEFAULT_TAB, type=str)
        self._ribbon.show_tab(titles.index(tab if tab in titles else DEFAULT_TAB))
        self._ribbon.tabs.currentChanged.connect(self._tab_changed)
        self._ribbon.tabs.tabMoved.connect(self._tab_moved)
        self._ribbon.tabs.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._ribbon.tabs.customContextMenuRequested.connect(self._tabs_menu)
        self._ribbon.collapse.toggled.connect(lambda collapsed: QgsSettings().setValue(COLLAPSED_SETTING, collapsed))
        QTimer.singleShot(PREBUILD_DELAY, self._prebuild)

    def _tab_changed(self, index):
        # Saved once the tabs rest: writing QGIS's settings costs a few
        # milliseconds, on every click while browsing the tabs.
        page = self._ribbon.page_at(index)
        if page >= 0:
            self._tab = TABS[page][0]
            self._tab_timer.start()

    def _save_tab(self):
        if self._tab is not None:
            QgsSettings().setValue(TAB_SETTING, self._tab)
            self._tab = None

    # ---- Order of tabs and groups (studio_layout) ---------------------------

    def _page_order(self):
        """The pages in the order the user gave their tabs."""
        titles = [title for title, _groups in TABS]
        return [titles.index(title) for title in self._layout.tabs(titles)]

    def _tab_moved(self, *_places):
        """A tab was dragged to another place."""
        titles = [title for title, _groups in TABS]
        self._layout.set_tabs([titles[page] for page in self._ribbon.order()], titles)
        if self._customize is not None and not sip.isdeleted(self._customize):
            self._customize.refresh()

    def _tabs_menu(self, position):
        menu = QMenu(self._ribbon)
        menu.addAction(tr("Customize Ribbon…")).triggered.connect(lambda _checked=False: self.customize())
        restore = menu.addAction(tr("Restore Default Order"))
        restore.setEnabled(self.arranged)
        restore.triggered.connect(lambda _checked=False: self.reset_layout())
        menu.exec(self._ribbon.tabs.mapToGlobal(position))
        menu.deleteLater()

    def customize(self, parent=None):
        """Show the dialog ordering the tabs and groups."""
        if self._ribbon is None:
            return
        if self._customize is None or sip.isdeleted(self._customize):
            self._customize = CustomizeDialog(self, parent or self._window)
            self._customize.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._customize.show()
        self._customize.raise_()
        self._customize.activateWindow()

    @property
    def arranged(self):
        """Whether the order differs from the default."""
        return self._layout is not None and self._layout.custom

    def current_tab(self):
        """The name (in TABS) of the tab shown."""
        page = self._ribbon.page_at(self._ribbon.tabs.currentIndex()) if self._ribbon is not None else -1
        return TABS[page][0] if page >= 0 else None

    def tab_entries(self):
        """[(name, title shown)] of the tabs, in their order."""
        return [(TABS[page][0], tr(TABS[page][0], TAB)) for page in self._page_order()]

    def _default_groups(self, tab):
        """{name: title shown} of a tab's groups, in the default order:
        TABS' own by their name, on PLUGIN_TAB one per other toolbar
        ("toolbar:" and its objectName or title) and MENUS_GROUP."""
        found = {name: tr(name, GROUP) for name, *_rest in TABS[self._tab_index(tab)][1]}
        if tab == PLUGIN_TAB:
            for name, toolbar in self._plugin_toolbars().items():
                found[name] = toolbar.windowTitle() or toolbar.objectName() or tr("Plugin", GROUP)
            found[MENUS_GROUP] = tr("Menus", GROUP)
        return found

    def group_entries(self, tab):
        """[(name, title shown)] of a tab's groups, in their order."""
        titles = self._default_groups(tab)
        return [(name, titles[name]) for name in self._layout.groups(tab, list(titles))]

    def arrange_tabs(self, names):
        self._layout.set_tabs(names, [title for title, _groups in TABS])
        if self._ribbon is not None:
            self._ribbon.arrange(self._page_order())

    def arrange_groups(self, tab, names):
        self._layout.set_groups(tab, names, list(self._default_groups(tab)))
        if self._ribbon is not None:
            self._ribbon.show_tab(self._tab_index(tab))
            self._ribbon.invalidate(self._tab_index(tab))

    def reset_layout(self):
        """The default order of tabs and groups again."""
        self._layout.reset()
        if self._ribbon is not None:
            self._ribbon.arrange(self._page_order())
            for index in range(len(TABS)):
                self._ribbon.invalidate(index)
        if self._customize is not None and not sip.isdeleted(self._customize):
            self._customize.refresh()

    def _prebuild(self):
        """Build the pages not shown yet one by one, between events."""
        if self._ribbon is not None and self._ribbon.prebuild_next():
            QTimer.singleShot(PREBUILD_STEP, self._prebuild)

    def deactivate(self):
        """Hide the ribbon and show the toolbars it hid, which stay noted
        (HIDDEN_SETTING): on QGIS's exit the plugin is unloaded after QGIS
        saved the toolbars hidden, so the next session must know to show
        them again."""
        if self._ribbon is None:
            return
        self._tab_timer.stop()
        self._save_tab()
        if self._customize is not None and not sip.isdeleted(self._customize):
            self._customize.close()
        self._customize = None
        window = self._window
        self._give_back()
        if not sip.isdeleted(window):
            try:
                window.iconSizeChanged.disconnect(self._icon_size_changed)
            except (TypeError, RuntimeError):
                pass
            self._hub.unwatch(window, self)
            if window.menuBar() is not None:
                self._hub.unwatch(window.menuBar(), self)
            set_menu_bar_folded(window, False)
        for toolbar in self._watched:
            if not sip.isdeleted(toolbar):
                self._hub.unwatch(toolbar, self)
        self._watched = []
        for menu in self._menus.values():
            if not sip.isdeleted(menu):
                self._hub.unwatch(menu, self)
        self._menus = {}
        # Icons given for the ribbon go: QGIS's menus show none there.
        for action in self._adopted:
            if not sip.isdeleted(action):
                action.setIcon(QIcon())
        self._adopted = []
        if self._host is not None and not sip.isdeleted(self._host):
            window.removeToolBar(self._host)
            self._host.hide()
            self._host.deleteLater()
        self._host = None
        self._ribbon = None
        self._corner = None
        hidden = set(self._hidden)
        for toolbar in self._toolbars():
            if toolbar.objectName() in hidden:
                toolbar.show()
        self._hidden = []
        self._visible = {}
        self._dirty = set()

    def _toolbars(self):
        """The main window's toolbars (its own children: a search of every
        widget below it would take far longer), not the ribbon's."""
        window = self._window or self._iface.mainWindow()
        return [t for t in window.findChildren(QToolBar, options=Qt.FindChildOption.FindDirectChildrenOnly)
                if t.objectName() != HOST_NAME]

    def _watch(self, toolbar):
        if toolbar in self._watched:
            return
        self._watched.append(toolbar)
        self._hub.watch(toolbar, self, self.TOOLBAR_EVENTS, self._toolbar_event)
        for action in toolbar.actions():
            self._visible[sip.unwrapinstance(action)] = action.isVisible()

    # ---- Changes ----------------------------------------------------------

    def _window_event(self, watched, event):
        """A toolbar added to the main window (a plugin's): hidden, and on
        the ribbon."""
        child = event.child()
        if (isinstance(child, QToolBar) and child.parent() is watched and child.objectName() != HOST_NAME
                and child not in self._watched):
            self._watch(child)
            if child.objectName() and child.objectName() not in self._hidden:
                self._hidden.append(child.objectName())
                QgsSettings().setValue(HIDDEN_SETTING, self._hidden)
            QTimer.singleShot(0, lambda toolbar=child: self._hide_new(toolbar))
            self._changed(child)

    def _menu_bar_event(self, menu_bar, event):
        """A stylesheet change (a theme switch) gives the menu bar its size
        limits back: folded again once it is polished. A menu added or
        removed (a plugin's): on the Plugins tab, or a menu TABS shows that
        was missing until now (Processing's)."""
        if event.type() != QEvent.Type.StyleChange:
            self._watch_menus()
            self._mark({self._tab_index(PLUGIN_TAB)})
            return
        if menu_bar.maximumHeight() != 0:
            QTimer.singleShot(0, lambda: self._fold_again(menu_bar))

    def _watch_menus(self):
        """Watch the menus whose items groups show, once they exist; a
        page showing one found only now is built again."""
        if self._window is None:
            return
        for name, indexes in self._menu_tabs.items():
            menu = self._menus.get(name)
            if menu is not None and not sip.isdeleted(menu):
                continue
            # A plugin's menu may have no parent (Processing's): found
            # through the menu bar.
            menu_bar = self._window.menuBar()
            menu = next((m for m in (menu_of(a) for a in (menu_bar.actions() if menu_bar is not None else ()))
                         if m is not None and m.objectName() == name), None)
            menu = menu or self._window.findChild(QMenu, name)
            if menu is None:
                continue
            self._menus[name] = menu
            self._hub.watch(menu, self, self.MENU_EVENTS, self._menu_event)
            self._mark(indexes)

    def _menu_event(self, menu, _event):
        """A command added to or removed from a menu groups show."""
        self._mark(self._menu_tabs.get(menu.objectName(), set()))

    def _fold_again(self, menu_bar):
        if self._ribbon is not None and not sip.isdeleted(menu_bar):
            menu_bar.setMaximumHeight(0)

    def _hide_new(self, toolbar):
        # After the plugin shows it (addToolBar shows toolbars it adds).
        if self._ribbon is not None and not sip.isdeleted(toolbar):
            toolbar.hide()

    def _toolbar_event(self, watched, event):
        if self._reinserting:
            return
        if event.type() == QEvent.Type.ActionChanged:
            action = event.action()
            visible = action.isVisible()
            key = sip.unwrapinstance(action)
            if self._visible.get(key) is visible:
                return
            self._visible[key] = visible
        elif event.type() == QEvent.Type.ActionAdded:
            self._visible[sip.unwrapinstance(event.action())] = event.action().isVisible()
        self._changed(watched)

    def _changed(self, toolbar):
        """A toolbar's actions changed: its tabs are built again, once the
        changes of this event-loop pass are done."""
        if self._ribbon is None:
            return
        name = toolbar.objectName()
        if name == CORNER_TOOLBAR:
            indexes = {-1}
        else:
            indexes = self._tab_of.get(name) or {self._tab_index(PLUGIN_TAB)}
        self._mark(indexes)

    def _mark(self, indexes):
        """Tabs (-1: the corner) built again once this event-loop pass's
        changes are done."""
        if self._ribbon is None or not indexes:
            return
        if not self._dirty:
            QTimer.singleShot(0, self._rebuild)
        self._dirty.update(indexes)

    def _rebuild(self):
        dirty, self._dirty = self._dirty, set()
        if self._ribbon is None:
            return
        for index in dirty:
            if index == -1:
                self._fill_corner()
            else:
                self._ribbon.invalidate(index)

    @staticmethod
    def _tab_index(title):
        return next(i for i, (name, _groups) in enumerate(TABS) if name == title)

    # ---- Building pages ---------------------------------------------------

    def _plugin_toolbars(self):
        """{group name in the saved order: toolbar} of the toolbars TABS
        does not place (plugins'), in QGIS's order."""
        found = {}
        for toolbar in self._toolbars():
            name = toolbar.objectName()
            if name in self._tab_of or name == CORNER_TOOLBAR:
                continue
            key = unique = f"toolbar:{name or toolbar.windowTitle()}"
            count = 1
            while unique in found:   # two of one name
                count += 1
                unique = f"{key}#{count}"
            found[unique] = toolbar
        return found

    def _build_page(self, index, old):
        """The page of tab `index`: its groups, and on PLUGIN_TAB a group
        per toolbar TABS does not place and one for the menus plugins add to
        the menu bar. `old`, the page it replaces, gives back the widgets it
        borrowed."""
        if old is not None:
            self._give_back(old)
            old.deleteLater()
        content = QWidget()
        content.setObjectName("studioRibbonContent")
        layout = QHBoxLayout(content)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(0)
        title, groups = TABS[index]
        self._shorts_taken = set()
        all_toolbars = self._toolbars()
        toolbars = {t.objectName(): t for t in all_toolbars if t.objectName()}
        # What "menu" sources leave out: what TABS places, every toolbar's
        # actions (on some tab) and SKIPPED_MENU_ITEMS; and, by C++ object,
        # what this page shows already.
        self._covered = self._placed_names | set(SKIPPED_MENU_ITEMS) | {
            a.objectName() for t in all_toolbars for a in t.actions() if a.objectName()}
        # Every toolbar action by C++ object: plugins often leave their
        # actions unnamed (issue #10).
        self._on_toolbars = {sip.unwrapinstance(a) for t in all_toolbars for a in t.actions() if not a.isSeparator()}
        seen = set()
        # Built in the default order (which decides what a later group
        # leaves out), then placed in the user's.
        built = {}
        for name, *rest in groups:
            # Translated here, not in _group(): the groups below are named
            # after plugins' toolbars, whose titles are not ours.
            built[name] = self._group(content, (tr(name, GROUP), *rest), toolbars, seen)
        if title == PLUGIN_TAB:
            for name, toolbar in self._plugin_toolbars().items():
                spec = (toolbar.windowTitle() or toolbar.objectName() or tr("Plugin", GROUP), ((toolbar, None),), (),
                        AUTO)
                built[name] = self._group(content, spec, toolbars, seen)
            menu_bar = self._window.menuBar()
            extra = [] if menu_bar is None else [
                a for a in menu_bar.actions()
                if menu_of(a) is not None and menu_of(a).objectName() not in self._menu_tabs]
            built[MENUS_GROUP] = self._group(
                content, (tr("Menus", GROUP), (("actions", extra),), (), LABELS), toolbars, seen)
        for name in self._layout.groups(title, list(built)):
            if built[name] is not None:
                layout.addWidget(built[name])
        layout.addStretch(1)
        # Never squeezed (large buttons' labels would be cut short): a page
        # wider than the window scrolls with the wheel (Ribbon.wheelEvent).
        content.setMinimumWidth(content.sizeHint().width())
        return content

    def _actions(self, sources, toolbars, seen):
        """[(action, toolbar or None)] of a group's sources, in order."""
        found = []
        for name, names in sources:
            if name == "@":
                for action_name in names:
                    action = self._window.findChild(QAction, action_name)
                    if action is None:
                        menu = self._window.findChild(QMenu, action_name)
                        action = menu.menuAction() if menu is not None else None
                    if action is not None:
                        found.append((action, None))
                continue
            if name == "actions":
                found += [(action, None) for action in names]
                continue
            if name == "menu":
                for menu_name in names:
                    menu = self._menus.get(menu_name)
                    if menu is None or sip.isdeleted(menu):
                        continue
                    for action in menu.actions():
                        if (action.isSeparator() or isinstance(action, QWidgetAction)
                                or _key(action) in self._covered or sip.unwrapinstance(action) in seen
                                or self._all_on_toolbars(action)):
                            continue
                        found.append((action, None))
                continue
            toolbar = name if isinstance(name, QToolBar) else toolbars.get(name)
            if toolbar is None:
                continue
            actions = [a for a in toolbar.actions() if not a.isSeparator()]
            if names is None:
                named = self._named.get(toolbar.objectName(), set()) if toolbar.objectName() else set()
                found += [(a, toolbar) for a in actions if a.objectName() not in named or not a.objectName()]
            else:
                by_name = {}
                for action in actions:
                    by_name.setdefault(action.objectName(), action)
                found += [(by_name[n], toolbar) for n in names if n in by_name]
        return [(a, t) for a, t in found if a.isVisible()]

    def _group(self, parent, spec, toolbars, seen):
        title, sources, large_names, layout_kind = spec[:4]
        rows = spec[4] if len(spec) > 4 else None
        entries = self._actions(sources, toolbars, seen)
        if not entries:
            return None
        seen.update(sip.unwrapinstance(action) for action, _toolbar in entries)
        large_all = layout_kind == AUTO and len(entries) <= AUTO_LARGE
        if layout_kind == AUTO:
            layout_kind = ICONS
        group = QFrame(parent)
        group.setObjectName("studioRibbonGroup")
        body = QHBoxLayout()
        body.setSpacing(SPACING)
        body.setContentsMargins(0, 0, 0, 0)
        small = []
        labelled = []
        for action, toolbar in entries:
            large = large_all or _key(action) in large_names
            first = layout_kind != LABELS and _key(action) in LABELLED_SMALL
            widget = self._widget(group, action, toolbar, "large" if large else (
                "small" if layout_kind == LABELS or first else "icon"))
            if widget is None:
                continue
            if large:
                body.addWidget(widget, 0, Qt.AlignmentFlag.AlignTop)
            elif first:
                labelled.append(widget)
            else:
                small.append((_key(action), widget))
        if small or labelled:
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(SPACING if layout_kind == ICONS and not labelled else 4)
            grid.setVerticalSpacing(ROW_SPACING)
            placed = set()
            if rows:
                by_name = {}
                for name, widget in small:
                    by_name.setdefault(name, []).append(widget)
                for row, names in enumerate(rows):
                    for column, name in enumerate(names):
                        if by_name.get(name):
                            widget = by_name[name].pop(0)
                            grid.addWidget(widget, row, column, Qt.AlignmentFlag.AlignLeft)
                            placed.add(id(widget))
            rest = [w for _n, w in small if id(w) not in placed]
            start = grid.columnCount() if placed else 0
            # The labelled most used commands first, then the icons from a
            # column of their own.
            for i, widget in enumerate(labelled):
                grid.addWidget(widget, i % ROWS, start + i // ROWS, Qt.AlignmentFlag.AlignLeft)
            if labelled:
                start += -(-len(labelled) // ROWS)
            for i, widget in enumerate(rest):
                grid.addWidget(widget, i % ROWS, start + i // ROWS, Qt.AlignmentFlag.AlignLeft)
            for row in range(ROWS):
                grid.setRowMinimumHeight(row, ROW_HEIGHT)
            body.addLayout(grid)
            body.setAlignment(grid, Qt.AlignmentFlag.AlignTop)
        if body.count() == 0:
            group.deleteLater()
            return None
        self._centre_large(group)
        self._lay_out_group(group, body, title)
        return group

    @staticmethod
    def _centre_large(group):
        """Large buttons with one-line labels: Qt keeps the icon at the
        button's top and centres the label in the room of two lines, leaving
        a gap under the icon and the pair hanging high. Half a line more
        padding above and below centres icon and label on the rows with the
        usual gap between them (the label stays put, the icon comes down),
        as a two-line button's fill them: every large button is centred on
        the middle row, one-line icons and labels all on one line."""
        large = [b for b in group.findChildren(QToolButton)
                 if b.property("studioRibbon") == "large" and "\n" not in b.text()]
        if not large:
            return
        top, bottom = LARGE_PADDING.get(DENSITY, LARGE_PADDING["standard"])
        shift = LABEL_LINE // 2
        sheet = f"QToolButton {{ padding-top: {top + shift}px; padding-bottom: {bottom + shift}px; }}"
        for button in large:
            button.setStyleSheet(sheet)

    def _lay_out_group(self, group, body, title):
        """The group's buttons (`body`) and its name where the settings put
        it: above or below them, left of them (across or reading upwards),
        or nowhere."""
        position = self._caption_position
        side = position in studio_toolbars.SIDE_MODES
        outer = QHBoxLayout(group) if side else QVBoxLayout(group)
        outer.setContentsMargins(*GROUP_MARGINS)
        outer.setSpacing(SIDE_GAP if side else SPACING)
        text = self._caption_text(title, body, position)
        caption = None
        if text:
            caption = _Caption(text, position == "left_vertical", self._caption_font, group)
        if side:
            column = QVBoxLayout()
            column.setContentsMargins(0, 0, 0, 0)
            column.addLayout(body)
            column.addStretch(1)
            if caption is not None:
                # Centred on the buttons' rows (BODY high), at their top.
                caption.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                caption.setFixedHeight(BODY)
                outer.addWidget(caption, 0, Qt.AlignmentFlag.AlignTop)
            outer.addLayout(column)
            return
        if caption is not None and position == "top":
            caption.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            outer.addWidget(caption)
        outer.addLayout(body)
        outer.addStretch(1)
        if caption is not None and position == "bottom":
            caption.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
            outer.addWidget(caption)

    def _caption_text(self, title, body, position):
        """The name a group shows: none when names are off, else its full
        name, its short one (up to four letters, unique on the page), or
        with "auto" the full one where it fits: no wider than the buttons
        (across), or than their height (reading upwards, which never shows
        the full name otherwise, as toolbar names)."""
        if position not in studio_toolbars.ROW_MODES:
            return ""
        full = title.upper()
        names = self._caption_names
        if position == "left_vertical" and names == "full":
            names = "auto"
        if names == "full":
            return full
        if names == "auto":
            width = QFontMetrics(self._caption_font).horizontalAdvance(full)
            room = BODY - 4 if position == "left_vertical" else body.sizeHint().width()
            if width <= room:
                return full
        candidates = studio_toolbars.short_candidates(title)
        short = next((c for c in candidates if c not in self._shorts_taken), candidates[0] if candidates else full)
        self._shorts_taken.add(short)
        return short

    def _widget(self, parent, action, toolbar, kind):
        """The ribbon's widget for an action: a button for it, a clone of
        QGIS's tool button, or the toolbar's widget, borrowed; None for
        widgets left out."""
        shown = toolbar.widgetForAction(action) if toolbar is not None else None
        self.placed.add(sip.unwrapinstance(action))
        if isinstance(shown, QToolButton) and shown.defaultAction() is not action:
            return self._clone(parent, action, shown, kind)
        if shown is not None and not isinstance(shown, QToolButton):
            return self._borrow(parent, action, toolbar, shown)
        if isinstance(action, QWidgetAction) and shown is None and toolbar is not None:
            return None
        button = _Button(kind, parent=parent)
        button.setDefaultAction(action)
        menu = menu_of(action)
        if isinstance(shown, QToolButton):
            button.setPopupMode(shown.popupMode())
        elif menu is not None:
            button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        if _uses_widget_actions(menu):
            button.setMenu(_BorrowingMenu(menu, button))
        if action.icon().isNull():
            self._give_icon(button, action, kind)
        elif self._icons is not None:
            self._icons.swap_action(action)
        self._style(button, kind, own_label(_key(action)) or clean(action.text()))
        return button

    def _all_on_toolbars(self, action):
        """True for a submenu (a plugin's, in the Web, Database... menus)
        whose every command already has a button from a toolbar, so the
        ribbon does not show the plugin twice (issue #10)."""
        menu = menu_of(action)
        if menu is None or sip.isdeleted(menu):
            return False
        items = [a for a in menu.actions() if not a.isSeparator()]
        if not items:
            return False
        for item in items:
            if menu_of(item) is not None:
                if not self._all_on_toolbars(item):
                    return False
            elif not (sip.unwrapinstance(item) in self._on_toolbars
                      or (item.objectName() and item.objectName() in self._covered)):
                return False
        return True

    @staticmethod
    def _menu_icon(menu):
        """The first icon among a menu's commands (a plugin's own icon), or None."""
        for item in menu.actions():
            if not item.isSeparator() and not item.icon().isNull():
                return item.icon()
        return None

    def _give_icon(self, button, action, kind):
        """A command QGIS gives no icon (most only in its menus): one of the
        theme's (ICON_FALLBACKS); a plugin's icon-less submenu, its first
        command's icon (issue #10); or an empty one keeping labels in line."""
        menu = menu_of(action)
        if menu is not None and _key(action) not in ICON_FALLBACKS and not sip.isdeleted(menu):
            icon = self._menu_icon(menu)
            if icon is not None:
                # One of QGIS's icons (a plugin's Settings, Processing's
                # algorithm gear): the theme's version, re-themed with the
                # others (it showed QGIS's own).
                name = self._icons.icon_name(icon) if self._icons is not None else None
                if name is not None and self._icons.adopt(action, name):
                    self._adopted.append(action)
                    return
                button.set_fallback_icon(icon)
                return
        name = ICON_FALLBACKS.get(_key(action)) or (
            GENERIC_MENU_ICON if menu is not None else None)
        if name is not None and self._icons is not None and self._icons.adopt(action, name):
            self._adopted.append(action)
        elif kind != "icon":
            button.set_placeholder(LARGE_ICON if kind == "large" else SMALL_ICON)

    def _clone(self, parent, action, source, kind):
        """A button standing for one of QGIS's tool buttons (a tool picked
        from its menu becomes its default): the same tools, the chosen one
        passed back to QGIS's button (its own handler remembers it)."""
        button = _Button(kind, parent=parent)
        menu = menu_of(source)
        if menu is not None:
            button.setMenu(_BorrowingMenu(menu, button) if _uses_widget_actions(menu) else menu)
        else:
            button.addActions(source.actions())
        button.setPopupMode(source.popupMode())
        default = source.defaultAction()
        if default is not None:
            button.setDefaultAction(default)
            button.follow(source)
        else:
            button.setIcon(source.icon())
            button.setToolTip(source.toolTip())
            button.clicked.connect(source.click)

        def chosen(picked, button=button, source=source):
            if sip.isdeleted(source) or sip.isdeleted(button):
                return
            if picked is not source.defaultAction():
                source.triggered.emit(picked)
            button.sync()
            # QGIS may set its button's tool only after this (issue #11)
            QTimer.singleShot(0, button.sync)

        button.triggered.connect(chosen)
        label = own_label(action.objectName()) or clean(default.text() if default else source.toolTip())
        self._style(button, kind, label)
        return button

    def _borrow(self, parent, action, toolbar, widget):
        """A toolbar's own widget (a spin box, a combo box...), moved here
        while the ribbon shows; None for SKIPPED_WIDGETS and empty ones."""
        if widget.metaObject().className() in SKIPPED_WIDGETS or widget.sizeHint().width() <= 0:
            return None
        for entry in self._borrowed:
            if entry[0] is widget:
                self._borrowed.remove(entry)
                break
        self._borrowed.append((widget, toolbar, action))
        widget.setParent(parent)
        widget.setFixedHeight(ROW_HEIGHT)
        widget.show()
        return widget

    def _give_back(self, page=None):
        """Widgets borrowed (on `page`, or all) go back to their toolbars."""
        keep = []
        for widget, toolbar, action in self._borrowed:
            if sip.isdeleted(widget) or sip.isdeleted(toolbar):
                continue
            if page is not None and not page.isAncestorOf(widget):
                keep.append((widget, toolbar, action))
                continue
            widget.setParent(toolbar)
            widget.setMinimumHeight(0)
            widget.setMaximumHeight(16777215)
            self._reinsert(toolbar, action)
        self._borrowed = keep

    def _reinsert(self, toolbar, action):
        """Put a borrowed widget back in its toolbar's layout. Reparenting it
        is not enough: Qt dropped its layout item when it left, so the widget
        would float over the buttons and widgetForAction() would return None
        (the next page built would then miss it). Removing the action and
        inserting it at the same place makes QToolBar create the item again;
        the action itself, which its owner keeps, does not change."""
        actions = toolbar.actions()
        if sip.isdeleted(action) or action not in actions:
            return
        after = actions.index(action) + 1
        before = actions[after] if after < len(actions) else None
        # Our own removal and insertion are no change to build pages for.
        self._reinserting = True
        try:
            toolbar.removeAction(action)
            toolbar.insertAction(before, action)
        finally:
            self._reinserting = False

    @staticmethod
    def _style(button, kind, label):
        if kind == "large":
            button.setIconSize(QSize(LARGE_ICON, LARGE_ICON))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.set_label(two_lines(label))
            button.setFixedHeight(BODY)
            button.setMinimumWidth(LARGE_MIN_WIDTH)
        elif kind == "small":
            button.setIconSize(QSize(SMALL_ICON, SMALL_ICON))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            button.set_label(label)
            button.setFixedHeight(ROW_HEIGHT)
        else:
            button.setIconSize(QSize(SMALL_ICON, SMALL_ICON))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            button.setFixedHeight(ROW_HEIGHT)
            button.setMinimumWidth(ROW_HEIGHT + 4)

    def _fill_corner(self):
        """The Help toolbar's buttons right of the tabs."""
        if self._corner is None:
            return
        layout = self._corner.layout()
        while layout.count():
            item = layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        toolbar = next((t for t in self._toolbars() if t.objectName() == CORNER_TOOLBAR), None)
        if toolbar is None:
            return
        for action in toolbar.actions():
            if action.isSeparator() or not action.isVisible():
                continue
            widget = self._widget(self._corner, action, toolbar, "icon")
            if widget is None:
                continue
            if isinstance(widget, QToolButton) and SMALL_ICON > CORNER_ICON:
                # In the tab row: never taller than the medium size's.
                widget.setIconSize(QSize(CORNER_ICON, CORNER_ICON))
                widget.setFixedHeight(CORNER_ICON + ROW_HEIGHT - SMALL_ICON)
                widget.setMinimumWidth(CORNER_ICON + ROW_HEIGHT - SMALL_ICON + 4)
            layout.addWidget(widget)

