"""Modern icon set for QGIS, built from Tabler outline glyphs.

Every entry maps a QGIS theme icon file name (as passed to
QgsApplication.getThemeIcon) to a Tabler glyph, optionally followed by a
badge: ``"glyph+badge"``, drawn bottom-right in place of QGIS's mixed
per-icon decorations: a small mark in the icon's own colour for what the
action does (+ add or new, - remove from, a check mark for save or
accept), a red dot for delete, and an accent dot for an "active" variant.

Icons are rendered per theme into the profile theme folder, where QGIS's
own icon lookup (QgsApplication.iconPath) finds them.

Those SVGs scale to any size, which costs sharpness: Tabler's lines sit on
whole units of a 24 unit grid, and once enlarged and drawn at 16 or 20 px
they fall between device pixels, so each 1 px line is smeared over two
grey ones. For the sizes widgets actually ask for, render_icon_px instead
draws every glyph in device pixels with its points moved onto the pixel
grid and a stroke of whole pixels, like a hand-hinted icon: straight lines
come out solid and sharp. Those are pre-rendered as PNGs (see the plugin).
"""
import contextlib
import functools
import math
import re
import threading
from pathlib import Path

try:
    from . import studio_pixel
except ImportError:  # imported on its own (tools/)
    import studio_pixel  # pylint: disable=import-error

GLYPHS_DIR = Path(__file__).parent / "icons" / "tabler"

ICON_MAP = {
    # ---- Project / files --------------------------------------------------
    "mActionFileNew.svg": "file+star",
    "mActionFileOpen.svg": "folder-open",
    "mActionFileSave.svg": "device-floppy",
    "mActionFileSaveAs.svg": "file-export",
    "mActionNewLayout.svg": "layout+star",
    "mActionNewReport.svg": "report+star",
    "mActionLayoutManager.svg": "layout-board",
    "mActionStyleManager.svg": "palette",
    "mActionProjectProperties.svg": "file-settings",
    "mActionSaveAsPDF.svg": "file-type-pdf",
    "mActionSaveMapAsImage.svg": "photo-down",
    "mActionOptions.svg": "settings",
    "mActionInterfaceCustomization.svg": "layout-dashboard",
    "mActionKeyboardShortcuts.svg": "keyboard",
    "mActionShowPluginManager.svg": "puzzle",
    "mActionCustomProjection.svg": "world-latitude+star",
    "mActionSharing.svg": "share",
    "mActionHelpContents.svg": "help-circle",
    "mActionHelpAbout.svg": "info-square-rounded",
    "mActionHelpSponsors.png": "heart",
    "mActionQgisHomePage.png": "browser-www",
    "console/mIconRunConsole.svg": "brand-python",
    "mMessageLog.svg": "message-report",
    "user.svg": "user",
    "search.svg": "search",
    "lockedGray.svg": "lock",
    "mIconClose.svg": "close-x",
    "mIconSuccess.svg": "circle-check",
    "mIconCollapse.svg": "chevron-down",
    "mIconExpand.svg": "chevron-right",
    # ---- Data sources -----------------------------------------------------
    "mActionDataSourceManager.svg": "database",
    "mActionAddOgrLayer.svg": "vector-layer",
    "mActionAddRasterLayer.svg": "raster-grid",
    "mActionAddMeshLayer.svg": "mesh-tin",
    "mActionAddDelimitedTextLayer.svg": "file-type-csv",
    "mActionAddSpatiaLiteLayer.svg": "db-spatialite",
    "mActionAddVirtualLayer.svg": "sql-raised",
    "mActionAddPostgisLayer.svg": "db-postgres",
    "mActionAddMssqlLayer.svg": "db-mssql",
    "mActionAddHanaLayer.svg": "db-hana",
    "mActionAddWmsLayer.svg": "web-wms",
    "mActionAddWcsLayer.svg": "web-wcs",
    "mActionAddWfsLayer.svg": "web-wfs",
    "mActionAddAfsLayer.svg": "web-afs",
    "mActionAddXyzLayer.svg": "web-xyz",
    "mActionAddVectorTileLayer.svg": "vector-tiles",
    "mActionAddStacLayer.svg": "stack-3",
    "mActionNewVectorLayer.svg": "shp-raised+star",
    "mActionNewGeoPackageLayer.svg": "package+star",
    "mActionNewSpatiaLiteLayer.svg": "db-spatialite+star",
    "mActionCreateMemory.svg": "temp-layer+star",
    "mActionNewMeshLayer.svg": "mesh-tin+star",
    "mActionNewVirtualLayer.svg": "sql-raised+star",
    # ---- Layers panel -----------------------------------------------------
    "mActionAddGroup.svg": "group-lines+plus",
    "mActionRemoveLayer.svg": "stack-2+x",
    "mActionDuplicateLayer.svg": "copy",
    "mActionShowAllLayers.svg": "eye",
    "mActionHideAllLayers.svg": "eye-off",
    "mActionShowSelectedLayers.svg": "eye-check",
    "mActionHideSelectedLayers.svg": "eye-x",
    "mActionHideDeselectedLayers.svg": "eye-minus",
    "mActionExpandTree.svg": "tree-expand",
    "mActionCollapseTree.svg": "tree-collapse",
    "mActionFilter2.svg": "filter",
    # The Browser's properties panel: a details list (the brush is styling).
    "mActionPropertiesWidget.svg": "list-details",
    "mActionAddAllToOverview.svg": "map+plus",
    "mActionRemoveAllFromOverview.svg": "map+minus",
    "mActionInOverview.svg": "map",
    "mIconExpression.svg": "math-function",
    "mIconExpressionFilter.svg": "filter-code",
    "mIconExpressionSelect.svg": "math-function+check",
    "mIconFormSelect.svg": "forms",
    "mIconProjectionEnabled.svg": "world-latitude",
    "propertyicons/symbology.svg": "palette",
    "propertyicons/diagram.svg": "chart-pie",
    "propertyicons/temporal.svg": "clock",
    "symbologyAdd.svg": "plus",
    "symbologyRemove.svg": "minus",
    "processingResult.svg": "list-check",
    # Models: the boxes of the ribbon's Project Models (the Processing
    # Toolbox's models button, the Model Designer).
    "processingModel.svg": "sitemap",
    "processingScript.svg": "file-code",
    "processingAlgorithm.svg": "tool",
    # Not a QGIS icon: the plugin's own for the Processing Toolbox's groups
    # (see IconSwapper.GROUP_ICON).
    "processingToolbox.svg": "toolbox",
    "mIconLayerTree.svg": "stack-2",
    # The plugin's own Layers panel button (studio_layers).
    "studio/listByDataSource.svg": "layers-source",
    # ---- Layer types (layer tree, browser, combo boxes) -------------------
    "mIconPointLayer.svg": "layer-point",
    "mIconLineLayer.svg": "layer-line",
    "mIconPolygonLayer.svg": "layer-polygon",
    "mIconTableLayer.svg": "table",
    # A raster: coloured cells on whole pixels (raster-grid), not a photo.
    "mIconRaster.svg": "raster-grid",
    "mIconRasterLayer.svg": "raster-grid",
    "mIconMeshLayer.svg": "mesh-tin",
    "mIconVectorTileLayer.svg": "vector-tiles",
    "mIconGeometryCollectionLayer.svg": "shape",
    "mIconFolder.svg": "folder",
    # Layer tree groups: layers held together, like layout Group Items.
    "mActionFolder.svg": "group-lines",
    "mIconFolderOpen.svg": "folder-open",
    "mIconFolderHome.svg": "home",
    "mIconFavorites.svg": "star",
    "mIconGeoPackage.svg": "package",
    "mIconSpatialite.svg": "db-spatialite",
    "mIconPostgis.svg": "db-postgres",
    "mIconZip.svg": "file-zip",
    "mIconFile.svg": "file",
    # ---- Map navigation ---------------------------------------------------
    "mActionPan.svg": "hand-stop",
    "mActionPanToSelected.svg": "pan-selected",
    "mActionZoomIn.svg": "zoom-in",
    "mActionZoomOut.svg": "zoom-out",
    # A magnifier framed, "zoom to everything" (arrows read as fullscreen).
    "mActionZoomFullExtent.svg": "zoom-scan",
    "mActionZoomToSelected.svg": "zoom-selected",
    "mActionZoomToLayer.svg": "zoom-layer",
    "mActionZoomActual.svg": "zoom-native",
    "mActionZoomLast.svg": "zoom-last",
    "mActionZoomNext.svg": "zoom-next",
    "mActionNewMap.svg": "map-2+plus",
    "mActionNew3DMap.svg": "cube+plus",
    "mActionNewBookmark.svg": "bookmark+plus",
    "mActionShowBookmarks.svg": "bookmarks",
    "temporal.svg": "clock-play",
    # Temporal Controller panel: navigation modes and playback.
    "mTemporalNavigationOff.svg": "clock-off",
    "mTemporalNavigationFixedRange.svg": "calendar-time",
    "mTemporalNavigationAnimated.svg": "clock-play",
    "mTemporalNavigationMovie.svg": "movie",
    "temporal_navigation/back.svg": "player-play-back",
    "temporal_navigation/forward.svg": "player-play",
    "temporal_navigation/next.svg": "player-track-next",
    "temporal_navigation/previous.svg": "player-track-prev",
    "temporal_navigation/pause.svg": "player-pause",
    "temporal_navigation/stop.svg": "player-stop",
    "temporal_navigation/rewindToStart.svg": "player-skip-back",
    "temporal_navigation/skipToEnd.svg": "player-skip-forward",
    "mActionPlay.svg": "player-play",
    "mActionStop.svg": "player-stop",
    "mActionNext.svg": "player-track-next",
    "mActionPrevious.svg": "player-track-prev",
    "mActionRefresh.svg": "refresh",
    "mActionDraw.svg": "refresh",
    "tracking.svg": "route",
    # ---- Attributes / analysis --------------------------------------------
    "mActionIdentify.svg": "info-circle",
    # The extent widget's button (QgsExtentWidget), not an identify tool.
    "mActionMapIdentification.svg": "frame",
    # Identify Results panel: its pick modes match the selection tools.
    "mActionIdentifyByRectangle.svg": "marquee-2",
    "mActionIdentifyByPolygon.svg": "lasso-polygon",
    "mActionIdentifyByFreehand.svg": "lasso",
    "mActionIdentifyByRadius.svg": "circle-dashed",
    "mActionIdentifyByMouseOver.svg": "pointer",
    "mActionExpandNewTree.svg": "chevrons-down+star",
    "mIconProperties.svg": "tool",
    "mActionCalculateField.svg": "calc-field",
    "mActionSum.svg": "sum",
    "mActionOpenTable.svg": "table",
    "mActionOpenTableSelected.svg": "table+check",
    "mActionOpenTableVisible.svg": "table+dot",
    "mActionOpenTableEdited.svg": "table+star",
    "mActionMeasure.svg": "ruler-measure",
    "mActionMeasureArea.svg": "measure-area",
    "mActionMeasureAngle.svg": "angle",
    "mActionMeasureBearing.svg": "compass",
    "mActionMapTips.svg": "message-dots",
    "mAction.svg": "bolt",
    "mActionShowRasterCalculator.png": "calc-raster",
    "mActionShowMeshCalculator.svg": "calc-mesh",
    # ---- Selection --------------------------------------------------------
    "mActionSelectRectangle.svg": "marquee-2",
    "mActionSelectPolygon.svg": "lasso-polygon",
    "mActionSelectFreehand.svg": "lasso",
    "mActionSelectRadius.svg": "circle-dashed",
    "mActionSelectAll.svg": "select-all",
    "mActionDeselectAll.svg": "deselect",
    "mActionDeselectActiveLayer.svg": "deselect+dot",
    "mActionInvertSelection.svg": "select-invert",
    "algorithms/mAlgorithmSelectLocation.svg": "map-pin-search",
    # ---- Editing ----------------------------------------------------------
    "mActionAllEdits.svg": "pencil-cog",
    "mActionToggleEditing.svg": "pencil",
    "mActionSaveEdits.svg": "device-floppy+check",
    "mActionSaveAllEdits.svg": "floppies+check",
    "mActionCancelEdits.svg": "pencil-cancel",
    "mActionCancelAllEdits.svg": "pencils+x",
    "mActionRollbackEdits.svg": "arrow-back-up",
    "mActionRollbackAllEdits.svg": "undo-all",
    "mActionCapturePoint.svg": "point+plus",
    "mActionCaptureLine.svg": "line+plus",
    "mActionCapturePolygon.svg": "polygon+plus",
    "mActionVertexTool.svg": "vector",
    "mActionVertexToolActiveLayer.svg": "vector+dot",
    "mActionDeleteSelectedFeatures.svg": "trash",
    "mActionDeleteSelected.svg": "trash",
    "mActionEditCut.svg": "cut",
    "mActionEditCopy.svg": "copy",
    "mActionEditPaste.svg": "clipboard",
    "mActionUndo.svg": "arrow-back-up",
    "mActionRedo.svg": "arrow-forward-up",
    "mActionMoveFeature.svg": "feat-move",
    "mActionMoveFeaturePoint.svg": "feat-move",
    "mActionMoveFeatureCopyPoint.svg": "feat-move+plus",
    "mActionRotateFeature.svg": "feat-rotate",
    "mActionScaleFeature.svg": "feat-scale",
    "mActionSimplify.svg": "simplify",
    "mActionAddRing.svg": "ring-polygon+plus",
    "mActionFillRing.svg": "ring-filled+check",
    "mActionDeleteRing.svg": "ring-polygon+x",
    "mActionAddPart.svg": "feat-parts+plus",
    "mActionDeletePart.svg": "feat-parts+x",
    "mActionReshape.svg": "feat-reshape",
    "mActionOffsetCurve.svg": "feat-offset",
    "mActionChamferFillet.svg": "feat-chamfer",
    "mActionReverseLine.svg": "reverse-line",
    "mActionTrimExtendFeature.svg": "feat-trim",
    "mActionSplitFeatures.svg": "feat-split",
    "mActionSplitParts.svg": "feat-split+dot",
    "mActionMergeFeatures.svg": "dissolve",
    "mActionMergeFeatureAttributes.svg": "arrow-merge",
    "mActionRotatePointSymbols.svg": "rotate-dot",
    "mActionOffsetPointSymbols.svg": "arrows-move-horizontal",
    "mActionFeatureArrayPoint.svg": "grid-dots",
    "mActionMultiEditAttributes.svg": "forms",
    "mActionCircle2Points.svg": "shape-circle-2p",
    "mActionCircularStringRadius.svg": "circle-half",
    "mActionEllipseCenter2Points.svg": "shape-ellipse-center-2p",
    "mActionRectangleCenter.svg": "shape-rect-center",
    "mActionRegularPolygon2Points.svg": "shape-polygon-2p",
    "mActionTracing.svg": "tracing",
    "mActionAllowIntersections.svg": "layers-intersect",
    "mActionAvoidIntersectionsCurrentLayer.svg": "layers-difference",
    "mActionAvoidIntersectionsLayers.svg": "layers-difference",
    # ---- Snapping ---------------------------------------------------------
    "mIconSnapping.svg": "magnet",
    "mIconSnappingAllLayers.svg": "stack-2",
    "mIconSnappingActiveLayer.svg": "stack-2+dot",
    "mIconSnappingAdvanced.svg": "adjustments-alt",
    "mIconSnappingIntersection.svg": "intersection",
    "mIconSnappingSelf.svg": "magnet+dot",
    # A shape's vertices: a lone point read as a tiny circle on the
    # snapping type button.
    "mIconSnappingVertex.svg": "vector",
    "mIconSnappingSegment.svg": "line",
    "mIconSnappingArea.svg": "square",
    "mIconSnappingCentroid.svg": "centroids",
    "mIconSnappingMiddle.svg": "snap-middle",
    "mIconSnappingEndpoint.svg": "snap-end",
    "mIconSnappingOnScale.svg": "ruler",
    # Shared borders, and as light as the other icons (the star ring was a
    # dense mesh).
    "mIconTopologicalEditing.svg": "hexagons",
    # ---- Labels / annotations ---------------------------------------------
    "mActionLabeling.svg": "abc",
    "mActionShowPinnedLabels.svg": "label-pinned",
    "mActionShowUnplacedLabel.svg": "label-unplaced",
    "mActionPinLabels.svg": "pin",
    "mActionShowHideLabels.svg": "label-eye",
    "mActionMoveLabel.svg": "label-move",
    "mActionRotateLabel.svg": "label-rotate",
    "mActionChangeLabelProperties.svg": "label-props",
    "mActionText.svg": "text-point",
    "mActionTextAlongLine.svg": "text-line",
    "mActionTextInsideRect.svg": "text-rect",
    "mActionAddMarker.svg": "anno-marker+plus",
    "mActionAddPolyline.svg": "anno-line+plus",
    "mActionAddPolygon.svg": "anno-polygon+plus",
    "mActionAddImage.svg": "photo+plus",
    "mActionHtmlAnnotation.svg": "file-code",
    "mActionFormAnnotation.svg": "forms",
    "mActionScaleBar.svg": "scalebar",
    "north_arrow.svg": "navigation-north",
    "title_label.svg": "heading",
    "copyright_label.svg": "copyright",
    "grid.svg": "grid-dots",
    # ---- Raster -----------------------------------------------------------
    "mActionLocalHistogramStretch.svg": "chart-histogram+search",
    "mActionFullHistogramStretch.svg": "chart-histogram",
    "mActionLocalCumulativeCutStretch.svg": "histogram-cut+search",
    "mActionFullCumulativeCutStretch.svg": "histogram-cut",
    "mActionIncreaseBrightness.svg": "brightness-up",
    "mActionDecreaseBrightness.svg": "brightness-down",
    "mActionIncreaseContrast.svg": "contrast+plus",
    "mActionDecreaseContrast.svg": "contrast+minus",
    "mActionIncreaseGamma.svg": "gamma+plus",
    "mActionDecreaseGamma.svg": "gamma+minus",
    # ---- Mesh -------------------------------------------------------------
    "mActionMeshDigitizing.svg": "mesh-edit",
    "mActionMeshSelectPolygon.svg": "lasso-polygon",
    "mActionMeshEditForceByVectorLines.svg": "line",
    "mActionMeshTransformByExpression.svg": "math-function",
    "mActionMeshReindex.svg": "list-numbers",
    "mActionMeshSelectAll.svg": "select-all",
    "mActionMeshSelectExpression.svg": "math-function+check",
    "mActionMeshSelectIsolatedVertices.svg": "point",
    # ---- Property pages (layer properties, styling panel, options) --------
    "propertyicons/metadata.svg": "info-circle",
    "propertyicons/editmetadata.svg": "file-pencil",
    "propertyicons/system.svg": "system",
    "propertyicons/general.svg": "settings",
    "propertyicons/settings.svg": "settings",
    "propertyicons/layerconfiguration.svg": "settings",
    "propertyicons/labels.svg": "abc",
    "propertyicons/labeltext.svg": "typography",
    "propertyicons/labelformatting.svg": "text-size",
    "propertyicons/labelbuffer.svg": "label-buffer",
    "propertyicons/labelbackground.svg": "border-outer",
    "propertyicons/labelshadow.svg": "shadow",
    "propertyicons/labelcallout.svg": "label-callout",
    "propertyicons/labelplacement.svg": "label-placement",
    "propertyicons/labelmask.svg": "label-mask",
    "propertyicons/attributes.svg": "list-details",
    "propertyicons/sourcefieldsandforms.svg": "forms",
    "propertyicons/join.svg": "table-join",
    "propertyicons/relations.svg": "table-relations",
    "propertyicons/action.svg": "bolt",
    "propertyicons/display.svg": "message-dots",
    "propertyicons/rendering.svg": "adjustments-horizontal",
    "propertyicons/render.svg": "adjustments-horizontal",
    "propertyicons/transparency.svg": "transparency",
    "propertyicons/histogram.svg": "chart-histogram",
    "propertyicons/pyramids.svg": "pyramid",
    "propertyicons/colors.svg": "color-swatch",
    "propertyicons/overlay.svg": "layers-subtract",
    "propertyicons/digitizing.svg": "pencil",
    "propertyicons/map_tools.svg": "tool",
    "propertyicons/CRS.svg": "world-latitude",
    "propertyicons/gdal.svg": "file-database",
    "propertyicons/database.svg": "database",
    "propertyicons/network_and_proxy.svg": "network",
    "propertyicons/locale.svg": "language",
    "propertyicons/notes.svg": "notes",
    "propertyicons/sensor.svg": "antenna",
    "propertyicons/elevationscale.svg": "mountain",
    "propertyicons/stylepreset.svg": "palette",
    "propertyicons/datadefined.svg": "variable",
    "propertyicons/plugins.svg": "puzzle",
    "propertyicons/plugin.svg": "puzzle",
    "propertyicons/plugin-installed.svg": "puzzle+check",
    "propertyicons/plugin-new.svg": "puzzle+star",
    "propertyicons/plugin-upgrade.svg": "puzzle+dot",
    "propertyicons/plugin-incompatible.svg": "puzzle+x",
    "propertyicons/plugin-install_from_zip.svg": "file-zip",
    "propertyicons/meshframe.svg": "triangles",
    "propertyicons/meshcontours.svg": "chart-area-line",
    "propertyicons/meshvectors.svg": "arrows-up-right",
    "propertyicons/meshaveraging.svg": "chart-dots",
    "3d.svg": "cube",
    "labelingSingle.svg": "abc",
    "legend.svg": "list-details",
    "dependencies.svg": "hierarchy-3",
    "mIconAuxiliaryStorage.svg": "database-plus",
    "mActionFormView.svg": "forms",
    "mActionHistory.svg": "history",
    "mIconStopwatch.svg": "stopwatch",
    "mShadingRenderer.svg": "hillshade",
    "mIconPaintEffects.svg": "sparkles",
    "mSourceFields.svg": "list-details",
    "mActionArrowUp.svg": "arrow-up",
    "mActionArrowDown.svg": "arrow-down",
    "mActionIconView.svg": "layout-grid",
    "mIconAutoPlacementSettings.svg": "adjustments",
    "mIconLabelingRules.svg": "list-tree",
    # ---- Renderers --------------------------------------------------------
    "rendererSingleSymbol.svg": "square-rounded",
    "rendererCategorizedSymbol.svg": "category",
    "rendererGraduatedSymbol.svg": "chart-bar-popular",
    "classification_methods/mClassificationEqualCount.svg": "class-equal-count",
    "classification_methods/mClassificationEqualInterval.svg": "class-equal-interval",
    "classification_methods/mClassificationFixedInterval.svg": "class-fixed-interval",
    "classification_methods/mClassificationLogarithmic.svg": "class-logarithmic",
    "classification_methods/mClassificationNaturalBreak.svg": "class-natural-breaks",
    "classification_methods/mClassificationPrettyBreak.svg": "class-pretty-breaks",
    "classification_methods/mClassificationStandardDeviation.svg": "class-std-dev",
    "rendererRuleBasedSymbol.svg": "list-tree",
    "rendererPointDisplacementSymbol.svg": "circles",
    "rendererPointClusterSymbol.svg": "circles-relation",
    "rendererHeatmapSymbol.svg": "flame",
    "renderer25dSymbol.svg": "box",
    "rendererInvertedSymbol.svg": "inverted-polygon",
    "rendererNullSymbol.svg": "circle-off",
    "rendererEmbeddedSymbol.svg": "file-symlink",
    # ---- Attribute table & fields -----------------------------------------
    "mActionNewAttribute.svg": "table-column+plus",
    "mActionDeleteAttribute.svg": "table-column+x",
    "mActionNewTableRow.svg": "table-row+plus",
    "mActionOpenTableInvalid.svg": "table+x",
    "mActionSelectedToTop.svg": "selection-top",
    "mActionHandleStoreFilterExpressionUnchecked.svg": "bookmark",
    "mActionHandleStoreFilterExpressionChecked.svg": "bookmark+check",
    "mDockify.svg": "app-window",
    "mIconExpressionPreview.svg": "eye",
    "mIconSelectAdd.svg": "pointer-plus",
    "mIconSelectRemove.svg": "pointer-minus",
    "mIconSelectIntersect.svg": "pointer",
    "sort.svg": "sort-ascending",
    "sort-reverse.svg": "sort-descending",
    "mIconFieldInteger.svg": "field-int",
    "mIconFieldFloat.svg": "field-real",
    "mIconFieldText.svg": "field-text",
    "mIconFieldDate.svg": "field-date",
    "mIconFieldDateTime.svg": "field-datetime",
    "mIconFieldTime.svg": "field-time",
    "mIconFieldBool.svg": "field-bool",
    "mIconFieldGeometry.svg": "field-geom",
    "mIconFieldBinary.svg": "field-binary",
    "mIconFieldJson.svg": "field-json",
    "mIconClearText.svg": "backspace",
    "mActionSetProjection.svg": "world-latitude+check",
    "mActionFeatureArray.svg": "grid-dots",
    "mActionMoveFeatureCopy.svg": "arrows-move+plus",
    "unlocked.svg": "lock-open",
    "locked.svg": "lock",
    # ---- GPS --------------------------------------------------------------
    "gpsicons/mIconGpsConnect.svg": "gps",
    "gpsicons/mActionAddTrackPoint.svg": "map-pin+plus",
    "gpsicons/mActionRecenter.svg": "current-location",
    "gpsicons/mActionReset.svg": "refresh",
    "gpsicons/mIconGpsDestinationLayer.svg": "stack-2",
    # ---- Advanced digitizing ---------------------------------------------
    "cadtools/cad.svg": "ruler-3",
    "cadtools/circlesintersection.svg": "circles-relation",
    "cadtools/construction.svg": "line-dashed",
    "cadtools/floater.svg": "cursor-text",
    "cadtools/parallel.svg": "equal",
    "cadtools/perpendicular.svg": "border-corner-square",
    # ---- Data sources / browser ------------------------------------------
    "mActionAddLayer.svg": "stack-2",
    "mActionAddGeoPackageLayer.svg": "package",
    "mActionAddGpsLayer.svg": "gps",
    "mActionAddOracleLayer.svg": "db-oracle",
    "mActionAddPointCloudLayer.svg": "grain",
    "mActionAddSensorThingsLayer.svg": "antenna",
    "mActionAddTiledSceneLayer.svg": "buildings",
    "mActionNewGpx.svg": "gps+star",
    "mGeoPackage.svg": "package",
    "mIconCloud.svg": "cloud",
    "mIconEsriRest.svg": "web-rest",
    "mIconHana.svg": "db-hana",
    "mIconMssql.svg": "db-mssql",
    "mIconSensorThings.svg": "antenna",
    "mIconStac.svg": "stack-3",
    "mIconTiledScene.svg": "buildings",
    "mIconWcs.svg": "web-wcs",
    "mIconWfs.svg": "web-wfs",
    "mIconWms.svg": "web-wms",
    "mIconXyz.svg": "web-xyz",
    "mIconVector.svg": "vector-layer",
    "mIconAnnotationLayer.svg": "annotation",
    "dbmanager.svg": "database-cog",
    "mIconQueryHistory.svg": "history",
    "MetaSearch.svg": "world-search",
    # ---- Options / project properties ------------------------------------
    "transformation.svg": "transform",
    "relation.svg": "table-relations",
    "mIconFonts.svg": "typography",
    "mIconLayout.svg": "layout",
    "mIconGPU.svg": "cpu",
    "mIconGps.svg": "gps",
    "mIconCodeEditor.svg": "code",
    "mIconWarning.svg": "alert-triangle",
    "mActionNewPage.svg": "file+plus",
    "mActionStart.svg": "player-play",
    "symbologyEdit.svg": "pencil",
    "mIconDataDefine.svg": "variable",
    "mActionContextHelp.png": "help-circle",
    # ---- Panels / toolbars -----------------------------------------------
    "mActionSelect.svg": "pointer",
    "mActionEditNodesItem.svg": "vector",
    "mActionCreateAnnotationLayer.svg": "annotation+plus",
    "mActionMultiEdit.svg": "forms",
    "mActionProcessSelected.svg": "pencil-bolt",
    "mIconHistory.svg": "history",
    "mActionToggleSelectedLayers.svg": "eye",
    "mActionZoomToBookmark.svg": "zoom-pan",
    "mActionSharingExport.svg": "file-export",
    "mActionSharingImport.svg": "file-import",
    "mActionRecord.svg": "player-record",
    "mIconQt.svg": "book",
    "mActionDigitizeWithSegment.svg": "line",
    "mActionNew3DMapGlobe.svg": "world+plus",
    "mActionNewElevationProfile.svg": "mountain+plus",
    "georeferencer/mGeorefRun.svg": "georef-run",
    "mActionTerminal.svg": "terminal-2",
    "mIconPythonFile.svg": "brand-python",
    "console/iconClearConsole.svg": "eraser",
    "console/iconTabEditorConsole.svg": "file-code",
    "mActionAdd.svg": "plus",
    "mActionListActions.svg": "list-details",
    "mActionSelectAllTree.svg": "list-check",
    # ---- Attribute table / field calculator ------------------------------
    "mActionConditionalFormatting.svg": "paint",
    "mActionEditTable.svg": "table-options",
    "mActionHighlightFeature.svg": "highlight",
    "mActionPanTo.svg": "hand-stop",
    "mActionZoomTo.svg": "zoom-in-area",
    "mActionArrowLeft.svg": "arrow-left",
    "mActionArrowRight.svg": "arrow-right",
    "mActionDoubleArrowLeft.svg": "chevrons-left",
    "mActionDoubleArrowRight.svg": "chevrons-right",
    "mIconFieldArrayFloat.svg": "field-array-real",
    "mIconFieldArrayInteger.svg": "field-array-int",
    "mIconFieldArrayString.svg": "field-array-text",
    "mActionFindReplace.svg": "replace",
    "mActionSaveAsSVG.svg": "file-type-svg",
    "mIconPhongMaterial.svg": "sphere",
    # ---- Styling: renderers, diagrams, labels ----------------------------
    "rendererMergedFeatures.svg": "dissolve",
    "diagramNone.svg": "chart-pie-off",
    "histogram.svg": "chart-histogram",
    "pie-chart.svg": "chart-pie",
    "stacked-bar.svg": "chart-bar",
    "stacked-diagram.svg": "chart-arcs",
    "text.svg": "typography",
    "labelingNone.svg": "circle-off",
    "labelingObstacle.svg": "barrier-block",
    "labelingRuleBased.svg": "list-tree",
    "heatmap.svg": "flame",
    "mIconRenderOnTerrain.svg": "mountain",
    "styleicons/color.svg": "color-swatch",
    "styleicons/multibandcolor.svg": "palette",
    "styleicons/paletted.svg": "color-swatch",
    "styleicons/singlebandgray.svg": "contrast",
    "styleicons/singlebandpseudocolor.svg": "color-filter",
    "styleicons/singlecolor.svg": "droplet",
    # ---- Layout designer -------------------------------------------------
    "mActionAdd3DMap.svg": "cube+plus",
    "mActionAddArrow.svg": "arrow-narrow-right",
    "mActionAddBasicCircle.svg": "oval",
    "mActionAddBasicRectangle.svg": "rectangle",
    "mActionAddBasicShape.svg": "shape",
    "mActionAddBasicTriangle.svg": "triangle",
    "mActionAddChart.svg": "chart-bar",
    "mActionAddHtml.svg": "html",
    "mActionAddLegend.svg": "list-details",
    "mActionAddManualTable.svg": "table+plus",
    "mActionAddMap.svg": "map+star",
    "mActionAddNodesItem.svg": "vector-spline",
    "mActionAddTable.svg": "table",
    "mActionElevationProfile.svg": "elev-below",
    "mActionLabel.svg": "typography",
    "mLayoutItemLabel.svg": "typography",
    "mLayoutItemMap.svg": "map",
    "mActionAlignBottom.svg": "layout-align-bottom",
    "mActionAlignHCenter.svg": "layout-align-center",
    "mActionAlignLeft.svg": "layout-align-left",
    "mActionAlignRight.svg": "layout-align-right",
    "mActionAlignTop.svg": "layout-align-top",
    "mActionAlignVCenter.svg": "layout-align-middle",
    "mActionDistributeBottom.svg": "distribute-v-right",
    "mActionDistributeTop.svg": "distribute-v-left",
    "mActionDistributeVCenter.svg": "distribute-v-center",
    "mActionDistributeVSpace.svg": "distribute-v-space",
    "mActionDistributeLeft.svg": "distribute-h-left",
    "mActionDistributeRight.svg": "distribute-h-right",
    "mActionDistributeHCenter.svg": "distribute-h-center",
    "mActionDistributeHSpace.svg": "distribute-h-space",
    "mActionResizeNarrowest.svg": "resize-narrowest",
    "mActionResizeWidest.svg": "resize-widest",
    "mActionResizeShortest.svg": "resize-shortest",
    "mActionResizeTallest.svg": "resize-tallest",
    "mActionResizeSquare.svg": "square",
    "mActionRaiseItems.svg": "arrow-bar-up",
    "mActionLowerItems.svg": "arrow-bar-down",
    "mActionMoveItemsToTop.svg": "arrow-bar-to-up",
    "mActionMoveItemsToBottom.svg": "arrow-bar-to-down",
    "mActionGroupItems.svg": "box-multiple",
    "mActionUngroupItems.svg": "box-multiple+x",
    "mActionLockItems.svg": "lock",
    "mActionUnlockAll.svg": "lock-open",
    "mActionMoveItemContent.svg": "arrows-move",
    "mActionZoomToArea.svg": "zoom-in-area",
    "mActionDuplicateLayout.svg": "copy",
    "mActionFilePrint.svg": "printer",
    "mActionLayers.svg": "stack-2",
    "mActionSetToCanvasExtent.svg": "frame",
    "mActionSetToCanvasScale.svg": "ruler",
    "mActionViewExtentInCanvas.svg": "focus-2",
    "mActionViewScaleInCanvas.svg": "zoom-scan",
    "mActionAtlasFirst.svg": "player-skip-back",
    "mActionAtlasLast.svg": "player-skip-forward",
    "mActionAtlasNext.svg": "chevron-next",
    "mActionAtlasPrev.svg": "chevron-left",
    "mActionAtlasSettings.svg": "book-2",
    "mIconAtlas.svg": "book-2",
    "vector_grid.svg": "grid-dots",
    # ---- Processing ------------------------------------------------------
    "providerGdal.svg": "file-database",
    "providerGrass.svg": "plant",
    "providerQgis.svg": "hexagon-letter-q",
    "qgis_icon.svg": "hexagon-letter-q",
    "mIconIterate.svg": "repeat",
    "mIconModelInput.svg": "plus",
    "mActionRunSelected.svg": "player-play+check",
    "mesh/Elevation.svg": "mountain",
    "mActionEditHelpContent.svg": "message-question",
    "mActionSaveAsPython.svg": "brand-python",
    "mAddToProject.svg": "file-import",
    "algorithms/mAlgorithmAddGeometryAttributes.svg": "ruler-measure",
    "algorithms/mAlgorithmBasicStatistics.svg": "chart-bar",
    "algorithms/mAlgorithmBuffer.svg": "buffer",
    "algorithms/mAlgorithmCellStatistics.svg": "calc-raster",
    "algorithms/mAlgorithmCellStatisticsPercentRank.svg": "percentage",
    "algorithms/mAlgorithmCellStatisticsPercentile.svg": "percentage",
    "algorithms/mAlgorithmCentroids.svg": "centroids",
    "algorithms/mAlgorithmCheckGeometry.svg": "shield-check",
    "algorithms/mAlgorithmClip.svg": "clip",
    "algorithms/mAlgorithmCollect.svg": "packages",
    "algorithms/mAlgorithmConcaveHull.svg": "hull-concave",
    "algorithms/mAlgorithmConstantRaster.svg": "raster-grid",
    "algorithms/mAlgorithmConvexHull.svg": "hull-convex",
    "algorithms/mAlgorithmCreateGrid.svg": "layout-grid",
    "algorithms/mAlgorithmDelaunay.svg": "triangles",
    "algorithms/mAlgorithmDifference.svg": "layers-difference",
    "algorithms/mAlgorithmDissolve.svg": "dissolve",
    "algorithms/mAlgorithmDistanceMatrix.svg": "table",
    "algorithms/mAlgorithmExtractLayerExtent.svg": "frame",
    "algorithms/mAlgorithmExtractVertices.svg": "point",
    "algorithms/mAlgorithmFillNoData.svg": "paint",
    "algorithms/mAlgorithmFuzzifyGaussian.svg": "wave-sine",
    "algorithms/mAlgorithmFuzzifyLarge.svg": "wave-sine",
    "algorithms/mAlgorithmFuzzifyLinear.svg": "wave-sine",
    "algorithms/mAlgorithmFuzzifyNear.svg": "wave-sine",
    "algorithms/mAlgorithmFuzzifyPower.svg": "wave-sine",
    "algorithms/mAlgorithmFuzzifySmall.svg": "wave-sine",
    "algorithms/mAlgorithmIntersect.svg": "layers-intersect",
    "algorithms/mAlgorithmLineDensity.svg": "raster-grid",
    "algorithms/mAlgorithmLineIntersections.svg": "intersection",
    "algorithms/mAlgorithmLineToPolygon.svg": "line-to-polygon",
    "algorithms/mAlgorithmMeanCoordinates.svg": "target",
    "algorithms/mAlgorithmMergeLayers.svg": "arrows-join",
    "algorithms/mAlgorithmMultiToSingle.svg": "parts-split",
    "algorithms/mAlgorithmNearestNeighbour.svg": "chart-dots",
    "algorithms/mAlgorithmNetworkAnalysis.svg": "route",
    "algorithms/mAlgorithmNormalRaster.svg": "dice",
    "algorithms/mAlgorithmOffsetLines.svg": "baseline-density-medium",
    "algorithms/mAlgorithmPolygonToLine.svg": "polygon-to-line",
    "algorithms/mAlgorithmRandomExponentialRaster.svg": "dice",
    "algorithms/mAlgorithmRandomGammaRaster.svg": "dice",
    "algorithms/mAlgorithmRandomPointsInPolygons.svg": "chart-scatter",
    "algorithms/mAlgorithmRandomPointsOnLines.svg": "chart-scatter",
    "algorithms/mAlgorithmRandomPointsWithinExtent.svg": "chart-scatter",
    "algorithms/mAlgorithmRandomPointsWithinPolygon.svg": "chart-scatter",
    "algorithms/mAlgorithmRandomPoissonRaster.svg": "dice",
    "algorithms/mAlgorithmRandomRaster.svg": "dice",
    "algorithms/mAlgorithmRasterCalculator.svg": "calc-raster",
    "algorithms/mAlgorithmRectanglesOvalsDiamonds.svg": "shape-2",
    "algorithms/mAlgorithmRegularPoints.svg": "grid-dots",
    "algorithms/mAlgorithmRoundRastervalues.svg": "decimal",
    "algorithms/mAlgorithmSelectDistance.svg": "radar",
    "algorithms/mAlgorithmSelectRandom.svg": "dice",
    "algorithms/mAlgorithmSimplify.svg": "simplify",
    "algorithms/mAlgorithmSingleToMulti.svg": "parts-join",
    "algorithms/mAlgorithmSplitLayer.svg": "arrows-split",
    "algorithms/mAlgorithmSumLengthLines.svg": "sum",
    "algorithms/mAlgorithmSumPoints.svg": "sum",
    "algorithms/mAlgorithmSymmetricalDifference.svg": "layers-symdiff",
    "algorithms/mAlgorithmUnion.svg": "layers-union",
    "algorithms/mAlgorithmUniqueValues.svg": "list",
    "algorithms/mAlgorithmVoronoi.svg": "voronoi",
    # ---- Python console / script editors --------------------------------
    "console/iconClassBrowserConsole.svg": "list-tree",
    "console/iconCodepadConsole.svg": "code",
    "console/iconCommentEditorConsole.svg": "message",
    "console/iconFileTabsMenuConsole.svg": "files",
    "console/iconFormatCode.svg": "indent-increase",
    "console/iconHelpConsole.svg": "help-circle",
    "console/iconHideToolConsole.svg": "eye-off",
    "console/iconNewTabEditorConsole.svg": "file+plus",
    "console/iconRestoreTabsConsole.svg": "history",
    "console/iconSearchEditorConsole.svg": "search",
    "console/iconSettingsConsole.svg": "settings",
    "console/iconShowEditorConsole.svg": "layout-sidebar-right",
    "console/iconSyntaxErrorConsole.svg": "alert-triangle",
    "mActionScriptOpen.svg": "folder-open",
    "mActionIncreaseFont.svg": "text-increase",
    "mActionDecreaseFont.svg": "text-decrease",
    "mIconQgsProjectFile.svg": "file-settings",
    # ---- Processing images loaded from the plugin folder (EXTERNAL) -------
    # ---- More providers / DB Manager ------------------------------------
    "mIconOracle.svg": "db-oracle",
    "mIconDbSchema.svg": "folder",
    "mIconVirtualLayer.svg": "sql",
    "mActionCreateTable.svg": "table+plus",
    "mActionDeleteTable.svg": "table+x",
    "mIconAfs.svg": "web-afs",
    "mIconAms.svg": "web-ams",
    "mIconEsriI3s.svg": "buildings",
    "mIconPointCloudLayer.svg": "grain",
    "mIconTiledSceneLayer.svg": "buildings",
    "mIconFolderParams.svg": "folder",
    "mIconFolderOpenParams.svg": "folder-open",
    "mIconFolderHomeParams.svg": "home",
    "mIconFolderLinkParams.svg": "folder",
    "db_manager/mActionDBImport.svg": "database-import",
    "db_manager/mActionDBExport.svg": "database-export",
    "db_manager/mActionSQLWindow.svg": "sql",
    "db_manager/dbmanager.svg": "database-cog",
    "processing/interpolation.png": "interpolate",
    "processing/menu.png": "menu-2",
    "processing/gdaltools/24-to-8-bits.png": "color-swatch",
    "processing/gdaltools/8-to-24-bits.png": "palette",
    "processing/gdaltools/contour.png": "chart-area-line",
    "processing/gdaltools/grid.png": "grid-dots",
    "processing/gdaltools/merge.png": "arrows-join",
    "processing/gdaltools/nearblack.png": "contrast",
    "processing/gdaltools/polygonize.png": "polygon",
    "processing/gdaltools/projection-add.png": "world-latitude+plus",
    "processing/gdaltools/projection-export.png": "file-export",
    "processing/gdaltools/proximity.png": "radar",
    "processing/gdaltools/raster-clip.png": "crop",
    "processing/gdaltools/raster-info.png": "info-circle",
    "processing/gdaltools/raster-overview.png": "pyramid",
    "processing/gdaltools/rasterize.png": "raster-grid",
    "processing/gdaltools/sieve.png": "filter",
    "processing/gdaltools/tiles.png": "layout-grid",
    "processing/gdaltools/translate.png": "replace",
    "processing/gdaltools/vrt.png": "raster-grid+star",
    "processing/gdaltools/warp.png": "world-latitude+cog",
    # ---- Everything else QGIS draws (1.3): layout designer, form widgets,
    # shape tools, indicators, tasks, certificates, console, georeferencer.
    # Left to QGIS in every style: mouse cursors, the easing-curve previews
    # (their shape is the information), rating stars, the transparency
    # checkerboard and an empty spacer (see NOT_REPLACED).
    "cap_flat.svg": "cap-flat", "cap_round.svg": "cap-round", "cap_square.svg": "cap-square",
    "join_bevel.svg": "join-bevel", "join_miter.svg": "join-miter", "join_round.svg": "join-round",
    "downloading_svg.svg": "cloud-download", "extents.svg": "frame",
    # GRASS projects and mapsets: QGIS gives both the GRASS logo
    # (grass_mapset.svg; a project's icon() asks for it too), so they stand
    # apart from the plain folders listed beside them (issue #9: as folders
    # every GRASS folder looked listed twice). The open mapset checked, the
    # ones in the search path with a magnifier, as QGIS marks them.
    "grass_location.svg": "plant", "grass_mapset.svg": "plant", "grass_mapset_open.svg": "plant+check",
    "grass_mapset_search.svg": "plant+search",
    "labelingCalloutCurved.svg": "vector-spline", "labelingCalloutManhattan.svg": "corner-down-right",
    "labelingCalloutSimple.svg": "line", "locked_repeating.svg": "repeat",
    "mAction3DNavigation.svg": "cube", "mActionActive.svg": "circle-check", "mActionAddAmsLayer.svg": "web-ams",
    "mActionAddExpression.svg": "math-function+plus", "mActionCaptureCurveFromFeature.svg": "vector-spline",
    "mActionCircle2TangentsPoint.svg": "shape-circle-2tan", "mActionCircle3Points.svg": "shape-circle-3p",
    "mActionCircle3Tangents.svg": "shape-circle-3tan", "mActionCircleCenterPoint.svg": "shape-circle-center",
    "mActionCircularStringCurvePoint.svg": "vector-spline", "mActionComposerManager.svg": "layout-board",
    "mActionCopyProfileSettings.svg": "copy", "mActionDeleteModelComponent.svg": "trash",
    "mActionDeselectAllTree.svg": "deselect", "mActionDigitizeShape.svg": "shape",
    "mActionDigitizeWithBezier.svg": "vector-bezier-2", "mActionDigitizeWithCurve.svg": "vector-spline",
    "mActionDigitizeWithNURBS.svg": "vector-spline", "mActionDuplicateComposer.svg": "copy",
    "mActionDuplicateFeature.svg": "copy", "mActionDuplicateFeatureDigitized.svg": "copy+plus",
    "mActionEditBold.svg": "bold", "mActionEditCutDisabled.svg": "cut", "mActionEditHtml.svg": "html",
    "mActionEditIndentLess.svg": "indent-decrease", "mActionEditIndentMore.svg": "indent-increase",
    "mActionEditInsertImage.svg": "photo+plus", "mActionEditInsertLink.svg": "link",
    "mActionEditItalic.svg": "italic", "mActionEditModelComponent.svg": "pencil",
    "mActionEditUnderline.svg": "underline", "mActionStrikeOut.svg": "strikethrough",
    "mActionEllipseCenterPoint.svg": "shape-ellipse-center-point", "mActionEllipseExtent.svg": "shape-ellipse-extent", "mActionEllipseFoci.svg": "shape-ellipse-foci",
    "mActionExport.svg": "file-export", "mActionFeatureArrayLine.svg": "grid-dots", "mActionFileExit.svg": "logout",
    "mActionFilter.svg": "filter", "mActionFilterTableFields.svg": "filter",
    "mActionFirst.svg": "player-skip-back", "mActionLast.svg": "player-skip-forward",
    "mActionFromLargestFeature.svg": "focus-2", "mActionFromSelectedFeature.svg": "focus-2",
    "mActionLabelAnchorCenter.svg": "focus-centered", "mActionLabelAnchorCustom.svg": "target",
    "mActionLabelAnchorEnd.svg": "arrow-bar-to-right", "mActionLabelAnchorStart.svg": "arrow-bar-to-left",
    "mActionLink.svg": "link", "mActionUnlink.svg": "link-off", "mActionLockExtent.svg": "lock",
    "mActionMapSettings.svg": "settings", "mActionMoveFeatureCopyLine.svg": "arrows-move+plus",
    "mActionMoveFeatureLine.svg": "arrows-move", "mActionMoveVertex.svg": "point",
    "mActionNewComposer.svg": "layout+star", "mActionNewFileGeodatabase.svg": "database+plus",
    "mActionNewFolder.svg": "folder+plus", "mActionPanHighlightFeature.svg": "hand-stop",
    "mActionScaleHighlightFeature.svg": "zoom-scan", "mActionPropertyItem.svg": "list-details",
    "mActionRectangle3PointsDistance.svg": "shape-rect-3p-distance", "mActionRectangle3PointsProjected.svg": "shape-rect-3p-projected",
    "mActionRectangleExtent.svg": "shape-rect-extent", "mActionRegularPolygonCenterCorner.svg": "shape-polygon-center-corner",
    "mActionRegularPolygonCenterPoint.svg": "shape-polygon-center-point", "mActionReload.svg": "refresh", "mActionRemove.svg": "minus",
    "mActionRemoveSelectedFeature.svg": "deselect", "mActionReplace.svg": "replace",
    "mActionSelectAboveLine.svg": "arrow-bar-up", "mActionSelectBelowLine.svg": "arrow-bar-down",
    "mActionSelectPan.svg": "hand-stop", "mActionShowAllLayersGray.svg": "eye",
    "mActionStreamingDigitize.svg": "vector-spline", "mActionSvgAnnotation.svg": "file-type-svg",
    "mActionTextAnnotation.svg": "annotation", "mActionTiltDown.svg": "arrow-down", "mActionTiltUp.svg": "arrow-up",
    "mActionToggleAllLayers.svg": "eye", "mActionTouch.svg": "pointer", "mActionTouch2.png": "pointer",
    "mActionWhatsThis.svg": "help-circle", "mActionZoomInXAxis.svg": "zoom-in",
    "mEditorWidgetAction.svg": "bolt", "mEditorWidgetAttachment.svg": "paperclip",
    "mEditorWidgetBinary.svg": "binary", "mEditorWidgetCheckbox.svg": "square-check",
    "mEditorWidgetClassification.svg": "category", "mEditorWidgetColor.svg": "palette",
    "mEditorWidgetDateTime.svg": "calendar-time", "mEditorWidgetGeometry.svg": "shape",
    "mEditorWidgetHidden.svg": "eye-off", "mEditorWidgetHtml.svg": "html", "mEditorWidgetJsonView.svg": "braces",
    "mEditorWidgetList.svg": "list", "mEditorWidgetQml.svg": "code", "mEditorWidgetRange.svg": "adjustments-horizontal",
    "mEditorWidgetRelationEditor.svg": "hierarchy-2", "mEditorWidgetRelationReference.svg": "link",
    "mEditorWidgetSpacer.svg": "separator-vertical", "mEditorWidgetText.svg": "cursor-text",
    "mEditorWidgetTextEdit.svg": "align-left", "mEditorWidgetUuid.svg": "binary",
    "mEditorWidgetValueMap.svg": "list-details", "mEditorWidgetValueRelation.svg": "list-tree",
    "mIcon3dAxis.svg": "cube", "mIconAlignBottom.svg": "layout-align-bottom", "mIconAlignCenter.svg": "align-center",
    "mIconAlignJustify.svg": "align-justified", "mIconAlignLeft.svg": "align-left",
    "mIconAlignRight.svg": "align-right", "mIconAlignTop.svg": "layout-align-top",
    "mIconAlignVCenter.svg": "layout-align-middle", "mIconAllRings.svg": "ring-all",
    "mIconExteriorRing.svg": "ring-exterior", "mIconInteriorRings.svg": "ring-interior",
    "mIconArrangeSymbolsLeft.svg": "arrow-bar-to-left", "mIconArrangeSymbolsRight.svg": "arrow-bar-to-right",
    "mIconBrowserRelations.svg": "hierarchy-2", "mIconCamera.svg": "photo",
    "mIconCertificate.svg": "shield-check", "mIconCertificateMissing.svg": "alert-triangle",
    "mIconCertificateTrusted.svg": "shield-check", "mIconCertificateUntrusted.svg": "shield-check+x",
    "mIconCesium3dTiles.svg": "buildings", "mIconClearItem.svg": "close-x", "mIconClearTextHover.svg": "backspace",
    "mIconCloseTab.svg": "close-x", "mIconCloseTabHover.svg": "close-x", "mIconCollapseSmall.svg": "chevron-down",
    "mIconExpandSmall.svg": "chevron-right", "mIconColorBox.svg": "color-swatch", "mIconColorLocked.svg": "lock",
    "mIconColorPicker.svg": "droplet", "mIconColorSwatches.svg": "color-swatch", "mIconColorUnlocked.svg": "lock-open",
    "mIconColorWheel.svg": "palette", "mIconConnect.svg": "network", "mIconCritical.svg": "alert-triangle",
    "mIconDataDefine.svg": "variable", "mIconDataDefineOn.svg": "variable+dot",
    "mIconDataDefineError.svg": "variable+x", "mIconDataDefineExpression.svg": "math-function",
    "mIconDataDefineExpressionOn.svg": "math-function+dot", "mIconDataDefineExpressionError.svg": "math-function+x",
    "mIconDataDefineColor.svg": "palette", "mIconDataDefineColorOn.svg": "palette+dot",
    "mIconDelete.svg": "trash", "mIconDelimitedText.svg": "file-type-csv", "mIconDeselected.svg": "square",
    "mIconSelected.svg": "square-check", "mIconDropDownMenu.svg": "chevron-down", "mIconHamburgerMenu.svg": "menu-2",
    "mIconEditableEdits.svg": "pencil", "mIconFileLink.svg": "file-symlink", "mIconFolderLink.svg": "folder",
    "mIconFolder24.svg": "folder", "mIconFolderProject.svg": "folder", "mIconFloaterCartesian.svg": "ruler",
    "mIconFloaterEllipsoid.svg": "world", "mIconGoochMaterial.svg": "sphere",
    "mIconPhongTexturedMaterial.svg": "sphere", "mIconSimpleLineMaterial.svg": "sphere", "mIconGpx.svg": "gps",
    "mIconHtml.svg": "html", "mIconImageServer.svg": "raster-grid", "mIconInfo.svg": "info-circle",
    "mIconJoinHasNotUpsertOnEdit.svg": "link-off", "mIconJoinNotEditable.svg": "link-off",
    "mIconJoinedLayerNotEditable.svg": "link-off", "mIconLabelQuadrantCenter.svg": "focus-centered",
    "mIconLabelQuadrantOffset.svg": "arrows-up-right", "mIconLayer.png": "stack-2", "mIconListView.svg": "list",
    "mIconTreeView.svg": "list-tree", "mIconMemory.svg": "temp-layer", "mIconModelOutput.svg": "arrow-bar-to-right",
    "mIconModelerCollapse.svg": "chevron-down", "mIconModelerExpand.svg": "chevron-right",
    "mIconNetworkLogger.svg": "network", "mIconNoPyramid.svg": "pyramid+minus", "mIconPyramid.svg": "pyramid",
    "mIconOws.svg": "world", "mIconProjectionDisabled.svg": "world-latitude+x", "mIconQptFile.svg": "template",
    "mIconRasterGroup.svg": "raster-grid", "mIconRasterLink.svg": "raster-grid", "mIconRasterVector.svg": "transform",
    "mIconRememberDisabled.svg": "bookmark+minus", "mIconRememberEnabled.svg": "bookmark",
    "mIconReport.svg": "report", "mIconSearchCaseSensitive.svg": "letter-case", "mIconSearchRegex.svg": "brackets",
    "mIconSearchWholeWord.svg": "abc", "mIconSearchWrapAround.svg": "repeat", "mIconSelectLocked.svg": "lock",
    "mIconSelectUnlocked.svg": "lock-open", "mIconShadow.svg": "shadow", "mIconStoredQueries.svg": "sql",
    "mIconSurfaceElevationFillAbove.svg": "elev-above", "mIconSurfaceElevationFillBelow.svg": "elev-below",
    "mIconSurfaceElevationLine.svg": "elev-line", "mIconTemporalRaster.svg": "clock",
    "mIconTimerContinue.svg": "player-play", "mIconTimerPause.svg": "player-pause",
    "mIconVertexCoordinates.svg": "point", "mIconZoom.svg": "zoom-in",
    "mIndicatorBadLayer.svg": "alert-triangle", "mIndicatorEmbedded.svg": "link",
    "mIndicatorFieldComment.svg": "message", "mIndicatorFilter.svg": "filter",
    "mIndicatorLayerError.svg": "alert-triangle", "mIndicatorLowAccuracy.svg": "alert-triangle",
    "mIndicatorMemory.svg": "temp-layer", "mIndicatorNoCRS.svg": "world-latitude+x", "mIndicatorNonRemovable.svg": "lock",
    "mIndicatorNotes.svg": "notes", "mIndicatorOffline.svg": "cloud+x", "mIndicatorTemporal.svg": "clock",
    "mIndicatorTimeFromProject.svg": "clock", "mItemBookmark.svg": "bookmark",
    "mLayoutItem.svg": "frame", "mLayoutItem3DMap.svg": "cube", "mLayoutItemChart.svg": "chart-bar",
    "mLayoutItemElevationProfile.svg": "elev-below", "mLayoutItemHtml.svg": "html",
    "mLayoutItemLegend.svg": "list-details", "mLayoutItemMarker.svg": "map-pin", "mLayoutItemPicture.svg": "photo",
    "mLayoutItemPolygon.svg": "polygon", "mLayoutItemPolyline.svg": "line", "mLayoutItemScaleBar.svg": "scalebar",
    "mLayoutItemShapeEllipse.svg": "oval", "mLayoutItemShapeRectangle.svg": "rectangle",
    "mLayoutItemShapeTriangle.svg": "triangle", "mLayoutItemTable.svg": "table",
    "mMessageLogRead.svg": "message", "mSensor.svg": "antenna",
    "mTaskCancel.svg": "x", "mTaskComplete.svg": "circle-check", "mTaskOnHold.svg": "player-pause",
    "mTaskQueued.svg": "clock", "mTaskRunning.svg": "player-play", "mTaskTerminated.svg": "alert-triangle",
    "mToggleAliases.svg": "label", "multieditChangedValues.svg": "pencil", "multieditMixedValues.svg": "equal-not",
    "multieditSameValues.svg": "equal", "pin.svg": "pin", "pluginDeprecated.svg": "alert-triangle",
    "pluginExperimental.png": "flame", "pluginNew.svg": "sparkles", "pluginUpgrade.svg": "arrow-up",
    "providerOtb.svg": "raster-grid", "providerSaga.svg": "tool", "rendererGrassSymbol.svg": "plant",
    "repositoryConnected.svg": "network", "repositoryDisabled.svg": "network+minus",
    "repositoryUnavailable.svg": "alert-triangle", "sync_views.svg": "arrows-exchange", "transformed.svg": "transform",
    "unlockedGray.svg": "lock-open", "styleicons/pointcloudextent.svg": "frame",
    "cadtools/delta.svg": "triangle", "cadtools/lock.svg": "lock",
    "checks/InvalidGeometry.svg": "alert-triangle", "checks/MissingVertex.svg": "point",
    "checks/Overlap.svg": "layers-intersect", "checks/SliverOrGap.svg": "layers-difference",
    "console/classBrowserHelp.png": "help-circle", "console/consoleHelp.png": "help-circle",
    "console/editorHelp.png": "help-circle", "console/iconClassTreeWidgetConsole.svg": "box",
    "console/iconFunctionTreeWidgetConsole.svg": "math-function", "console/iconMethodTreeWidgetConsole.svg": "code",
    "console/iconProcessingConsole.svg": "tool", "console/iconQtCoreConsole.svg": "code",
    "console/iconQtGuiConsole.svg": "app-window", "console/iconSearchNextEditorConsole.svg": "search-next",
    "console/iconSearchPrevEditorConsole.svg": "search-prev", "console/iconSyntaxErrorConsoleParams.svg": "alert-triangle",
    "console/iconUncommentEditorConsole.svg": "code",
    "field_indicators/mIndicatorConstraint.svg": "lock", "field_indicators/mIndicatorConstraintHard.svg": "lock",
    "field_indicators/mIndicatorDefaultValue.svg": "variable",
    "field_indicators/mIndicatorDefaultValueApplyOnUpdate.svg": "refresh",
    "georeferencer/mActionAddGCPPoint.svg": "map-pin+plus", "georeferencer/mActionDeleteGCPPoint.svg": "map-pin+x",
    "georeferencer/mActionGDALScript.svg": "terminal-2", "georeferencer/mActionLinkGeorefToQgis.svg": "link+out",
    "georeferencer/mActionLinkQGisToGeoref.svg": "link+down", "georeferencer/mActionLoadGCPpoints.svg": "file-import",
    "georeferencer/mActionMoveGCPPoint.svg": "arrows-move",
    "georeferencer/mActionSaveGCPpointsAs.svg": "device-floppy", "georeferencer/mPushButtonPencil.svg": "pencil",
    "gpsicons/barchart.svg": "chart-bar", "gpsicons/mIconGpsDisconnect.svg": "gps+x",
    "gpsicons/polarchart.svg": "radar",
    "mesh/Depth.svg": "arrow-bar-to-down", "mesh/Height.svg": "arrow-bar-to-up", "mesh/MultiBottom.svg": "stack-2",
    "mesh/MultiTop.svg": "stack-2", "mesh/Sigma.svg": "sum", "mesh/SingleBottom.svg": "arrow-bar-down",
    "mesh/SingleTop.svg": "arrow-bar-up",
    "propertyicons/meshcontoursoff.svg": "chart-area-line+x", "propertyicons/meshvectorsoff.svg": "arrows-up-right+x",
    # DB Manager's and Processing's own images (EXTERNAL).
    "db_manager/about.png": "info-circle", "db_manager/layer_unknown.png": "stack-2",
    "db_manager/namespace.png": "folder", "db_manager/plugged.png": "network",
    "db_manager/unplugged.png": "network+x", "db_manager/view.png": "table",
    "db_manager/view_materialized.png": "table+check", "db_manager/warning-20px.png": "alert-triangle",
    "processing/dem.png": "mountain",
    # ---- Ribbon: menu-only commands QGIS gives no icon ----------------------
    # (studio_ribbon.ICON_FALLBACKS; QGIS has no files of these names).
    "ribbon/close.svg": "file-x",
    "ribbon/exit.svg": "logout",
    "ribbon/revert.svg": "arrow-back-up",
    "ribbon/reselect.svg": "reselect",
    "ribbon/snapping.svg": "magnet",
    "ribbon/export.svg": "file-export",
    "ribbon/import.svg": "file-import",
    # QGIS icons first mapped in v2.0 (they showed QGIS's own drawing).
    "mActionFileNewFromTemplate.svg": "template", "mActionEditBulletList.svg": "list",
    "mActionEditOrderedList.svg": "list-numbers", "mActionSetTimeZone.svg": "clock",
    "algorithms/mAlgorithmInterpolation.svg": "interpolate", "algorithms/mAlgorithmRelief.svg": "hillshade",
    "field_indicators/mIndicatorFieldDomain.svg": "list-details",
    "ribbon/template.svg": "template",
    "ribbon/recent.svg": "clock",
    "ribbon/open-from.svg": "cloud-download",
    "ribbon/save-to.svg": "cloud-upload",
    "ribbon/layouts.svg": "layout",
    "ribbon/models.svg": "sitemap",
    "ribbon/paste-as.svg": "clipboard",
    "ribbon/select.svg": "pointer",
    "ribbon/annotation.svg": "annotation",
    "ribbon/attributes.svg": "forms",
    "ribbon/geometry.svg": "shape",
    "ribbon/3d.svg": "cube",
    "ribbon/filter.svg": "filter",
    "ribbon/measure.svg": "ruler-measure",
    "ribbon/elevation.svg": "elev-below",
    "ribbon/decorations.svg": "decorations",
    "ribbon/preview.svg": "eye", "ribbon/scale-visibility.svg": "eye+search",
    "ribbon/panels.svg": "layout-sidebar",
    "ribbon/full-screen.svg": "maximize",
    "ribbon/map-only.svg": "arrows-maximize",
    "ribbon/add-layer.svg": "stack-2",
    "ribbon/create-layer.svg": "stack-2+star",
    "ribbon/embed.svg": "box-multiple",
    "ribbon/layer-definition.svg": "file-code",
    "ribbon/crs.svg": "world-latitude+check",
    "ribbon/project-crs.svg": "world-latitude",
    "ribbon/properties.svg": "adjustments",
    "ribbon/manage.svg": "settings",
    "ribbon/profiles.svg": "user",
    "ribbon/tools.svg": "tool",
    "ribbon/calculator.svg": "calc-mesh",
    "ribbon/docs.svg": "book",
    "ribbon/bug.svg": "bug",
    "ribbon/donate.svg": "heart",
    "ribbon/community.svg": "users",
    "ribbon/support.svg": "lifebuoy",
    "ribbon/web.svg": "world-www",
}

# Images QGIS keeps in its theme folder that are no icons of a command and
# keep their own look in every style: mouse cursors (their hot spot is
# part of the drawing), the easing-curve previews (their shape is the
# information), rating stars, the transparency checkerboard and an empty
# spacer.
NOT_REPLACED = (
    "cursors/", "interpolation/", "stars_empty.svg", "stars_full.svg", "transp-background_8x8.png",
    "propertyicons/spacer.svg",
)

# Icons QGIS loads from its resources outside the theme folder: name ->
# resource path (the QGIS logo on the Dev Tools documentation page).
RESOURCE_PATHS = {
    "qgis_icon.svg": ":/images/icons/qgis_icon.svg",
}

# Icons that QGIS core plugins load from their own folder instead of the
# theme: name -> path relative to QgsApplication.pkgDataPath().
EXTERNAL = {
    "MetaSearch.svg": "python/plugins/MetaSearch/images/MetaSearch.svg",
    "db_manager/mActionDBImport.svg": "python/plugins/db_manager/icons/mActionDBImport.svg",
    "db_manager/mActionDBExport.svg": "python/plugins/db_manager/icons/mActionDBExport.svg",
    "db_manager/mActionSQLWindow.svg": "python/plugins/db_manager/icons/mActionSQLWindow.svg",
    "db_manager/dbmanager.svg": "python/plugins/db_manager/icons/dbmanager.svg",
    "db_manager/about.png": "python/plugins/db_manager/icons/about.png",
    "db_manager/layer_unknown.png": "python/plugins/db_manager/icons/layer_unknown.png",
    "db_manager/namespace.png": "python/plugins/db_manager/icons/namespace.png",
    "db_manager/plugged.png": "python/plugins/db_manager/icons/plugged.png",
    "db_manager/unplugged.png": "python/plugins/db_manager/icons/unplugged.png",
    "db_manager/view.png": "python/plugins/db_manager/icons/view.png",
    "db_manager/view_materialized.png": "python/plugins/db_manager/icons/view_materialized.png",
    "db_manager/warning-20px.png": "python/plugins/db_manager/icons/warning-20px.png",
    "processing/dem.png": "python/plugins/processing/images/dem.png",
    "processing/interpolation.png": "python/plugins/processing/images/interpolation.png",
    "processing/menu.png": "python/plugins/processing/images/menu.png",
    "processing/gdaltools/24-to-8-bits.png": "python/plugins/processing/images/gdaltools/24-to-8-bits.png",
    "processing/gdaltools/8-to-24-bits.png": "python/plugins/processing/images/gdaltools/8-to-24-bits.png",
    "processing/gdaltools/contour.png": "python/plugins/processing/images/gdaltools/contour.png",
    "processing/gdaltools/grid.png": "python/plugins/processing/images/gdaltools/grid.png",
    "processing/gdaltools/merge.png": "python/plugins/processing/images/gdaltools/merge.png",
    "processing/gdaltools/nearblack.png": "python/plugins/processing/images/gdaltools/nearblack.png",
    "processing/gdaltools/polygonize.png": "python/plugins/processing/images/gdaltools/polygonize.png",
    "processing/gdaltools/projection-add.png": "python/plugins/processing/images/gdaltools/projection-add.png",
    "processing/gdaltools/projection-export.png": "python/plugins/processing/images/gdaltools/projection-export.png",
    "processing/gdaltools/proximity.png": "python/plugins/processing/images/gdaltools/proximity.png",
    "processing/gdaltools/raster-clip.png": "python/plugins/processing/images/gdaltools/raster-clip.png",
    "processing/gdaltools/raster-info.png": "python/plugins/processing/images/gdaltools/raster-info.png",
    "processing/gdaltools/raster-overview.png": "python/plugins/processing/images/gdaltools/raster-overview.png",
    "processing/gdaltools/rasterize.png": "python/plugins/processing/images/gdaltools/rasterize.png",
    "processing/gdaltools/sieve.png": "python/plugins/processing/images/gdaltools/sieve.png",
    "processing/gdaltools/tiles.png": "python/plugins/processing/images/gdaltools/tiles.png",
    "processing/gdaltools/translate.png": "python/plugins/processing/images/gdaltools/translate.png",
    "processing/gdaltools/vrt.png": "python/plugins/processing/images/gdaltools/vrt.png",
    "processing/gdaltools/warp.png": "python/plugins/processing/images/gdaltools/warp.png",
}

# Visible stroke width (in 24x24 icon units) of every glyph, and how much a
# glyph is enlarged around the centre: Tabler glyphs leave a ~3 unit margin,
# so 1.15 makes icons read bigger without changing any widget's icon size.
# Compact sizes (low-density screens, where every pixel is physically
# larger) are enlarged alike since 1.4: at Tabler's own size icons read
# small at QGIS's default icon size, and growing the icon size instead made
# the ribbon and toolbars much taller. (Line widths stay whole device
# pixels, so larger glyphs keep their fine lines.)
STROKE = 1.5
# Extra width (device pixels) of pixel-snapped lines, beyond their whole
# pixels (see render_icon_px).
STROKE_EXTRA = 0.25
SCALE = 1.15
COMPACT_SCALE = 1.15
# Glyphs with a badge are placed from the top-left instead, almost as large
# as the others (at 0.9, badged buttons looked shrunk beside their plain
# neighbours once those were enlarged), a little larger in icons of 20 px
# and below; the badge is smaller and tighter in its corner to make room.
BADGED_SCALE = 1.05
BADGED_SCALE_SMALL = 1.1
# Badges sit bottom-right with a transparent ring cut out of the glyph
# around them, so they read cleanly on any button background, hovered or
# checked (needs Qt >= 6.7 for SVG masks; older Qt draws them touching).
# Add, new, remove-from and accept get a mark drawn like the glyph (same
# colour and line weight), which keeps toolbars calm; delete keeps a red
# dot so destructive buttons stand out, and "dot" (an active-layer or
# update variant) an accent dot.
BADGE_CENTER = 19.3
BADGE_RADIUS = 2.75
BADGE_GAP = 1.8
BADGE_MARKS = {"plus": "plus", "star": "plus", "minus": "minus", "check": "check"}
# Colourful icons have a coloured dot for these badges, delete ("x")
# included, and since 1.6 also for the glyphs whose Tabler drawing gave a
# corner to an arrow (download, upload, export), a gear, a magnifier, a
# play sign or a bolt (COLOR_BADGED).
COLOR_BADGE_MARKS = {**BADGE_MARKS, "x": "x",
                     **{mark: mark for mark in ("down", "up", "out", "cog", "search", "play", "bolt", "expr")}}
# Half the width of a mark, in units.
MARK_ARM = 2.7

# ---- Colourful icons --------------------------------------------------------
# The Colourful style (Plugins > QGIS Studio Themes > Settings > Icons), in
# the manner of professional colour icon sets (Fluent, Office, ArcGIS Pro):
# objects have solid bodies in medium tones with a deeper edge of their own
# hue: gold folders, blue databases, floppy disks and globes, green maps
# and terrain, red pins, bookmarks and erasers. Gold is kept for folders
# and a few things that are gold (a star, the sun); tools and objects such
# as rulers, pencils and locks are grey. Each part of a
# glyph (one of its paths) has a material (COLOR_RECIPES). Actions (zoom,
# pan, settings) and glyphs without a recipe keep the theme's icon colour
# ("ink"), with at most one coloured detail. Documents are white sheets on
# light themes and soft grey ones on dark themes, the lines on them dark.
# The medium tones read on light and dark windows alike.
#
# A part's material: "name" fills its closed outlines with the hue's light
# body (strong names, ending in S, and folders: its medium body) and draws
# its line in the hue's edge; "name!" fills its open lines too (closed by
# a straight line, as SVG does: a cylinder's band, a hill under the sky);
# "name/" draws the line only; "name~" fills like "name" and draws its
# line in the fill's own colour, so the shape has no visible outline (a
# narrow diagonal part, whose 1 px edges would blur over most of it);
# "ink" draws only the line, in the theme's icon colour.
COLOR_HUES = {  # (light body, medium body, edge)
    # 90% of the hues' full saturation, every hue alike.
    "blue": ("#a0c0e2", "#6193c9", "#396da0"),
    "green": ("#a9d09e", "#66a466", "#417a43"),
    "red": ("#eaada7", "#ca6961", "#9e4a44"),
    "amber": ("#eccc78", "#d7a648", "#9e7827"),
    # Folders: the detailed folder's light gold and edge, so a folder keeps
    # its colour when its size changes drawing (the amber read dark).
    "gold": ("#ffe08f", "#f4c25a", "#a5731c"),
    "orange": ("#edb98f", "#d58d53", "#a2642e"),
    "purple": ("#c1b3e3", "#8f7ac8", "#65509f"),
    "teal": ("#9accc6", "#4b9e94", "#30746d"),
    "neutral": ("#d7dbe0", "#9ba3ac", "#6c747f"),
    # Wood: a clipboard's board, a brush's handle.
    "wood": ("#d8b48e", "#b88352", "#7d5429"),
    # The toolbox's red (ArcGIS's red toolboxes).
    "toolred": ("#d0756d", "#c4564e", "#923a33"),
    # Steel: a hammer's head, darker than the neutral greys.
    "steel": ("#8a939d", "#5f6873", "#3a414a"),
    # Leaf: a light green a little deeper than green's (the puzzle piece).
    "leaf": ("#93c287", "#66a466", "#417a43"),
    # Brighter tones for the Python logo and a hammer's handle.
    "pyblue": ("#bcd9f7", "#5fa2ea", "#2f6fb5"),
    "pyyellow": ("#ffe49c", "#ffc93d", "#b07f12"),
    "woodlight": ("#eed9bd", "#e0bf96", "#8c6235"),
}
# Paper (fill, edge) on light and dark themes.
COLOR_MODES = ("light", "dark")
PAPER = {"light": ("#ffffff", "#8a939d"), "dark": ("#d3d7dc", "#a3abb3")}
# A sheet: paper, but lighter on dark themes (the palette).
SHEET_DARK = "#eceef1"
# A magnifier's light glass, in an ink frame.
GLASS = "#c8dcef"
# Signs (info, help, warning, OK): solid, in the hue's medium body, with a
# white (or dark) mark.
SIGNS = frozenset(("info-circle", "info-square-rounded", "help-circle", "alert-triangle", "circle-check"))
DARK_MARK = "#33383e"
# Details on a fill (a clock's hands, a gear on a page, the lines of a
# message) are drawn in a colour with at least this contrast to it (WCAG's
# minimum for graphics), so they read on light and dark themes alike.
DETAIL_CONTRAST = 3.0
# What the theme's icon colour is like on light and dark themes, to tell
# whether it reads on a fill.
THEME_INK = {"light": "#3a3d42", "dark": "#d4d6d8"}
# The hue of each material.
MATERIAL_HUES = {
    "paper": "paper", "gray": "neutral", "grayS": "neutral", "white": "white", "dark": "dark",
    "folder": "gold", "yellow": "amber", "yellowS": "amber", "brown": "amber", "brownS": "amber",
    "glass": "glass", "blue": "blue", "blueS": "blue", "green": "green", "greenS": "green",
    "red": "red", "redS": "red", "pink": "red", "pinkS": "red", "orange": "orange", "orangeS": "orange",
    "purple": "purple", "purpleS": "purple", "teal": "teal", "tealS": "teal", "toolred": "toolred", "wood": "wood", "woodS": "wood",
    "toolredS": "toolred", "steel": "steel", "steelS": "steel", "gold": "gold", "goldS": "gold",
    "leaf": "leaf", "sheet": "sheet",
    "pyblueS": "pyblue", "pyyellowS": "pyyellow", "woodlightS": "woodlight",
}
# Colourful badges (since 1.6) are small solid dots in the icon's
# bottom-right corner, without a symbol: green to add or create, red to
# remove, delete or cancel, blue for any other action (download, export,
# settings, search, check, run). A disc with a white symbol in it hid too
# much of the icon behind.
# 7.12.2026: calmer and a touch darker (was #36a447, #e5463c, #2f7fe0).
BADGE_COLORS = {"add": "#3c9149", "remove": "#d34a41", "other": "#357ace", "upgrade": "#f2cf63"}
BADGE_KINDS = {"plus": "add", "star": "add", "minus": "remove", "x": "remove"}
# Colourful Pro badge colours of particular icons (glyph+badge), past the
# mark's kind (v1.9, user): plugins installed green, not installed (new)
# and upgradeable blue, incompatible red.
SPEC_BADGE_KINDS = {"puzzle+check": "add", "puzzle+star": "other", "puzzle+dot": "upgrade", "puzzle+x": "remove"}
# v1.9 round 5 (user): upgradeable plugins yellow (the dot badge, otherwise
# an accent-mask dot, drawn in the colour layer); every plugin badge gets a
# 1 px white ring so it does
# not blend with the green and blue of the drawing.
SPEC_BADGE_RING = {"light": "#ffffff", "dark": "#ffffff"}
# The ringed dots are laid on the finished icon (no palette): the shared
# selection yellow as the palette shows it.
RING_BADGE_COLOURS = {"#f2cf63": "#f5d04c"}


def _badge_size(size):
    """The diameter in device pixels of the badge dot of an icon of `size`
    px: odd, so the dot is centred on a pixel."""
    if size <= 17:
        return 5
    if size <= 26:
        return 7
    if size <= 36:
        return 9
    return 11


def _badge_hole(size):
    """(centre, radius) of the dot in the icon's corner and of the hole cut
    out of the glyph around it, a pixel wider."""
    d = _badge_size(size)
    c = size - d / 2
    return c, d / 2 + 1


def _disc_badge(mark, mode, size):
    """The badge dot of an icon of `size` px for `mark`, its edge as dark as
    the outlines (_look)."""
    c, _hole = _badge_hole(size)
    color = BADGE_COLORS[BADGE_KINDS.get(mark, "other")]
    if mark in ARROW_MARKS:
        return _arrow_badge(mark, c, _badge_size(size), color)
    share = _look()[0]
    edge = OUTLINE if share is None else _mix(color, "#000000", share)
    r = _badge_size(size) / 2 - 0.5
    return f'<circle cx="{_num(c)}" cy="{_num(c)}" r="{_num(r)}" fill="{color}" stroke="{edge}" stroke-width="1"/>'


# Fills are flat since 1.4, as ArcGIS Pro's icons (_color_body, _lg). The
# shading below (lit towards white at the top, deepened towards the hue's
# edge at the bottom) is still defined for any fill that refers to it.
SHADE_TOP = 0.25
SHADE_BOTTOM = 0.18
_SHADE = re.compile(r'fill="url\(#g([0-9a-f]{6})\)"')
# How much a detail's hue is deepened, per step, to read on a fill.
DEEP = 0.22
# The hue of each fill colour (paper is grey, glass blue), for details on
# them: a fill's edge colour, and shading towards it.
FILL_HUES = {
    **{tone: hue for hue, tones in COLOR_HUES.items() for tone in tones[:2]},
    **{fill: "neutral" for fill, _edge in PAPER.values()},
    GLASS: "blue", "#ffffff": "neutral",
}


def _mix(color, other, amount):
    """#rrggbb `color` moved `amount` (0 to 1) towards `other`."""
    a = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * amount):02x}" for x, y in zip(a, b))


def _shade_to(fill):
    """What a fill deepens towards at its bottom: its hue's edge, or
    black for a colour of no hue."""
    hue = FILL_HUES.get(fill)
    return COLOR_HUES[hue][2] if hue in COLOR_HUES else "#000000"


def _shading(body):
    """The <defs> of the shaded fills `body` (SVG text) refers to."""
    used = sorted(set(_SHADE.findall(body)))
    if not used:
        return ""
    stops = "".join(
        f'<linearGradient id="g{c}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{_mix("#" + c, "#ffffff", SHADE_TOP)}"/>'
        f'<stop offset="1" stop-color="{_mix("#" + c, _shade_to("#" + c), SHADE_BOTTOM)}"/></linearGradient>'
        for c in used
    )
    return f"<defs>{stops}</defs>"


# Outlines: coloured edges are deepened a little towards black on every
# theme (a deep shade of each object's own colour, not near-black, so 1 px
# edges stay crisp but read fine on light and dark windows alike, more on
# dark ones). No shadow is cast outside the icons: they sit flat on their
# toolbars, as Fluent's and ArcGIS Pro's do. Highlights (light lines), the
# theme's icon colour and badge marks keep their colours.
# Since 1.6 deeper (still 1 px), for more contrast between the edges and
# the light bodies.
OUTLINE_DEEPEN = {"light": 0.45, "dark": 0.5}
_EDGE = re.compile(r'stroke="(#[0-9a-fA-F]{6})"')


_TAG = re.compile(r"<\w+\b[^>]*>")


def _deepen(body, mode):
    """`body` (SVG) with its coloured edges deepened (OUTLINE_DEEPEN).
    Lines standing on the window (class "bg") keep their colour: deepened,
    a red X sank into a dark message bar."""
    def edge(match):
        color = match.group(1).lower()
        if _luminance(color) > 0.55:
            return match.group(0)
        return f'stroke="{_mix(color, "#000000", OUTLINE_DEEPEN[mode])}"'

    def element(match):
        tag = match.group(0)
        return tag if 'class="bg"' in tag else _EDGE.sub(edge, tag)
    return _TAG.sub(element, body)


def color_ink_px(width):
    """Width in device pixels of the lines Colourful icons draw in the
    theme's icon colour (actions, ink-only icons) and of their badge marks,
    on a screen whose lines are `width`: 1 px up to 175 percent, like the
    coloured hairlines beside them (at the screen's width they read twice
    as heavy), 2 px at 200 percent, where 1 px would be faint."""
    return 1 if width <= 2 else 2


def color_stroke_px(width):
    """Width in device pixels of the coloured edges and details of
    Colourful icons on a screen whose lines are `width`: a hairline of
    1 px on every screen (200 percent included), as in ArcGIS Pro and
    Fluent, whose objects have fine edges; their solid bodies carry the
    shape. Lines in the theme's icon colour (actions) and the marks of
    signs keep `width`."""
    return 1


def _mark_path(mark, c, arm):
    """Path data of a single-colour icon's badge mark (BADGE_MARKS) centred
    on (c, c), `arm` from centre to end, in whatever units the caller draws
    in."""
    if mark == "plus":
        return f"M{_num(c - arm)} {_num(c)}H{_num(c + arm)}M{_num(c)} {_num(c - arm)}V{_num(c + arm)}"
    if mark == "minus":
        return f"M{_num(c - arm)} {_num(c)}H{_num(c + arm)}"
    # A check mark: short stroke down to the right, long stroke up.
    return (f"M{_num(c - arm)} {_num(c + arm * 0.05)}L{_num(c - arm * 0.3)} {_num(c + arm * 0.7)}"
            f"L{_num(c + arm)} {_num(c - arm * 0.65)}")

_BODY = re.compile(r"<svg[^>]*>(.*)</svg>", re.S)
_FRAME = re.compile(r'<path stroke="none" d="M0 0h24v24H0z" fill="none"\s*/>')
_PATH = re.compile(r'<path\s+d="([^"]*)"([^>]*?)\s*/>')
_TOKEN = re.compile(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "A": 7}


def glyph_names():
    """Every Tabler glyph the map references."""
    return sorted({spec.split("+")[0] for spec in ICON_MAP.values()})


def unique_icons():
    """One icon name per distinct spec (several names share a drawing)."""
    first = {}
    for name, spec in ICON_MAP.items():
        first.setdefault(spec, name)
    return list(first.values())


# Glyphs redrawn from their Tabler original (same 24 unit grid and style),
# where a detail read too weak at toolbar sizes:
# - info-circle: Tabler's "i" is a 4 unit stem and a dot drawn as a
#   zero-length line, one pixel at 1 px strokes; here a solid dot and a
#   taller stem with a foot.
# - sql: the letters, 8 units tall, stretched to 11.2 (and 5 % wider) so
#   they fill more of the button; sql-raised (with a badge) sits higher, so
#   the "L" stays clear of the badge's cut-out. The "Q" is drawn like the
#   "S" (and the "SHP" letters): straight sides with small rounded corners,
#   its tail a short slant below the bowl, so the bowl stays as open as an
#   "H" or "P" at 1 px lines (a tail inside it filled it in).
# - shp-raised: "SHP" for shapefiles, drawn like sql-raised.
# - feather (SpatiaLite): Tabler's three barbs, small steps along the
#   quill, blurred together at toolbar sizes; here without the middle one,
#   and the quill only below the vane.
# Globes leaving a corner for their symbol (gear, arrow, magnifier): Tabler
# draws their outline as one three-quarter arc, which the pixel snapping
# can only move (see _snapped_path), a pixel off the latitude lines ending
# on it; a half and a quarter circle are fitted to their snapped ends.
GLOBE_OUTLINE = '<path d="M21 12a9 9 0 0 0 -18 0a9 9 0 0 0 9 9"/>'
CUSTOM_GLYPHS = {
    "world-cog": GLOBE_OUTLINE + (
        '<path d="M3.6 9h16.8"/><path d="M3.6 15h8.9"/><path d="M11.5 3a17 17 0 0 0 0 18"/>'
        '<path d="M12.5 3a16.992 16.992 0 0 1 2.522 10.376"/>'
        '<path d="M17.001 19a2 2 0 1 0 4 0a2 2 0 1 0 -4 0"/><path d="M19.001 15.5v1.5"/>'
        '<path d="M19.001 21v1.5"/><path d="M22.032 17.25l-1.299 .75"/><path d="M17.27 20l-1.3 .75"/>'
        '<path d="M15.97 17.25l1.3 .75"/><path d="M20.733 20l1.3 .75"/>'
    ),
    "world-download": GLOBE_OUTLINE + (
        '<path d="M3.6 9h16.8"/><path d="M3.6 15h8.4"/><path d="M11.578 3a17 17 0 0 0 0 18"/>'
        '<path d="M12.5 3c1.719 2.755 2.5 5.876 2.5 9"/><path d="M18 14v7m-3 -3l3 3l3 -3"/>'
    ),
    "world-search": GLOBE_OUTLINE + (
        '<path d="M3.6 9h16.8"/><path d="M3.6 15h7.9"/><path d="M11.5 3a17 17 0 0 0 0 18"/>'
        '<path d="M12.5 3a16.984 16.984 0 0 1 2.574 8.62"/>'
        '<path d="M15 18a3 3 0 1 0 6 0a3 3 0 1 0 -6 0"/><path d="M20.2 20.2l1.8 1.8"/>'
    ),
    "world-share": GLOBE_OUTLINE + (
        '<path d="M3.6 9h16.8"/><path d="M3.6 15h9.4"/><path d="M11.5 3a17 17 0 0 0 0 18"/>'
        '<path d="M12.5 3a16.991 16.991 0 0 1 2.529 10.294"/><path d="M16 22l5 -5"/>'
        '<path d="M21 21.5v-4.5h-4.5"/>'
    ),
    # A toolbox, as ArcGIS shows its toolboxes: a box, its lid, the handle
    # and a latch.
    "toolbox": ('<path d="M2 10h20v10h-20z"/><path d="M2 10l2 -3h16l2 3z"/><path d="M9 7v-3h6v3"/>'
                '<path d="M10.5 11.5h3v3h-3z"/>'),
    # Playing backwards (Temporal Controller): Tabler's play, mirrored.
    "player-play-back": '<path d="M17 4v16l-13 -8l13 -8"/>',
    # Drawn after Tabler's glyphs of these names (same grid and style), for
    # the 1.3 icons (text formatting, alignment, line caps and joins...).
    "arrow-bar-to-left": '<path d="M10 12l10 0"/><path d="M10 12l4 4"/><path d="M10 12l4 -4"/><path d="M4 4l0 16"/>',
    "bold": '<path d="M7 5h6a3.5 3.5 0 0 1 0 7h-6z"/><path d="M13 12h1a3.5 3.5 0 0 1 0 7h-7v-7"/>',
    "italic": '<path d="M11 5l6 0"/><path d="M7 19l6 0"/><path d="M14 5l-4 14"/>',
    "underline": '<path d="M7 5v5a5 5 0 0 0 10 0v-5"/><path d="M5 19h14"/>',
    "strikethrough": (
        '<path d="M5 12l14 0"/><path d="M16 6.5a4 2 0 0 0 -4 -1.5h-1a3.5 3.5 0 0 0 0 7h2'
        'a3.5 3.5 0 0 1 0 7h-1.5a4 2 0 0 1 -4 -1.5"/>'
    ),
    "align-left": '<path d="M4 6l16 0"/><path d="M4 12l10 0"/><path d="M4 18l14 0"/>',
    "align-center": '<path d="M4 6l16 0"/><path d="M8 12l8 0"/><path d="M6 18l12 0"/>',
    "align-right": '<path d="M4 6l16 0"/><path d="M10 12l10 0"/><path d="M6 18l14 0"/>',
    "align-justified": '<path d="M4 6l16 0"/><path d="M4 12l16 0"/><path d="M4 18l12 0"/>',
    "indent-decrease": (
        '<path d="M20 6l-7 0"/><path d="M20 12l-9 0"/><path d="M20 18l-7 0"/><path d="M8 8l-4 4l4 4"/>'
    ),
    "square-check": (
        '<path d="M3 5a2 2 0 0 1 2 -2h14a2 2 0 0 1 2 2v14a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2z"/>'
        '<path d="M9 12l2 2l4 -4"/>'
    ),
    "paperclip": (
        '<path d="M15 7l-6.5 6.5a1.5 1.5 0 0 0 3 3l6.5 -6.5a3 3 0 0 0 -6 -6l-6.5 6.5a4.5 4.5 0 0 0 9 9l6.5 -6.5"/>'
    ),
    "corner-down-right": '<path d="M6 6v6a3 3 0 0 0 3 3h10"/><path d="M15 11l4 4l-4 4"/>',
    "link-off": (
        '<path d="M9 15l3 -3m2 -2l1 -1"/><path d="M11 6l.463 -.536a5 5 0 0 1 7.071 7.072l-.534 .464"/>'
        '<path d="M13 18l-.397 .534a5.068 5.068 0 0 1 -7.127 0a4.972 4.972 0 0 1 0 -7.071l.524 -.463"/>'
        '<path d="M3 3l18 18"/>'
    ),
    "equal-not": '<path d="M5 10h14"/><path d="M5 14h14"/><path d="M19 5l-14 14"/>',
    # Line caps and joins (symbol stroke options): a wide stroke's outline
    # ending at, or turning round, the line through its middle.
    "cap-flat": '<path d="M3 8h12v8h-12"/><path d="M3 12h12"/>',
    "cap-square": '<path d="M3 8h16v8h-16"/><path d="M3 12h12"/>',
    "cap-round": '<path d="M3 8h12a4 4 0 0 1 0 8h-12"/><path d="M3 12h12"/>',
    "join-miter": '<path d="M4 21v-17h17"/><path d="M10 21v-11h11"/>',
    "join-bevel": '<path d="M4 21v-12l5 -5h12"/><path d="M10 21v-11h11"/>',
    "join-round": '<path d="M4 21v-11a6 6 0 0 1 6 -6h11"/><path d="M10 21v-11h11"/>',
    # Classification methods (Graduated renderer > Mode): a bell curve over
    # a baseline, the class breaks rising from the baseline to the curve,
    # spaced as each method spaces them.
    "class-equal-interval": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M8 20V12.69"/><path d="M12 20V7"/><path d="M16 20V12.69"/>'
    ),
    "class-equal-count": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M9.5 20V9.33"/><path d="M12 20V7"/><path d="M14.5 20V9.33"/>'
    ),
    "class-fixed-interval": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M6.5 20V15.98"/><path d="M10 20V8.46"/><path d="M14 20V8.46"/><path d="M17.5 20V15.98"/>'
    ),
    "class-logarithmic": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M7 20V14.99"/><path d="M9 20V10.34"/><path d="M13.5 20V7.8"/>'
    ),
    "class-natural-breaks": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M7.5 20V13.9"/><path d="M11 20V7.35"/><path d="M16.5 20V13.9"/>'
    ),
    "class-pretty-breaks": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M8 20V10.69"/><path d="M6.75 10.69h2.5"/><path d="M12 20V5"/><path d="M10.75 5h2.5"/><path d="M16 20V10.69"/><path d="M14.75 10.69h2.5"/>'
    ),
    "class-std-dev": (
        '<path d="M3 20h18"/><path d="M3 19c4.5 0 5.5 -12 9 -12s4.5 12 9 12"/>'
        '<path d="M12 20V4"/><path d="M8.5 20V11.48"/><path d="M15.5 20V11.48"/>'
    ),
    # Tabler's help-circle with a larger question mark: its own one is too
    # small to read inside the circle at toolbar and rail sizes.
    "help-circle": (
        '<path d="M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0"/>'
        '<path d="M9.5 9.5a2.5 2.5 0 1 1 4.42 1.61c-1.2 .55 -1.92 1.1 -1.92 2.1v.4"/>'
        '<path d="M12 16.75v.01"/>'
    ),
    "info-circle": (
        '<path d="M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0"/>'
        '<path d="M11 7.5a1 1 0 1 0 2 0a1 1 0 1 0 -2 0" fill="currentColor"/>'
        '<path d="M10.5 10.5h1.5v6.5h1.5"/>'
    ),
    "sql": (
        '<path d="M10.95 6.4L13.05 6.4A1.05 1.4 0 0 1 14.1 7.8L14.1 16.2A1.05 1.4 0 0 1 13.05 17.6'
        'L10.95 17.6A1.05 1.4 0 0 1 9.9 16.2L9.9 7.8A1.05 1.4 0 0 1 10.95 6.4"/>'
        '<path d="M12.6 17.6L13.6 19.2"/>'
        '<path d="M17.25 6.4L17.25 17.6L21.45 17.6"/>'
        '<path d="M2.55 16.2A1.05 1.4 0 0 0 3.6 17.6L5.7 17.6A1.05 1.4 0 0 0 6.75 16.2L6.75 13.4'
        'A1.05 1.4 0 0 0 5.7 12L3.6 12A1.05 1.4 0 0 1 2.55 10.6L2.55 7.8A1.05 1.4 0 0 1 3.6 6.4'
        'L5.7 6.4A1.05 1.4 0 0 1 6.75 7.8"/>'
    ),
    "sql-raised": (
        '<path d="M10.95 3.4L13.05 3.4A1.05 1.4 0 0 1 14.1 4.8L14.1 13.2A1.05 1.4 0 0 1 13.05 14.6'
        'L10.95 14.6A1.05 1.4 0 0 1 9.9 13.2L9.9 4.8A1.05 1.4 0 0 1 10.95 3.4"/>'
        '<path d="M12.6 14.6L13.6 16.2"/>'
        '<path d="M17.25 3.4L17.25 14.6L21.45 14.6"/>'
        '<path d="M2.55 13.2A1.05 1.4 0 0 0 3.6 14.6L5.7 14.6A1.05 1.4 0 0 0 6.75 13.2L6.75 10.4'
        'A1.05 1.4 0 0 0 5.7 9L3.6 9A1.05 1.4 0 0 1 2.55 7.6L2.55 4.8A1.05 1.4 0 0 1 3.6 3.4'
        'L5.7 3.4A1.05 1.4 0 0 1 6.75 4.8"/>'
    ),
    "shp-raised": (
        '<path d="M2.55 13.2A1.05 1.4 0 0 0 3.6 14.6L5.7 14.6A1.05 1.4 0 0 0 6.75 13.2L6.75 10.4'
        'A1.05 1.4 0 0 0 5.7 9L3.6 9A1.05 1.4 0 0 1 2.55 7.6L2.55 4.8A1.05 1.4 0 0 1 3.6 3.4'
        'L5.7 3.4A1.05 1.4 0 0 1 6.75 4.8"/>'
        '<path d="M9.9 3.4L9.9 14.6M14.1 3.4L14.1 14.6M9.9 9L14.1 9"/>'
        '<path d="M17.25 14.6L17.25 3.4L20.4 3.4A1.05 1.4 0 0 1 21.45 4.8L21.45 7.6'
        'A1.05 1.4 0 0 1 20.4 9L17.25 9"/>'
    ),
    "feather": (
        '<path d="M4 20l2 -2m8 -13v5h5m-13 3v5h5m-5 -5l8 -8"/>'
        '<path d="M19 10c.638 -.636 1 -1.515 1 -2.486a3.515 3.515 0 0 0 -3.517 -3.514'
        'c-.97 0 -1.847 .367 -2.483 1m-3 13l4 -4l4 -4"/>'
    ),
}


# The Layers panel's own drawings: Expand All, two triangles pointing
# apart from a thin centre line, Collapse All towards it (solid blue in
# the Colourful style, COLOR_RECIPES; no arrow shafts, so the triangles
# can be large); List by
# Data Source a file beside a database (Colourful: DETAILED).
CUSTOM_GLYPHS.update({
    # The home page's browser window, in single-colour lines.
    "browser-www": ('<path d="M3 4h18v16h-18z"/><path d="M3 8h18"/><path d="M7 14h10"/>'),

    "tree-expand": ('<path d="M12 1.5l6.5 7h-13z"/><path d="M12 22.5l-6.5 -7h13z"/><path d="M3 12h18"/>'),
    "tree-collapse": ('<path d="M5.5 1.5h13l-6.5 7z"/><path d="M5.5 22.5h13l-6.5 -7z"/><path d="M3 12h18"/>'),
    "layers-source": ('<path d="M4 4h6l3 3v13h-9z"/><path d="M7 11h3"/><path d="M7 14h3"/>'
                      '<path d="M14 9a3 1.5 0 1 0 6 0a3 1.5 0 1 0 -6 0"/><path d="M14 9v9a3 1.5 0 0 0 6 0v-9"/>'
                      '<path d="M14 13.5a3 1.5 0 0 0 6 0"/>'),
})
# QGIS's generic point, line and polygon layer icons (a layer whose
# symbols are listed under it): the same drawings as the point, line and
# polygon tools, but with no colour recipe, so the Colourful style draws
# them in the theme's icon colour, as defaults that never read as the
# layer's own symbol.
for _alias, _source in (("layer-point", "point"), ("layer-line", "line"), ("layer-polygon", "polygon")):
    CUSTOM_GLYPHS[_alias] = _FRAME.sub("", _BODY.search(
        (GLYPHS_DIR / f"{_source}.svg").read_text(encoding="utf-8")).group(1)).strip()
# The point layer: one small circle the size of the line and polygon
# layers' vertices (Tabler's point is twice as large), kept at that size
# in Colourful Pro (PRO_NATIVE), not enlarged to fill the square.
CUSTOM_GLYPHS["layer-point"] = '<path d="M9.5 12a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0"/>'


# Glyphs drawn only for Colourful Pro (PRO_DRAWN): the line drawing used
# by the other styles (Monochrome, the fallback's outlines).
GLYPH_ALIASES = {
    "label-buffer": "border-outer", "label-callout": "message", "label-pinned": "pin", "group-layers": "box-multiple", "group-lines": "list-tree", "puzzle~badged": "puzzle",
    "stack-2-small": "stack-2",
    # The icon audit's GIS drawings (studio_icons PRO_DRAWN).
    "system": "cpu",
    "anno-line": "line", "anno-polygon": "polygon", "anno-marker": "map-pin", "intersection": "x", "clip": "crop", "ring-polygon": "circle-dashed", "inverted-polygon": "square-off", "vector-tiles": "layout-grid", "mesh-edit": "triangles", "layers-symdiff": "layers-difference", "dissolve": "layers-union", "buffer": "border-outer", "select-invert": "arrows-exchange", "reverse-line": "arrows-exchange", "floppies": "device-floppy", "pencils": "pencil", "undo-all": "arrow-back-up", "histogram-cut": "chart-histogram", "scalebar": "ruler", "measure-area": "ruler-2", "snap-middle": "separator-vertical", "snap-end": "arrow-bar-to-right", "elev-line": "mountain", "elev-above": "mountain", "elev-below": "mountain", "hull-convex": "hexagon", "hull-concave": "polygon", "centroids": "circle-dot", "simplify": "ease-in-out-control-points", "tracing": "route", "voronoi": "hexagons", "interpolate": "grain", "temp-layer": "cpu", "parts-join": "arrows-join", "parts-split": "arrows-split", "web-afs": "world-share", "web-ams": "world", "shape-circle-2p": "circle", "shape-circle-3p": "circle", "shape-circle-center": "circle", "shape-circle-2tan": "circle", "shape-circle-3tan": "circle", "shape-ellipse-center-2p": "oval", "shape-ellipse-center-point": "oval", "shape-ellipse-extent": "oval", "shape-ellipse-foci": "oval", "shape-rect-3p-distance": "rectangle", "shape-rect-3p-projected": "rectangle", "shape-rect-center": "rectangle", "shape-rect-extent": "rectangle", "shape-polygon-2p": "hexagon", "shape-polygon-center-corner": "hexagon", "shape-polygon-center-point": "hexagon", "distribute-h-left": "layout-distribute-vertical", "distribute-v-left": "layout-distribute-horizontal", "distribute-h-center": "layout-distribute-vertical", "distribute-v-center": "layout-distribute-horizontal", "distribute-h-right": "layout-distribute-vertical", "distribute-v-right": "layout-distribute-horizontal", "distribute-h-space": "layout-distribute-vertical", "distribute-v-space": "layout-distribute-horizontal", "resize-narrowest": "arrow-autofit-width", "resize-widest": "arrow-autofit-width", "resize-shortest": "arrow-autofit-height", "resize-tallest": "arrow-autofit-height", 
    "db-postgres": "database", "db-oracle": "database", "db-mssql": "database", "db-hana": "database",
    "db-spatialite": "feather", "web-wms": "world", "web-wfs": "world-share", "web-wcs": "world-download", "web-xyz": "pyramid", "web-rest": "world-cog",
    "feat-move": "arrows-move", "feat-rotate": "rotate-clockwise", "feat-scale": "arrows-diagonal",
    "feat-offset": "baseline-density-medium", "feat-chamfer": "border-corner-rounded",
    "feat-trim": "arrow-autofit-width", "feat-split": "slice", "feat-reshape": "vector-bezier-2",
    "feat-parts": "squares",
    "table-column": "table", "table-row": "table",
    "search-next": "arrow-down", "search-prev": "arrow-up", "close-x": "x",
    "annotation": "note", "label-eye": "eye", "label-unplaced": "abc", "text-point": "typography",
    "text-line": "text-direction-ltr", "text-rect": "text-size", "vector-layer": "vector-triangle", "raster-grid": "grid-4x4", "mesh-tin": "triangles",
    "calc-raster": "math", "calc-mesh": "math-function", "calc-field": "calculator",
    "field-text": "letter-case", "field-int": "number-123", "field-real": "decimal", "field-binary": "binary",
    "field-json": "braces", "field-array-text": "brackets", "field-array-int": "brackets",
    "field-array-real": "brackets", "field-date": "calendar", "field-datetime": "calendar-time",
    "field-time": "clock", "field-bool": "toggle-left", "field-geom": "shape",
    # v1.9 exact drawings (studio_pixel) with names of their own.
    "zoom-selected": "zoom-check", "zoom-layer": "zoom-in-area", "zoom-native": "zoom-reset",
    "zoom-last": "arrow-back", "zoom-next": "arrow-forward", "pan-selected": "focus-centered",
    "label-move": "arrows-move", "label-rotate": "rotate", "label-props": "adjustments",
    "label-placement": "map-pin", "label-mask": "mask", "transparency": "droplet-half", "table-join": "link",
    "table-relations": "affiliate", "gamma": "sun-high", "hillshade": "sun", "selection-top": "arrow-bar-to-up",
    "decorations": "frame", "reselect": "history", "georef-run": "map-pins", "line-to-polygon": "polygon",
    "polygon-to-line": "line", "ring-filled": "circle-dashed", "ring-exterior": "circle",
    "ring-interior": "circle-dashed", "ring-all": "circles", "chevron-next": "chevron-right",
}


@functools.lru_cache(maxsize=None)
def _glyph_body(name):
    if name.startswith(COLOR_PREFIX):
        return COLOR_GLYPHS[name[len(COLOR_PREFIX):]]
    name = GLYPH_ALIASES.get(name, name)
    if name in CUSTOM_GLYPHS:
        return CUSTOM_GLYPHS[name]
    svg = (GLYPHS_DIR / f"{name}.svg").read_text(encoding="utf-8")
    return _FRAME.sub("", _BODY.search(svg).group(1)).strip()


def render_icon(spec, colors, scale=SCALE):
    """Compose one icon. ``colors`` provides icon, accent and danger (used
    for remove badges); ``scale`` enlarges unbadged glyphs."""
    glyph, _, badge = spec.partition("+")
    body = _glyph_body(glyph).replace("currentColor", colors["icon"])
    if badge:
        # Shrink the glyph towards the top-left to leave room for the badge.
        scale, transform = BADGED_SCALE, f"translate(0.2 0.2) scale({BADGED_SCALE})"
    else:
        # Never enlarged so far that a line would be cut off at the edge.
        reach = _glyph_reach(glyph)
        if reach > 0:
            scale = min(scale, (12 - STROKE / 2) / reach)
        offset = round(12 * (1 - scale), 3)
        transform = f"translate({offset} {offset}) scale({scale})"
    # The stroke is scaled with the glyph: compensate so every icon ends up
    # with the same visible line weight.
    stroke = round(STROKE / scale, 3)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" stroke-linecap="round" '
        'stroke-linejoin="round">',
    ]
    mask = ""
    if badge:
        parts.append(
            '<defs><mask id="b" maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24">'
            '<rect width="24" height="24" fill="#fff"/>'
            f'<circle cx="{BADGE_CENTER}" cy="{BADGE_CENTER}" r="{BADGE_RADIUS + BADGE_GAP}" fill="#000"/>'
            '</mask></defs>'
        )
        mask = ' mask="url(#b)"'
    parts.append(
        f'<g{mask}><g transform="{transform}" stroke="{colors["icon"]}" '
        f'stroke-width="{stroke}">{body}</g></g>'
    )
    if badge in BADGE_MARKS:
        parts.append(
            f'<path d="{_mark_path(BADGE_MARKS[badge], BADGE_CENTER, MARK_ARM)}" '
            f'stroke="{colors["icon"]}" stroke-width="{STROKE}"/>'
        )
    elif badge:
        fill = colors["danger"] if badge == "x" else colors["accent"]
        parts.append(
            f'<circle cx="{BADGE_CENTER}" cy="{BADGE_CENTER}" r="{BADGE_RADIUS}" fill="{fill}"/>'
        )
    parts.append("</svg>")
    return "".join(parts)


# ---- Pixel-snapped rendering (pre-rendered PNGs) ---------------------------

def stroke_px(size):
    """Line width in whole device pixels for an icon of `size` px: 1 px up
    to 25 px, 2 px from 28 to 40 px, 3 px at 48 px. That keeps the line
    about as thick on paper on every screen: 1 px on a ~95 PPI desktop
    monitor (0.27 mm) is close to 2 px on a laptop at 150 percent
    (0.32 mm), while 2 px there (0.53 mm) looked heavy and crowded
    detailed glyphs."""
    return max(1, math.floor(STROKE * size / 24 + 0.25))


def screen_stroke_px(ratio):
    """Line width in device pixels of every icon on a screen at `ratio`:
    that of a 24 px toolbar icon there (1 px at 100 percent, 2 px at
    125-175, 3 px at 200), whatever the icon's size, so menus, panels,
    toolbars and dialog page lists all share one line weight."""
    return stroke_px(round(24 * ratio))


def _parse(d):
    """Path data as absolute segments: ("M"|"L", x, y),
    ("C", x1, y1, x2, y2, x, y), ("A", rx, ry, rot, large, sweep, x, y)
    and ("Z",). Covers the commands Tabler uses (M L H V C S A Z)."""
    tokens = _TOKEN.findall(d)
    segments = []
    x = y = start_x = start_y = 0.0
    control = None  # second control point of the previous C/S, for S
    command = None
    i = 0
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
            if command in "Zz":
                segments.append(("Z",))
                x, y = start_x, start_y
                control = None
                continue
        kind = command.upper()
        count = _ARGS[kind]
        args = [float(v) for v in tokens[i:i + count]]
        if len(args) < count:
            raise ValueError(f"bad path data: {d}")
        i += count
        dx, dy = (x, y) if command.islower() else (0.0, 0.0)
        if kind == "M":
            x, y = args[0] + dx, args[1] + dy
            start_x, start_y = x, y
            segments.append(("M", x, y))
            # Further pairs after a moveto are linetos.
            command = "l" if command.islower() else "L"
            control = None
        elif kind in "LHV":
            if kind == "L":
                x, y = args[0] + dx, args[1] + dy
            elif kind == "H":
                x = args[0] + dx
            else:
                y = args[0] + dy
            segments.append(("L", x, y))
            control = None
        elif kind in "CS":
            if kind == "C":
                x1, y1 = args[0] + dx, args[1] + dy
                rest = args[2:]
            else:
                x1, y1 = (2 * x - control[0], 2 * y - control[1]) if control else (x, y)
                rest = args
            x2, y2 = rest[0] + dx, rest[1] + dy
            x, y = rest[2] + dx, rest[3] + dy
            segments.append(("C", x1, y1, x2, y2, x, y))
            control = (x2, y2)
        else:
            x, y = args[5] + dx, args[6] + dy
            segments.append(("A", *args[:5], x, y))
            control = None
    return segments


@functools.lru_cache(maxsize=None)
def _glyph_paths(name):
    """(segments, extra attributes) of every path of a glyph."""
    return tuple((tuple(_parse(d)), attrs) for d, attrs in _PATH.findall(_glyph_body(name)))


def _num(value):
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _subpaths(segments):
    """A path's subpaths, each with whether it is closed (ends with Z or
    where it starts): only closed ones are filled unless a material says
    "!"."""
    out = []
    current = []
    for segment in segments + (("M", None, None),):
        if segment[0] == "M" and current:
            start, last = current[0], current[-1]
            closed = last[0] == "Z" or (
                last[0] != "M" and abs(last[-2] - start[1]) < 0.01 and abs(last[-1] - start[2]) < 0.01)
            if len(current) > 1:
                out.append((tuple(current), closed))
            current = []
        if segment[1:2] != (None,):
            current.append(segment)
    return out


def _plain_path(segments):
    """Path data of absolute segments, unchanged (render_icon_color)."""
    return "".join(segment[0] + " ".join(_num(v) for v in segment[1:]) for segment in segments)


def _arc_kind(rx, ry, dx, dy):
    """How an arc may follow its snapped ends: "quarter" (a rounded corner,
    its ends one radius apart on each axis), "half" (half a circle, its
    ends a diameter apart) or "other" (any other part of a circle)."""
    dx, dy = abs(dx), abs(dy)
    if abs(dx - rx) <= 0.15 * rx and abs(dy - ry) <= 0.15 * ry:
        return "quarter"
    if abs(math.hypot(dx, dy) - 2 * rx) <= 0.1 * rx:
        return "half"
    return "other"


def _snapped_path(segments, place, snap, unit):
    """Path data in device pixels: endpoints moved onto the pixel grid,
    curve controls moved with their endpoint. Arcs keep their shape:
    a rounded corner stretches per axis with its snapped ends (so it still
    meets its straight edges), half a circle scales evenly with them (so a
    circle stays round), and any other arc is moved as a whole with its
    start point. Stretching those by their ends would distort them: the
    330 degree arc of "history" has ends 0.5 units apart, and stretching it
    by how much snapping changed that gap collapsed or doubled the circle."""
    out = []
    here = here_snapped = start = start_snapped = (0.0, 0.0)
    for segment in segments:
        kind = segment[0]
        if kind == "Z":
            out.append("Z")
            here, here_snapped = start, start_snapped
            continue
        end = place(segment[-2], segment[-1])
        end_snapped = (snap(end[0]), snap(end[1]))
        if kind == "M":
            out.append(f"M{_num(end_snapped[0])} {_num(end_snapped[1])}")
            start, start_snapped = end, end_snapped
        elif kind == "L":
            dx, dy = end[0] - here[0], end[1] - here[1]
            if end_snapped == here_snapped and math.hypot(dx, dy) >= 0.5:
                # A short tick (a sun ray) snapped onto its own start would
                # vanish: keep it one pixel long, in its main direction.
                step = (math.copysign(1, dx), 0) if abs(dx) >= abs(dy) else (0, math.copysign(1, dy))
                if abs(dx) > 1e-6 and abs(dy) > 1e-6 and 0.5 < abs(dx / dy) < 2:
                    step = (math.copysign(1, dx), math.copysign(1, dy))
                end_snapped = (here_snapped[0] + step[0], here_snapped[1] + step[1])
            out.append(f"L{_num(end_snapped[0])} {_num(end_snapped[1])}")
        elif kind == "C":
            c1, c2 = place(segment[1], segment[2]), place(segment[3], segment[4])
            c1 = (c1[0] + here_snapped[0] - here[0], c1[1] + here_snapped[1] - here[1])
            c2 = (c2[0] + end_snapped[0] - end[0], c2[1] + end_snapped[1] - end[1])
            out.append("C" + " ".join(_num(v) for v in (*c1, *c2, *end_snapped)))
        else:
            rx, ry, rotation, large, sweep = segment[1:6]
            dx, dy = end[0] - here[0], end[1] - here[1]
            sdx, sdy = end_snapped[0] - here_snapped[0], end_snapped[1] - here_snapped[1]
            arc = _arc_kind(rx * unit, ry * unit, dx, dy)
            if arc == "quarter":
                fx = sdx / dx if abs(dx) > 1e-6 else 1.0
                fy = sdy / dy if abs(dy) > 1e-6 else 1.0
            elif arc == "half":
                fx = fy = math.hypot(sdx, sdy) / math.hypot(dx, dy)
            else:
                fx = fy = 1.0
                end_snapped = (here_snapped[0] + dx, here_snapped[1] + dy)
            if fx > 0 and fy > 0:
                out.append("A" + " ".join(_num(v) for v in (
                    rx * unit * fx, ry * unit * fy, rotation, large, sweep, *end_snapped,
                )))
            else:
                # A tiny corner collapsed onto one pixel: a dot or nothing.
                out.append(f"L{_num(end_snapped[0])} {_num(end_snapped[1])}")
        here, here_snapped = end, end_snapped
    return "".join(out)


def _arc_points(x1, y1, rx, ry, large, sweep, x2, y2, steps=24):
    """Points along an SVG arc (rotation 0), for measuring a glyph."""
    hx, hy = (x1 - x2) / 2, (y1 - y2) / 2
    if (hx == 0 and hy == 0) or rx == 0 or ry == 0:
        return [(x2, y2)]
    grow = hx * hx / (rx * rx) + hy * hy / (ry * ry)
    if grow > 1:
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    num = rx * rx * ry * ry - rx * rx * hy * hy - ry * ry * hx * hx
    den = rx * rx * hy * hy + ry * ry * hx * hx
    coef = math.sqrt(max(0.0, num / den)) * (-1 if large == sweep else 1)
    cx = coef * rx * hy / ry + (x1 + x2) / 2
    cy = -coef * ry * hx / rx + (y1 + y2) / 2
    a1 = math.atan2((y1 - cy) / ry, (x1 - cx) / rx)
    a2 = math.atan2((y2 - cy) / ry, (x2 - cx) / rx)
    span = a2 - a1
    if sweep and span < 0:
        span += 2 * math.pi
    elif not sweep and span > 0:
        span -= 2 * math.pi
    return [(cx + rx * math.cos(a1 + span * i / steps), cy + ry * math.sin(a1 + span * i / steps))
            for i in range(steps + 1)]


@functools.lru_cache(maxsize=None)
def _glyph_reach(name):
    """How far a glyph's lines reach from the centre (12, 12), in units."""
    return _paths_reach(_glyph_paths(name))


def _paths_reach(paths):
    """How far the lines of (segments, attributes) paths reach from the
    centre (12, 12), in units."""
    reach = 0.0
    for segments, _ in paths:
        here = start = (12.0, 12.0)
        for segment in segments:
            if segment[0] == "Z":
                here = start
                continue
            if segment[0] == "A":
                points = _arc_points(*here, segment[1], segment[2], *segment[4:8])
            elif segment[0] == "C":
                points = [segment[1:3], segment[3:5], segment[5:7]]
            else:
                points = [segment[1:3]]
            for x, y in points:
                reach = max(reach, abs(x - 12), abs(y - 12))
            here = (segment[-2], segment[-1])
            if segment[0] == "M":
                start = here
    return reach


def _snap_circle(center, radius):
    """A dot's centre and radius with its bounding box on whole pixels."""
    diameter = max(2, round(2 * radius))
    offset = 0.0 if diameter % 2 == 0 else 0.5
    return math.floor(center - offset + 0.5) + offset, diameter / 2


def render_icon_px(spec, colors, size, scale=SCALE, width=None):
    """Compose one icon for exactly `size` device pixels, with its lines on
    the pixel grid (see the module docstring), `width` device pixels wide
    (by default the width for its size, see stroke_px). Same design as
    render_icon: same glyph enlargement and badge, in whole pixels."""
    glyph, _, badge = spec.partition("+")
    px = size / 24
    width = stroke_px(size) if width is None else width
    if badge:
        badged = BADGED_SCALE_SMALL if size <= 20 else BADGED_SCALE
        unit = badged * px

        def place(x, y):
            return (0.2 + badged * x) * px, (0.2 + badged * y) * px
    else:
        # Enlarged, but never so far that a line (with its round cap)
        # would be cut off at the icon's edge.
        reach = _glyph_reach(glyph)
        unit = scale * px
        if reach > 0:
            unit = min(unit, (size / 2 - width / 2) / reach)
        middle = size / 2

        def place(x, y):
            return middle + (x - 12) * unit, middle + (y - 12) * unit
    # Odd widths are centred on pixel centres, even ones on pixel edges;
    # lines stay a half width inside the icon.
    offset = 0.5 if width % 2 else 0.0
    low, high = width / 2, size - width / 2

    def snap(value):
        return min(max(math.floor(value - offset + 0.5) + offset, low), high)

    icon = colors["icon"]
    paths = "".join(
        f'<path d="{_snapped_path(segments, place, snap, unit)}"'
        f'{attrs.replace("currentColor", icon)}/>'
        for segments, attrs in _glyph_paths(glyph)
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}" fill="none" stroke-linecap="round" '
        'stroke-linejoin="round">',
    ]
    mask = ""
    if badge:
        center, radius = _snap_circle(BADGE_CENTER * px, BADGE_RADIUS * px)
        gap = max(1, round(BADGE_GAP * px))
        parts.append(
            f'<defs><mask id="b" maskUnits="userSpaceOnUse" x="0" y="0" width="{size}" height="{size}">'
            f'<rect width="{size}" height="{size}" fill="#fff"/>'
            f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(radius + gap)}" fill="#000"/>'
            '</mask></defs>'
        )
        mask = ' mask="url(#b)"'
    # Lines stay centred on the pixel grid for `width`; STROKE_EXTRA widens
    # them by a fraction of a pixel, a faint edge either side of the solid
    # core, for a touch more weight without blurring the line.
    drawn = _num(width + STROKE_EXTRA)
    parts.append(f'<g{mask} stroke="{icon}" stroke-width="{drawn}">{paths}</g>')
    if badge in BADGE_MARKS:
        # On the same pixel grid as the glyph's lines, with square ends so
        # straight marks end on whole pixels.
        mark = BADGE_MARKS[badge]
        middle = snap(BADGE_CENTER * px)
        arm = max(2, round(MARK_ARM * px))
        cap = "round" if mark in ("check", "x") else "square"
        parts.append(
            f'<path d="{_mark_path(mark, middle, arm)}" stroke="{icon}" stroke-width="{drawn}" '
            f'stroke-linecap="{cap}"/>'
        )
    elif badge:
        fill = colors["danger"] if badge == "x" else colors["accent"]
        parts.append(f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(radius)}" fill="{fill}"/>')
    parts.append("</svg>")
    return "".join(parts)


# ---- Colourful rendering ----------------------------------------------------

# Materials of each part (path) of a glyph, in path order (see Colourful
# icons above); the last one repeats for any further parts. Glyphs not
# listed are drawn in ink.
COLOR_RECIPES = {
    # Files and folders: white paper, a yellow folder.
    "folder": ("folder!",), "folder-open": ("folder!",),
    "file": ("paper/", "paper!"), "files": ("paper/", "paper!", "paper!"),
    "file-export": ("paper/", "paper!"), "file-import": ("paper/", "paper!"),
    "file-code": ("paper/", "paper!", "blueS/"), "file-pencil": ("paper/", "paper!", "orangeS/"),
    "file-settings": ("grayS/",) * 7 + ("paper/", "paper!"), "file-database": ("paper/", "paper!", "blue!"),
    "file-symlink": ("paper/", "paper!", "blueS/"), "file-zip": ("paper/", "paper!", "brownS/"),
    "file-x": ("paper/", "paper!", "redS/"), "file-type-pdf": ("paper/", "paper!", "redS/"),
    "file-type-csv": ("paper/", "paper!", "greenS/"), "file-type-svg": ("paper/", "paper!", "orangeS/"),
    "template": ("blue", "green", "ink"),
    "report": ("paper!", "ink", "ink", "gray!", "glass", "ink", "ink"),
    "device-floppy": ("blueS!", "grayS", "gray!"),
    # Magnifiers: light blue glass in an ink frame.
    "search": ("glass", "ink"), "zoom-in": ("glass", "green/", "green/", "ink"),
    "zoom-out": ("glass", "red/", "ink"), "zoom-check": ("glass", "ink", "dark/"),
    "zoom-pan": ("glass", "ink", "tealS/"), "zoom-scan": ("glass", "ink", "grayS/"),
    "zoom-in-area": ("dark/", "dark/", "glass", "ink", "grayS/"), "zoom-reset": ("ink", "ink", "tealS/"),
    "map-pin-search": ("redS/", "redS/", "glass", "ink"),
    "world-search": ("blue!", "blueS/", "blueS/", "blueS/", "blueS/", "glass", "ink"),
    # Data: databases, tables, layers, maps, the world.
    "database": ("blue", "blue!", "blue!"),
    "database-cog": ("blue/", "blue!", "blue/", "blue!", "grayS", "grayS/"),
    "database-plus": ("blue/", "blue!", "blue/", "blue!", "greenS/"),
    "database-export": ("blue/", "blue!", "blue/", "blue!", "greenS/"),
    "database-import": ("blue/", "blue!", "blue!", "greenS/"),
    "table": ("paper", "blueS/"), "table-options": ("paper", "blueS/"),
    "stack-2": ("yellowS", "greenS/", "blueS/"), "stack-3": ("yellowS", "greenS/", "blueS/", "tealS/"),
    "map": ("green!", "greenS/"), "map-2": ("green!", "greenS/", "greenS/", "redS", "white/"),
    "world": ("blue", "blueS/"), "world-www": ("blue!", "blueS/", "blueS/", "blue!", "blueS/", "blueS/", "ink"),
    "world-cog": ("blue!", "blueS/"), "world-download": ("blue!", "blueS/"), "world-share": ("blue!", "blueS/"),
    "world-latitude": ("blue", "blueS/"), "sphere": ("blueS/", "blue"), "cube": ("blue!", "blueS/"),
    "package": ("brown", "brownS/"), "box": ("blue", "blueS/"), "packages": ("gray", "grayS/"),
    "cloud": ("glass!",), "cloud-download": ("glass!", "greenS/"),
    "cloud-upload": ("glass!", "blueS/"),
    "network": ("blue", "blueS/", "blueS/", "blueS/", "ink", "ink", "greenS", "ink"),
    "link": ("blueS/",), "link-off": ("blueS/", "blueS/", "blueS/", "red/"),
    # Raster and nature: photos, terrain, sun, plants, water.
    "photo": ("yellowS/", "glass", "greenS!", "greenS!"),
    "photo-down": ("yellowS/", "glass!", "greenS!", "greenS!", "blueS/"),
    "mountain": ("green!", "greenS/"), "sun": ("yellowS", "orangeS/"), "sun-high": ("yellowS", "orangeS/"),
    "plant": ("brownS!", "greenS!", "greenS!", "greenS/"), "droplet": ("blueS",), "droplet-half": ("blueS",),
    "flame": ("orangeS",), "pyramid": ("yellow!", "orangeS/"),
    # Editing: pencils, erasers, scissors, rulers, magnets, shapes.
    "pencil": ("yellowS!", "ink"), "pencil-bolt": ("yellowS!", "ink", "orangeS"),
    "pencil-cog": ("yellowS!", "ink", "grayS"), "pencil-cancel": ("yellowS!", "ink", "redS/"),
    "eraser": ("pinkS!", "ink"), "highlight": ("yellowS!", "ink", "ink", "yellowS!"),
    "cut": ("redS", "redS", "grayS/", "grayS/"),
    "copy": ("paper", "paper!"), "clipboard": ("woodS!", "gray!"),
    "ruler": ("gray!", "ink"), "ruler-2": ("gray!", "ink"),
    "ruler-3": ("gray!", "ink"), "ruler-measure": ("gray!", "ink"),
    "magnet": ("redS!", "white/", "white/"),
    "polygon": ("greenS", "greenS", "greenS", "greenS", "greenS/"), "point": ("redS",),
    "line": ("blueS", "blueS", "ink"),
    # Analysis: tools, charts, maths, code, Python.
    "tool": ("grayS!",), "bolt": ("yellowS",), "puzzle": ("greenS",),
    "toolbox": ("toolredS", "toolredS", "grayS/", "paper"),
    "calculator": ("gray!", "paper!", "ink"),
    "chart-bar": ("tealS", "orangeS", "blueS", "ink"), "chart-pie": ("blueS", "orangeS"),
    "chart-dots": ("ink", "redS", "blueS", "greenS", "ink"),
    
    "terminal-2": ("greenS/", "greenS/", "grayS"), "code": ("blueS/", "blueS/", "grayS/"),
    "filter": ("grayS",), "filter-code": ("grayS", "blueS/"),
    "tree-expand": ("blueS", "blueS", "grayS/"),
    "tree-collapse": ("blueS", "blueS", "grayS/"),
    # Viewing: eyes, pins, bookmarks, clocks, calendars, pointers.
    "eye": ("blueS", "paper!"), "eye-off": ("blueS/", "ink", "redS/"),
    "eye-check": ("blueS", "paper!", "greenS/"), "eye-minus": ("blueS", "paper!", "redS/"),
    "map-pin": ("paper", "redS!"), "map-pins": ("redS!", "white/", "blueS!", "white/"),
    "bookmark": ("redS",), "bookmarks": ("redS", "redS/"),
    "clock": ("paper", "ink"), "clock-play": ("paper", "ink", "greenS"),
    "calendar": ("paper!", "ink", "ink", "redS/", "ink"),
    "calendar-time": ("paper!", "glass", "ink", "ink", "redS/", "ink"),
    "pointer": ("paper",), "hand-stop": ("ink",), "compass": ("redS!", "paper", "ink"),
    "gps": ("paper", "blueS!"), "route": ("greenS", "redS", "blueS/"),
    "player-play": ("greenS",), "player-pause": ("blueS",), "player-stop": ("redS",),
    "player-record": ("redS",), "movie": ("gray!", "ink"),
    # Style, labels and layouts.
    "palette": ("paper!", "redS", "blueS", "greenS"),
    "color-swatch": ("blueS!", "yellowS!", "redS!", "white/"), "paint": ("orangeS", "grayS/", "grayS"),
    "label": ("gray",), "notes": ("paper!", "grayS/"),
    "message": ("ink", "ink", "blue!"), "message-dots": ("ink", "ink", "ink", "blue!"),
    "printer": ("gray!", "paper!", "paper!"),
    "layout": ("blue", "green", "yellow"), "layout-board": ("paper", "ink"),
    "star": ("yellowS",), "heart": ("redS",), "sparkles": ("yellowS",),
    "book": ("blue!", "blue!", "blueS/"),
    # Signs: information, help, warnings, ok, delete.
    "info-circle": ("blueS", "white", "white/"), "info-square-rounded": ("white/", "white/", "blueS"),
    "help-circle": ("blueS", "white/", "white/"), "alert-triangle": ("dark/", "yellowS", "dark/"),
    "circle-check": ("greenS", "white/"), "shield-check": ("blue", "greenS/"),
    "square-check": ("paper", "greenS/"),
    # Close, clear and cancel: the theme's icon colour, which reads on any
    # bar or tab (a red line was barely seen on dark message bars).
    "x": ("ink",), "plus": ("green/",), "minus": ("red/",),
    "trash": ("grayS/", "grayS/", "grayS/", "gray!", "grayS/"),
    "bug": ("greenS", "greenS", "ink"), "logout": ("gray!", "redS/", "redS/"),
    # Places, people and things.
    "home": ("redS/", "paper!", "grayS!"), "user": ("gray", "blueS!"),
    "users": ("gray", "blueS!", "gray/", "blue!"), "settings": ("grayS", "paper"),
    "lock": ("grayS", "dark/", "grayS/"), "lock-open": ("grayS", "dark/", "grayS/"),
    "keyboard": ("gray", "dark/"), "app-window": ("paper", "redS/", "yellowS/"),
    "list-details": ("ink", "ink", "ink", "ink", "blue", "green"),
    # Renderers and labelling (Layer Styling, Layer Properties).
    "square-rounded": ("blue",), "category": ("redS", "blueS", "greenS", "yellowS"),
    "chart-bar-popular": ("yellowS", "orangeS", "redS", "ink"),
    "list-tree": ("ink", "ink", "ink", "blueS/", "greenS/", "redS/"),
    "square-off": ("ink", "redS/"), "circle-off": ("ink", "redS/"),
    "arrows-join": ("greenS/", "blueS/", "ink"), "circles": ("blueS", "redS", "greenS"),
    "circles-relation": ("blueS/", "greenS/"),
    "vector-spline": ("ink", "ink", "blueS/"), "corner-down-right": ("blueS/",),
    "typography": ("ink", "ink", "blueS/", "blueS/", "blueS/"),
    "text-size": ("blueS/", "blueS/", "blueS/", "ink"),
    "border-outer": ("glass", "ink"), "shadow": ("gray", "ink"), "mask": ("paper", "blue"),
    "background": ("yellow", "ink"), "adjustments-horizontal": ("blueS", "ink", "ink") * 3,
    # Objects and data drawn in lines until 1.4.
    "book-2": ("blue!", "ink", "ink"), "box-multiple": ("blue!", "blue!"), "note": ("ink", "yellow!"),
    "chart-area-line": ("green!", "blueS/"), "color-filter": ("redS/", "greenS/", "blue"),
    "layers-union": ("blue!",), "layers-intersect": ("blue", "glass"), "layers-subtract": ("blue", "ink"),
    "layers-difference": ("blue!", "ink"), "hexagons": ("green",), "squares": ("blue", "glass!"),
    "triangles": ("green", "greenS"), "triangle-square-circle": ("yellowS", "greenS", "blueS"),
    "circle": ("blue",), "square": ("blue",), "triangle": ("blue",), "oval": ("blue",),
    "rectangle": ("blue",), "hexagon": ("blue",),
    "dice": ("paper", "ink"), "cpu": ("gray", "blueS", "ink"), "stopwatch": ("paper", "ink"),
    "message-report": ("yellow!", "dark/", "dark/"), "lifebuoy": ("paper", "redS", "white/"),
    "navigation-north": ("redS!", "ink"), "target": ("redS", "paper", "redS"),
    "current-location": ("blueS", "ink"), "focus-2": ("redS", "ink"),
    "player-play-back": ("greenS",), "player-skip-back": ("blueS", "ink"), "player-skip-forward": ("blueS", "ink"),
    "player-track-next": ("blueS",), "player-track-prev": ("blueS",),
}

# The Colourful drawings of the objects seen most, in the manner of QGIS's
# own icons and professional sets: square corners, straight edges and small
# real parts (a floppy's shutter and label, a document's lines of text, a
# table's header row), on the same 24-unit grid. (body, materials), the
# materials replacing the line drawing's recipe; Monochrome keeps the line
# drawings. Parts lie back to front: a sheet behind another is drawn only
# where it shows, as every fill is drawn under every line.
# Nodes and dots: vertex tools show red vertices on a blue curve, as QGIS
# marks vertices; model diagrams show a yellow input, blue algorithms and
# green outputs, as in the model designer; selection tools a yellow knot.
COLOR_RECIPES.update({
    "ease-in-out-control-points": ("redS", "ink", "redS", "ink", "ink", "ink", "blueS/"),
    "vector-bezier-2": ("redS", "redS", "ink", "ink", "redS", "redS", "blueS/"),
    "vector": ("redS",) * 4 + ("ink",),
    "vector-triangle": ("redS",) * 3 + ("ink",),
    "shape": ("redS",) * 4 + ("ink",),
    "shape-2": ("redS",) * 4 + ("ink",),
    "transform": ("blueS", "ink", "ink", "greenS"),
    "rotate-dot": ("ink", "redS"),
    "circle-dot": ("redS", "ink"),
    "focus-centered": ("redS", "ink"),
    "hierarchy-2": ("yellowS", "blueS", "greenS", "ink"),
    "hierarchy-3": ("yellowS", "blueS", "greenS", "greenS", "greenS", "blueS", "ink"),
    "sitemap": ("blueS", "greenS", "yellowS", "ink"),
    "affiliate": ("ink", "ink", "blueS", "blueS", "blueS", "yellowS"),
    "share": ("blueS", "greenS", "greenS", "ink"),
    "lasso": ("ink", "yellowS", "ink"),
    "lasso-polygon": ("ink", "yellowS", "ink"),
    "grid-dots": ("blueS",),
    "grain": ("blueS",),
    "layout-grid": ("blue",),
    "layout-dashboard": ("blue",),
    "toggle-left": ("paper", "grayS"),
    # Split Features: a grey blade; Split Parts like Merge Features.
    "slice": ("grayS!",),
    "arrows-split": ("greenS/", "blueS/", "ink"),
})
# Tools that were drawn only in the theme's colour get flat accents of
# their own (interface glyphs: arrows, chevrons, alignment, text styles,
# keep the theme's colour): blue for refresh, history, expressions and
# movement, yellow for selections, coloured data in charts.
COLOR_RECIPES.update({
    "refresh": ("blueS/", "greenS/"),
    "history": ("ink", "blueS/"),
    "math-function": ("blueS/", "blueS/", "orangeS/", "orangeS/"),
    "sum": ("blueS/",),
    "variable": ("blueS/", "orangeS/"),
    "brackets": ("blueS/", "blueS/"),
    "deselect": ("yellowS/", "yellowS/") + ("ink",) * 14 + ("redS/",),
    "select-all": ("yellow",) + ("ink",) * 16,
    "forms": ("blueS/", "blueS/", "paper!", "paper!", "ink", "ink"),
    "chart-histogram": ("ink", "blueS/", "blueS/", "blueS/", "blueS/", "orangeS/"),
    "chart-scatter": ("ink", "blueS/", "redS/", "greenS/", "orangeS/", "purpleS/"),
    "buildings": ("gray!", "ink", "ink") + ("blueS/",) * 8,  # the low building is open: outline only
    "arrows-move": ("blueS/",),
    "html": ("orangeS/",),
    "pin": ("redS!", "ink", "redS/"),
    "pinned": ("redS!", "ink", "redS/"),
    "crop": ("blueS/", "ink"),
    "adjustments": ("blueS", "ink", "ink", "blueS", "ink", "ink", "blueS", "ink", "ink"),
    "sql": ("blueS/",),
    "radar": ("greenS/", "greenS/", "greenS/"),
    "list-check": ("greenS/", "greenS/", "greenS/", "ink", "ink", "ink"),
    "repeat": ("blueS/", "blueS/"),
})
# 1.6 refinements: Refresh in one blue; the open middle hexagon filled
# (outlines alone vanished on dark themes); dots in one medium tone with no
# deep edge; a light blade for Split Features and a light puzzle piece
# (solid grey and green blobs before); an open lock in gold like the closed
# one.
COLOR_RECIPES.update({
    "refresh": ("blueS/", "blueS/"),
    "hexagons": ("green!",),
    "grain": ("blueS~",), "grid-dots": ("blueS~",),
    "slice": ("gray!",),
    "puzzle": ("leaf",),
    "lock-open": ("goldS", "dark/", "grayS/"),
})
# The Zoom In magnifier: flat light glass, a solid handle at 45 degrees.
LENS = '<path d="M3 10a7 7 0 1 0 14 0a7 7 0 1 0 -14 0"/>'
HANDLE = '<path d="M14.53 16.08L20.18 21.74L21.74 20.18L16.08 14.53z"/>'
# Page letters twice the line from this size (v1.7: never, every line 1 px).
HEAVY_FROM = 10 ** 6

_COLOR_DRAWINGS = {
    # Packages: three solid boxes, each with a light top and two shaded
    # sides, in the package's wood (wire boxes read like a failed 3D effect).
    "packages": ('<path d="M12 2l5 2.5l-5 2.5l-5 -2.5z"/><path d="M7 4.5v5l5 2.5v-5z"/><path d="M17 4.5v5l-5 2.5v-5z"/><path d="M7 11.5l5 2.5l-5 2.5l-5 -2.5z"/><path d="M2 14.0v5l5 2.5v-5z"/><path d="M12 14.0v5l-5 2.5v-5z"/><path d="M17 11.5l5 2.5l-5 2.5l-5 -2.5z"/><path d="M12 14.0v5l5 2.5v-5z"/><path d="M22 14.0v5l-5 2.5v-5z"/>',
                 ("woodlightS", "wood", "woodS") * 3),
    # Magnet: a red horseshoe with white pole tips (thin white lines were
    # not seen).
    "magnet": ('<path d="M4 13v-9h5v9a3 3 0 0 0 6 0v-9h5v9a8 8 0 0 1 -16 0z"/>'
               '<path d="M4 4h5v4h-5z"/><path d="M15 4h5v4h-5z"/>', ("redS", "white", "white")),
    # A window with two solid buttons in its title bar (dots were not seen).
    "app-window": ('<path d="M3 5h18v14h-18z"/><path d="M5.5 7h2v2h-2z"/><path d="M9 7h2v2h-2z"/>',
                   ("paper", "redS", "yellowS")),
    # Save: a floppy with a metal shutter and its slot, a label with lines.
    "device-floppy": ('<path d="M4 3h13l4 4v14h-17z"/><path d="M8 3h8v6h-8z"/><path d="M13 4.5v3"/>'
                      '<path d="M7 13h10v8h-10z"/><path d="M9 16h6M9 18.5h6"/>',
                      ("blueS", "gray", "grayS/", "paper", "ink")),
    # Save As: a document with an arrow out.
    "file-export": ('<path d="M4 2h10l4 4v16h-14z"/><path d="M14 2v4h4z"/><path d="M7 10h7M7 13h5"/>'
                    '<path d="M11 17h10M18 14l3 3l-3 3"/>', ("paper", "gray", "ink", "blueS/")),
    # Folders: a back with its tab and a front; open, the front tilted.
    "folder": ('<path d="M2 4h7l2 2h11v14h-20z"/><path d="M2 9h20v11h-20z"/>', ("folder", "folder")),
    "folder-open": ('<path d="M2 20v-16h7l2 2h9v4h-14.5z"/><path d="M2 20l3.5 -10h17.5l-3.5 10z"/>',
                    ("yellow", "folder")),
    # Documents: a folded corner and lines of text.
    "file": ('<path d="M5 2h10l5 5v15h-15z"/><path d="M15 2v5h5z"/><path d="M8 11h9M8 14h9M8 17h6"/>',
             ("paper", "gray", "ink")),
    "files": ('<path d="M8 6v-4h9l4 4v12h-5v-8l-4 -4z"/><path d="M3 6h9l4 4v12h-13z"/><path d="M12 6v4h4z"/>'
              '<path d="M6 14h7M6 17h7"/>', ("paper", "paper", "gray", "ink")),
    "copy": ('<path d="M8 8v-6h12v13h-4v-7z"/><path d="M4 8h12v14h-12z"/><path d="M7 12h6M7 15h6M7 18h4"/>',
             ("paper", "paper", "ink")),
    "clipboard": ('<path d="M4 4h16v18h-16z"/><path d="M7 7h10v12h-10z"/><path d="M9 2h6v4h-6z"/>'
                  '<path d="M9 11h6M9 14h6M9 17h4"/>', ("woodS", "paper", "grayS", "ink")),
    "printer": ('<path d="M7 2h10v6h-10z"/><path d="M3 8h18v9h-18z"/><path d="M7 14h10v8h-10z"/>'
                '<path d="M9 17h6M9 19.5h4"/><path d="M17 10.5h1.5"/>',
                ("paper", "grayS", "paper", "ink", "greenS/")),
    # Data: a cylinder with bands, stacked layers, a table with its header.
    # The database's bands are plain deep lines, as on a regular database
    # icon (white ones shone like rings).
    "database": ('<path d="M4 6v12c0 1.7 3.6 3 8 3s8 -1.3 8 -3v-12"/>'
                 '<path d="M4 6c0 -1.7 3.6 -3 8 -3s8 1.3 8 3s-3.6 3 -8 3s-8 -1.3 -8 -3z"/>'
                 '<path d="M4 10.5c0 1.7 3.6 3 8 3s8 -1.3 8 -3"/><path d="M4 14.5c0 1.7 3.6 3 8 3s8 -1.3 8 -3"/>',
                 ("blueS!", "blue", "blueS/", "blueS/")),
    "stack-2": ('<path d="M12 3l9 4.5l-9 4.5l-9 -4.5z"/><path d="M3 12.5l5 -2.5l4 2l4 -2l5 2.5l-9 4.5z"/>'
                '<path d="M3 17.5l5 -2.5l4 2l4 -2l5 2.5l-9 4.5z"/>', ("yellowS", "greenS", "blueS")),
    "table": ('<path d="M3 4h18v16h-18z"/><path d="M3 4h18v4h-18z"/><path d="M3 12h18M3 16h18M9 8v12M15 8v12"/>',
              ("paper", "blueS", "grayS/")),
    # Magnifiers: flat light glass in a ring, a solid handle at 45 degrees
    # starting just outside the ring (radius 7.5 from the lens's centre; it
    # began inside the glass, crossing into it).
    # The plus and minus are marks (class "mark"): whole pixels with square
    # ends, the centre snapped once so the arms match (1.25 px round-capped
    # lines looked uneven). Zoom to Selection and to Layer use the same
    # magnifier (they were an ink ring with a thin ink handle).
    "search": (LENS + HANDLE, ("glass", "grayS")),
    "zoom-in": (LENS + HANDLE + '<path d="M7 10h6M10 7v6" class="mark"/>', ("glass", "grayS", "dark/")),
    "zoom-out": (LENS + HANDLE + '<path d="M7 10h6" class="mark"/>', ("glass", "grayS", "dark/")),
    "zoom-check": (LENS + HANDLE + '<path d="M7 10l2 2l4 -4"/>', ("glass", "grayS", "dark/")),
    "zoom-in-area": ('<path d="M10 15a5 5 0 1 0 10 0a5 5 0 1 0 -10 0"/><path d="M19.6 18.2L22.4 21L21 22.4L18.2 19.6z"/>'
                     '<path d="M13 15h4M15 13v4" class="mark"/>'
                     '<path d="M6 18h-1a2 2 0 0 1 -2 -2v-1"/><path d="M3 11v-1"/><path d="M3 6v-1a2 2 0 0 1 2 -2h1"/>'
                     '<path d="M10 3h1"/><path d="M15 3h1a2 2 0 0 1 2 2v1"/>', ("glass", "grayS", "dark/", "grayS/")),
    # Pan: Tabler's hand, filled solid white on every theme (an outline of
    # the whole hand under its lines), with a dark outline.
    "hand-stop": ('<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V3.5a1.5 1.5 0 1 1 3 0V5.5a1.5 1.5 0 0 1 3 0V7.5'
                  'a1.5 1.5 0 0 1 3 0V16a6 6 0 0 1 -6 6h-1.792a6 6 0 0 1 -5.012 -2.7a69.74 69.74 0 0 1 -.196 -.3'
                  'c-.312 -.479 -1.407 -2.388 -3.286 -5.728a1.5 1.5 0 0 1 .536 -2.022a1.867 1.867 0 0 1 2.28 .28z" '
                  'fill="currentColor"/>'
                  '<path d="M8 13v-7.5a1.5 1.5 0 0 1 3 0v6.5"/><path d="M11 5.5v-2a1.5 1.5 0 1 1 3 0v8.5"/>'
                  '<path d="M14 5.5a1.5 1.5 0 0 1 3 0v6.5"/>'
                  '<path d="M17 7.5a1.5 1.5 0 0 1 3 0v8.5a6 6 0 0 1 -6 6h-2h.208a6 6 0 0 1 -5.012 -2.7a69.74 69.74 0 0 1 '
                  '-.196 -.3c-.312 -.479 -1.407 -2.388 -3.286 -5.728a1.5 1.5 0 0 1 .536 -2.022a1.867 1.867 0 0 1 2.28 .28'
                  'l1.47 1.47"/>', ("white", "dark/")),
    # Pan to Selection: a red dot of radius 1.5 (radius 1 was a 1 px speck).
    "focus-centered": ('<path d="M10.5 12a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0 -3 0"/>'
                       '<path d="M4 8v-2a2 2 0 0 1 2 -2h2"/><path d="M4 16v2a2 2 0 0 0 2 2h2"/>'
                       '<path d="M16 4h2a2 2 0 0 1 2 2v2"/><path d="M16 20h2a2 2 0 0 0 2 -2v-2"/>', ("redS", "ink")),
    # Map Tips: the dots as whole-pixel squares (class "dot").
    "message-dots": ('<path d="M12 11v.01" class="dot"/><path d="M8 11v.01" class="dot"/>'
                     '<path d="M16 11v.01" class="dot"/>'
                     '<path d="M18 4a3 3 0 0 1 3 3v8a3 3 0 0 1 -3 3h-5l-5 3v-3h-2a3 3 0 0 1 -3 -3v-8a3 3 0 0 1 3 -3l12 0"/>',
                     ("ink", "ink", "ink", "blue!")),
    # Style Manager: Tabler's palette with five filled dots (class "disc":
    # whole-pixel discs, which never turn into crosses).
    "palette": ('<path d="M12 21a9 9 0 0 1 0 -18c4.97 0 9 3.582 9 8c0 1.06 -.474 2.078 -1.318 2.828c-.844 .75 '
                '-1.989 1.172 -3.182 1.172h-2.5a2 2 0 0 0 -1 3.75a1.3 1.3 0 0 1 -1 2.25"/>'
                + "".join(f'<path d="M{x - 1} {y}a1 1 0 1 0 2 0a1 1 0 1 0 -2 0" class="disc" fill="{color}"/>'
                          for (x, y), color in zip(((8, 13.5), (8.5, 8.5), (13, 6.8), (16.5, 9.8)),
                                                   ("#e5463c", "#f2b705", "#36a447", "#2f7fe0"))),
                ("sheet!", "redS", "yellowS", "greenS", "blueS")),
    # A shield, the base of shield-check (a badge since 1.6).
    "shield": ('<path d="M12 3a12 12 0 0 0 8.5 3a12 12 0 0 1 -8.5 15a12 12 0 0 1 -8.5 -15a12 12 0 0 0 8.5 -3z"/>',
               ("blue",)),
    # Objects.
    "package": ('<path d="M12 3l9 4.5l-9 4.5l-9 -4.5z"/><path d="M3 7.5v9.5l9 4.5v-9.5z"/>'
                '<path d="M21 7.5v9.5l-9 4.5v-9.5z"/><path d="M7.5 5.25l9 4.5v3"/>',
                # GeoPackage: a brown box, like QGIS's own.
                ("wood", "woodS", "wood", "woodS/")),
    # An extent: a light blue map area inside crop marks.
    "frame": ('<path d="M7 7h10v10h-10z"/><path d="M4 7h16M4 17h16M7 4v16M17 4v16"/>', ("blue", "ink")),
    "map": ('<path d="M3 5l6 -2l6 2l6 -2v16l-6 2l-6 -2l-6 2z"/><path d="M9 3v16M15 5v16"/>'
            '<path d="M5 15l3 -3l3 2l3 -4l4 2"/>', ("green", "greenS/", "redS/")),
    "photo": ('<path d="M3 4h18v16h-18z"/><path d="M3 18l5 -6l4 4l3 -3l6 6v1h-18z"/>'
              '<path d="M14 8.5a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0 -3 0"/>', ("glass", "leaf", "yellowS")),
    # Gold, like the detailed lock (it was grey below 24 px).
    "lock": ('<path d="M5 11h14v10h-14z"/><path d="M8 11v-4a4 4 0 0 1 8 0v4"/><path d="M12 14.5v3"/>',
             ("goldS", "grayS/", "dark/")),
    "calendar": ('<path d="M3 5h18v16h-18z"/><path d="M3 5h18v4h-18z"/><path d="M8 3v4M16 3v4"/>'
                 '<path d="M6 13h2M11 13h2M16 13h2M6 17h2M11 17h2"/>', ("paper", "redS", "grayS/", "ink")),
    "home": ('<path d="M5 11h14v10h-14z"/><path d="M2.5 12l9.5 -8.5l9.5 8.5z"/><path d="M10 15h4v6h-4z"/>',
             ("paper", "redS", "grayS")),
    "chart-bar": ('<path d="M3 21h18"/><path d="M5 12h4v9h-4z"/><path d="M10 6h4v15h-4z"/><path d="M15 9h4v12h-4z"/>',
                  ("ink", "blueS", "greenS", "yellowS")),
    # Processing's tool, a hammer as in ArcGIS Pro: a wooden handle (3.5
    # units wide) with a round end going into a mid-grey steel head with a
    # flat striking face and a tapered peen, at 45 degrees. The handle has
    # no outline: its diagonal 1 px edges blurred over most of its width at
    # 16 to 24 px. (A grey wrench read as one dark mass.) Drawn 14 percent
    # smaller around the centre than first: at 19 units wide it filled its
    # square and its head met the label of a ribbon button. Its handle is
    # longer against the head (by 1.2 units), and the whole hammer is moved
    # a little up-right and drawn 8 percent smaller: measured in pixels, it
    # keeps at least 1 px of room on every side at 16 to 42 px (a longer
    # handle alone touched the square's edge, and a highlighted button's
    # background). Its round end's radius is a little over half its width,
    # so rounding the ends never flips the arc.
    "tool": ('<path d="M6.28 19.67L14.95 11L13 9.05L4.33 17.72A1.43 1.43 0 0 0 6.28 19.67z"/>'
             '<path d="M20.19 10.76L17.28 13.66L12.24 8.62L10.96 6.11L12.63 4.44L15.16 5.72z"/>',
             ("woodlightS~", "steel")),
    # About: a square sign with a bold i on whole pixels (a 1 px i was
    # barely seen on the ribbon).
    "info-square-rounded": ('<path d="M3 3h18v18h-18z"/><path d="M12 7.6v.01" class="bolddot"/>'
                            '<path d="M12 10.6v6.9" class="bold"/>', ("blueS", "white/", "white/")),
    # Report Issue: a green bug with thin grey legs (ink legs read heavy).
    "bug": ('<path d="M9 8a3 3 0 0 1 6 0z"/><path d="M7 13a5 5 0 0 1 10 0v3a5 5 0 0 1 -10 0z"/>'
            '<path d="M12 9.5v11"/>'
            '<path d="M7 12.5h-3M7 16h-3.5M7.6 19.5l-2.6 2.2M17 12.5h3M17 16h3.5M16.4 19.5l2.6 2.2'
            'M10 6l-2 -2.5M14 6l2 -2.5"/>', ("greenS", "greenS", "dark/", "grayS/")),
    # Globes: Tabler's line globe at every size, its latitude lines kept
    # inside the circle (square line ends reach further).
    "world": ('<path d="M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0"/><path d="M4.4 9h15.2"/><path d="M4.4 15h15.2"/>'
              '<path d="M11.5 3a17 17 0 0 0 0 18"/><path d="M12.5 3a17 17 0 0 1 0 18"/>', ("blue", "blueS/")),
    # Labels: a small abc on a yellow label pointed at its right end, like
    # QGIS's own, with a margin of yellow around the letters.
    "abc": ('<path d="M1.5 6h18l3 6l-3 6h-18z"/><path d="M7.25 12v3"/>'
            '<path d="M7.25 12.75v.75a1.5 1.5 0 1 1 -3 0v-.75a1.5 1.5 0 1 1 3 0"/>'
            '<path d="M9.5 9v4.5a1.5 1.5 0 1 0 3 0v-.75a1.5 1.5 0 1 0 -3 0v.75"/>'
            '<path d="M17.549 12a1.5 1.5 0 0 0 -2.799 .75v.75a1.5 1.5 0 0 0 2.795 .758"/>',
            ("yellow", "dark/")),
    # Blocking: a road barrier, a red board with white stripes on two legs.
    "barrier-block": ('<path d="M3 6h18v7h-18z"/><path d="M8.5 7.5l-2.5 4M14 7.5l-2.5 4M19.5 7.5l-2.5 4"/>'
                      '<path d="M6 13v7M18 13v7M4 20h4M16 20h4"/>', ("redS", "white/", "ink")),
    # A label's background: a shape under its hatching.
    "background": ('<path d="M4 4h16v16h-16z"/><path d="M4 8l4 -4"/><path d="M14 4l-10 10"/>'
                   '<path d="M4 20l16 -16"/><path d="M20 10l-10 10"/><path d="M20 16l-4 4"/>', ("yellow", "ink")),
    # Python's two snakes as closed shapes, with their eyes.
    "brand-python": ('<path d="M8 9v-4a2 2 0 0 1 2 -2h4a2 2 0 0 1 2 2v5a2 2 0 0 1 -2 2h-4a2 2 0 0 0 -2 2v3h-3'
                     'a2 2 0 0 1 -2 -2v-4a2 2 0 0 1 2 -2z"/>'
                     '<path d="M16 15v4a2 2 0 0 1 -2 2h-4a2 2 0 0 1 -2 -2v-5a2 2 0 0 1 2 -2h4a2 2 0 0 0 2 -2v-3h3'
                     'a2 2 0 0 1 2 2v4a2 2 0 0 1 -2 2z"/><path d="M11 6l0 .01"/><path d="M13 18l0 .01"/>',
                     ("pyblueS", "pyyellowS", "white/", "white/")),
    # A brush: its head, a closed handle, the ferrule.
    "brush": ('<path d="M3 21v-4a4 4 0 1 1 4 4h-4"/>'
              '<path d="M21 3a16 16 0 0 0 -12.8 10.2l2.6 2.6a16 16 0 0 0 10.2 -12.8z"/>'
              '<path d="M10.6 9a9 9 0 0 1 4.4 4.4"/>', ("blueS!", "wood", "woodS/")),
    # Layouts and reports: a page with a map frame, a legend and a title;
    # a report page with a chart.
    "layout": ('<path d="M3 3h18v18h-18z"/><path d="M5 5h10v9h-10z"/><path d="M17 6h2M17 9h2M17 12h2"/>'
               '<path d="M5 17h10M5 19h7"/>', ("paper", "green", "ink", "ink")),
    "report": ('<path d="M4 2h12l4 4v16h-16z"/><path d="M16 2v4h4z"/><path d="M8 18v-4M11.5 18v-7M15 18v-5"/>'
               '<path d="M7 7h6"/>', ("paper", "gray", "blueS/", "ink")),
    # Tools and devices.
    "calculator": ('<path d="M5 2h14v20h-14z"/><path d="M7 4h10v5h-10z"/>'
                   '<path d="M7.5 12.5h1.5M11.25 12.5h1.5M15 12.5h1.5M7.5 15.75h1.5M11.25 15.75h1.5M15 15.75h1.5'
                   'M7.5 19h1.5M11.25 19h1.5M15 19h1.5"/>', ("gray", "paper", "ink")),
    "terminal-2": ('<path d="M2 4h20v16h-20z"/><path d="M2 4h20v3h-20z"/><path d="M6 11l3 2.5l-3 2.5"/>'
                   '<path d="M11 16h5"/>', ("grayS", "blueS", "white/", "white/")),
    "pencil": ('<path d="M4 20l1 -4l11 -11l3 3l-11 11z"/><path d="M14.5 6.5l3 3"/><path d="M4 20l1 -4l3 3z"/>',
               ("yellowS", "ink", "paper")),
    "trash": ('<path d="M3 6h18v2h-18z"/><path d="M9 6v-2h6v2"/><path d="M5 8h14l-1 13h-12z"/>'
              '<path d="M9.5 11v7M14.5 11v7"/>', ("grayS", "grayS/", "gray", "grayS/")),
    # Marks, labels, messages, people, time.
    "bookmark": ('<path d="M6 2h12v20l-6 -5l-6 5z"/>', ("redS",)),
    "label": ('<path d="M2 7h14l6 5l-6 5h-14z"/><path d="M15 12a1 1 0 1 0 2 0a1 1 0 1 0 -2 0"/>',
              ("gray", "grayS/")),
    "message": ('<path d="M3 4h18v12h-9l-5 4v-4h-4z"/><path d="M7 8h10M7 11.5h7"/>', ("blue", "blueS/")),
    "user": ('<path d="M8 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0"/><path d="M4 21v-3l3 -4h10l3 4v3z"/>',
             ("gray", "blueS")),
    "clock": ('<path d="M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0"/><path d="M12 4v1.5M20 12h-1.5M12 20v-1.5M4 12h1.5"/>'
              '<path d="M12 7.5v4.5l3 2"/>', ("paper", "ink", "ink")),
    # Pages with letters (PDF, CSV, SVG): Tabler's drawings, the letters a
    # unit closer together and heavy (class "heavy", see _render_color_px),
    # as thin they were barely seen.
    "file-type-pdf": ('<path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M5 12v-7a2 2 0 0 1 2 -2h7l5 5v4"/>'
                      '<path d="M5.5 18h1.5a1.5 1.5 0 0 0 0 -3h-1.5v6" class="heavy"/><path d="M16.5 18h2" class="heavy"/>'
                      '<path d="M19.5 15h-3v6" class="heavy"/>'
                      '<path d="M11 15v6h1a2 2 0 0 0 2 -2v-2a2 2 0 0 0 -2 -2h-1" class="heavy"/>',
                      ("paper/", "paper!", "redS/")),
    "file-type-csv": ('<path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M5 12v-7a2 2 0 0 1 2 -2h7l5 5v4"/>'
                      '<path d="M7.5 16.5a1.5 1.5 0 0 0 -3 0v3a1.5 1.5 0 0 0 3 0" class="heavy"/>'
                      '<path d="M10 20.25c0 .414 .336 .75 .75 .75h1.25a1 1 0 0 0 1 -1v-1a1 1 0 0 0 -1 -1h-1a1 1 0 0 1 -1 -1'
                      'v-1a1 1 0 0 1 1 -1h1.25a.75 .75 0 0 1 .75 .75" class="heavy"/>'
                      '<path d="M15.5 15l2 6l2 -6" class="heavy"/>',
                      ("paper/", "paper!", "greenS/")),
    "file-type-svg": ('<path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M5 12v-7a2 2 0 0 1 2 -2h7l5 5v4"/>'
                      '<path d="M4.5 20.25c0 .414 .336 .75 .75 .75h1.25a1 1 0 0 0 1 -1v-1a1 1 0 0 0 -1 -1h-1a1 1 0 0 1 -1 -1'
                      'v-1a1 1 0 0 1 1 -1h1.25a.75 .75 0 0 1 .75 .75" class="heavy"/>'
                      '<path d="M10 15l2 6l2 -6" class="heavy"/>'
                      '<path d="M19.5 15h-1a2 2 0 0 0 -2 2v2a2 2 0 0 0 2 2h1v-3" class="heavy"/>',
                      ("paper/", "paper!", "orangeS/")),
}
COLOR_GLYPHS = {name: body for name, (body, _materials) in _COLOR_DRAWINGS.items()}
COLOR_RECIPES.update({name: materials for name, (_body, materials) in _COLOR_DRAWINGS.items()})


# ---- Detailed Colourful icons -----------------------------------------------
# The objects seen most are drawn by hand on a 32 px grid, in the manner of
# ArcGIS Pro's large icons: 1 px edges, shaded volumes (a cylinder, a lit
# globe), highlights, texture details and soft shadows. They are used from
# DETAIL_SMALL device pixels up (panel toolbars, the ribbon, toolbars), a
# few only from DETAIL_MIN (_detailed_at); menus and trees (16 to 20 px)
# keep the simpler pixel-snapped drawings, as such detail turns soft that
# small (real sets draw small sizes separately).
DETAIL_MIN = 28
# The detailed drawings' contents span about 26.5 of their 32 units: they
# are drawn 15 percent larger around the centre (of up to 21 percent
# room), leaving a pixel or so between neighbouring icons.
DETAIL_GROW = 1.15
# Drawn on the pixel grid (_snap_detailed), most stay clean down to 24 px
# (panel toolbars at 100 percent); the edit pencil, map and raster turn
# faint or fuzzy there and keep the simpler drawings below DETAIL_MIN.
DETAIL_SMALL = 24
DETAIL_ONLY_LARGE = frozenset(("pencil", "map"))
# Drawings detailed down to 16 px (menus and trees too): every other one,
# set after DETAILED below.
_TEXT = "#97a1ab"
# A page's text lines, lighter so they read as fine lines.
_TEXT_LIGHT = "#b3bbc4"
# Detailed drawings since 1.6: mid-light edges and text lines this far
# towards black.
DETAIL_LIGHT_DARKEN = 0.5


def _detailed_at(glyph, size):
    """Whether `glyph` is drawn detailed at `size` device pixels."""
    if glyph not in DETAILED:
        return False
    if glyph in DETAIL_EVERYWHERE:
        return True
    return size >= (DETAIL_MIN if glyph in DETAIL_ONLY_LARGE else DETAIL_SMALL)


def _lg(id_, *stops, x2=0, y2=1):  # pylint: disable=unused-argument
    """A part's paint: flat since 1.4, as ArcGIS Pro's icons (no gradients,
    glints or 3D): one colour, the mean of the shading's `stops`, kept as a
    one-colour gradient so the drawings refer to it unchanged."""
    rgb = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for _o, c in stops]
    mean = "#" + "".join(f"{round(sum(v[k] for v in rgb) / len(rgb)):02x}" for k in range(3))
    return (f'<linearGradient id="{id_}"><stop offset="0" stop-color="{mean}"/>'
            f'<stop offset="1" stop-color="{mean}"/></linearGradient>')


def _gear(cx, cy, tip, root, teeth, tip_share=0.42, base_share=0.62):
    """A gear's outline: `teeth` tapered teeth (base wider than tip, as
    shares of the pitch), tips and roots arcs of their circles."""
    f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")  # noqa: E731
    pitch = 2 * math.pi / teeth
    base, top = base_share * pitch / 2, tip_share * pitch / 2
    out = []
    for i in range(teeth):
        a = i * pitch - math.pi / 2
        corners = [(cx + r * math.cos(t), cy + r * math.sin(t))
                   for r, t in ((root, a - base), (tip, a - top), (tip, a + top), (root, a + base))]
        if i == 0:
            out.append(f"M{f(corners[0][0])} {f(corners[0][1])}")
        else:
            out.append(f"A{f(root)} {f(root)} 0 0 1 {f(corners[0][0])} {f(corners[0][1])}")
        out.append(f"L{f(corners[1][0])} {f(corners[1][1])}")
        out.append(f"A{f(tip)} {f(tip)} 0 0 1 {f(corners[2][0])} {f(corners[2][1])}")
        out.append(f"L{f(corners[3][0])} {f(corners[3][1])}")
    start = -math.pi / 2 - base
    out.append(f"A{f(root)} {f(root)} 0 0 1 {f(cx + root * math.cos(start))} {f(cy + root * math.sin(start))}Z")
    return "".join(out)


def _circle(cx, cy, r):
    """A circle as a sub-path of two half arcs (an even-odd hole)."""
    return f"M{cx - r} {cy}A{r} {r} 0 1 1 {cx + r} {cy}A{r} {r} 0 1 1 {cx - r} {cy}Z"


# Neutral slate for the Layers panel's tools (filters, expand and
# collapse), so its row is not all blue; lighter since 1.6.
SLATE_FILL, SLATE_EDGE, SLATE_BAR = "#b1bdc9", "#46535f", "#8792a0"


def _flat_funnel(k=1.0):
    """A plain funnel: one flat slate colour and one clean outline, scaled
    by `k` from the top left."""
    f = lambda v: f"{v * k:.2f}".rstrip("0").rstrip(".")  # noqa: E731
    return (f'<path d="M{f(3.5)} {f(5.5)}H{f(28.5)}L{f(18.5)} {f(17)}V{f(25.5)}L{f(13.5)} {f(28.5)}V{f(17)}Z" '
            f'fill="{SLATE_FILL}" stroke="{SLATE_EDGE}"/>')


def _sector(cx, cy, r_out, r_in, a1, a2):
    """A ring's sector from angle `a1` to `a2` (degrees), as a path."""
    f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")  # noqa: E731
    p = lambda r, a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))  # noqa: E731
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p(r_out, a1), p(r_out, a2), p(r_in, a2), p(r_in, a1)
    return (f"M{f(x1)} {f(y1)}A{r_out} {r_out} 0 0 1 {f(x2)} {f(y2)}L{f(x3)} {f(y3)}"
            f"A{r_in} {r_in} 0 0 0 {f(x4)} {f(y4)}Z")


QUERY = ('<path d="M11.5 9.5V25A8.5 3 0 0 0 28.5 25V9.5" fill="#8f7ac8" stroke="#4b3a80"/>'
         '<path d="M11.5 15A8.5 3 0 0 0 28.5 15M11.5 20A8.5 3 0 0 0 28.5 20" stroke="#4b3a80"/>'
         '<ellipse cx="20" cy="9.5" rx="8.5" ry="3" fill="#cbc0ef" stroke="#4b3a80"/>'
         '<path d="M7.75 15.45L4.78 18.42L3.08 16.72L6.05 13.75Z" fill="#7d8792" stroke="#3d4650"/>'
         f'<path d="{_circle(11, 10.5, 5.5)}" fill="#dcebf8" stroke="#3d4650"/>')
EYE = ('<path d="M2.5 16C7 9.5 11 7.5 16 7.5S25 9.5 29.5 16C25 22.5 21 24.5 16 24.5S7 22.5 2.5 16Z" '
       'fill="#ffffff" stroke="#4f5a66"/>'
       '<circle cx="16" cy="16" r="6" fill="#6f8296" stroke="#3f4b57"/>'
       '<circle cx="16" cy="16" r="2.5" fill="#1d2a38"/><circle cx="18" cy="14" r="1.2" fill="#ffffff"/>')


def _lines(x, ys, w, h=1, color=_TEXT):
    return "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>' for y in ys)


# Glyph: (gradients and clips, drawing), in 32 px units.
DETAILED = {
    "folder": (
        _lg("a", (0, "#e9b552"), (1, "#d4952c")) + _lg("b", (0, "#ffe08f"), (1, "#f2b74a")),
        '<path d="M3.5 6.5H12.5L15 9H28.5V26.5H3.5Z" fill="url(#a)" stroke="#a5731c"/>'
        '<path d="M3.5 12.5H28.5V26.5H3.5Z" fill="url(#b)" stroke="#a5731c"/>'
        '',
    ),
    "file": (
        _lg("a", (0, "#ffffff"), (1, "#eceff3")) + _lg("b", (0, "#f3f5f7"), (1, "#cfd5dc")),
        '<path d="M7.5 3.5H19.5L25.5 9.5V28.5H7.5Z" fill="url(#a)" stroke="#7d8792"/>'
        '<path d="M19.5 3.5V9.5H25.5Z" fill="url(#b)" stroke="#7d8792" stroke-linejoin="round"/>'
        '<rect x="10" y="12" width="8" height="1.5" fill="#3d7fc8"/>'
        + _lines(10, (15, 17.5, 20, 22.5), 13, color=_TEXT_LIGHT) + _lines(10, (25,), 8, color=_TEXT_LIGHT),
    ),
    "device-floppy": (
        _lg("a", (0, "#6aa9e6"), (1, "#2c66ab")) + _lg("b", (0, "#f1f3f5"), (1, "#b3bcc6")),
        '<path d="M4.5 4.5H24L27.5 8V27.5H4.5Z" fill="url(#a)" stroke="#1f4c80"/>'
        ''
        '<rect x="9.5" y="4.5" width="13" height="8" fill="url(#b)" stroke="#4f5a66"/>'
        '<rect x="17.5" y="6" width="2.5" height="5" fill="#3d4650"/>'
        '<rect x="7.5" y="16.5" width="17" height="11" fill="#ffffff" stroke="#1f4c80"/>'
        + _lines(10, (19.5, 22.5), 12) + '<rect x="7.5" y="16.5" width="17" height="2" fill="#e05a4f"/>',
    ),
    # A regular database: a cylinder in a calm, even shade with two deep
    # band lines and a lighter lid; no glossy rings or glint.
    "database": (
        _lg("a", (0, "#5a90cc"), (.45, "#78acdf"), (1, "#5587c2"), x2=1, y2=0)
        + _lg("t", (0, "#c3dff8"), (1, "#9cc6ee")),
        '<path d="M5.5 7.5V24.5A10.5 3.5 0 0 0 26.5 24.5V7.5" fill="url(#a)" stroke="#1d4677"/>'
        '<path d="M5.5 13.5A10.5 3.5 0 0 0 26.5 13.5M5.5 19A10.5 3.5 0 0 0 26.5 19" stroke="#1d4677"/>'
        '<ellipse cx="16" cy="7.5" rx="10.5" ry="3.5" fill="url(#t)" stroke="#1d4677"/>',
    ),
    "table": (
        _lg("a", (0, "#72aee8"), (1, "#3672ba")),
        '<rect x="3.5" y="5.5" width="25" height="21" fill="#ffffff" stroke="#5d6873"/>'
        '<rect x="4" y="11" width="7" height="15" fill="#eef3f9"/>'
        '<path d="M11.5 11V26M19.5 11V26M4 15.5H28M4 20.5H28" stroke="#b4bdc7"/>'
        '<rect x="3.5" y="5.5" width="25" height="5" fill="url(#a)" stroke="#24548c"/>'
        '<rect x="3.5" y="5.5" width="25" height="21" stroke="#5d6873"/>',
    ),
    "stack-2": (
        _lg("y", (0, "#ffe08a"), (1, "#e3a634")) + _lg("g", (0, "#a6d98f"), (1, "#4f9d46"))
        + _lg("b", (0, "#8cc0f0"), (1, "#3570b8")),
        '<path d="M3.5 21L16 27.5L28.5 21L16 14.5Z" fill="url(#b)" stroke="#204f86" stroke-linejoin="round"/>'
        '<path d="M3.5 16L16 22.5L28.5 16L16 9.5Z" fill="url(#g)" stroke="#36752f" stroke-linejoin="round"/>'
        '<path d="M3.5 11L16 17.5L28.5 11L16 4.5Z" fill="url(#y)" stroke="#a0711a" stroke-linejoin="round"/>'
        '',
    ),
    "map": (
        _lg("l", (0, "#c9e8b8"), (1, "#9fd08a")) + _lg("m", (0, "#a9d695"), (1, "#7cb867")),
        '<path d="M3.5 7.5L11.5 4.5V24.5L3.5 27.5Z" fill="url(#l)" stroke="#3b7a32" stroke-linejoin="round"/>'
        '<path d="M11.5 4.5L20.5 7.5V27.5L11.5 24.5Z" fill="url(#m)" stroke="#3b7a32" stroke-linejoin="round"/>'
        '<path d="M20.5 7.5L28.5 4.5V24.5L20.5 27.5Z" fill="url(#l)" stroke="#3b7a32" stroke-linejoin="round"/>'
        '<path d="M4 19C8 17 9.5 21.5 13.5 19.5S21 13.5 28 15" stroke="#3f86d1" stroke-width="1.4"/>'
        '<path d="M6 12L11.5 14L17 10.5L24 12.5" stroke="#c9443a" stroke-dasharray="2 1"/>'
        '<circle cx="24" cy="12.5" r="1.6" fill="#c9443a" stroke="#ffffff" stroke-width=".7"/>',
    ),
    "photo": (
        _lg("s", (0, "#b9ddf9"), (1, "#eef7fe")) + _lg("m", (0, "#a2d891"), (1, "#68ad5c"))
        + _lg("n", (0, "#c8d8c3"), (1, "#97ae92")) + '<clipPath id="k"><rect x="4" y="6" width="24" height="20"/></clipPath>',
        # One thin frame (7.12.2026: an outline, a white mat and a grey
        # inner line read as a thick frame): the picture fills the outline.
        '<rect x="3.5" y="5.5" width="25" height="21" fill="url(#s)" stroke="#5d6873"/><g clip-path="url(#k)">'
        '<circle cx="22" cy="11.5" r="2.5" fill="#f8cf4f" stroke="#c9951e" stroke-width=".8"/>'
        '<path d="M13 26.5L20 15.5L27 24.2V26.5Z" fill="url(#n)" stroke="#5f7a5a" stroke-width=".8"/>'
        '<path d="M5 26.5V23.6L12 13.5L20.5 26.5Z" fill="url(#m)" stroke="#36752f" stroke-width=".8" stroke-linejoin="round"/>'
        '<path d="M8.05 19.2L12 13.5L15.7 19.2L13.9 17.8L12 19.6L10 17.8Z" fill="#ffffff" '
        'class="large" data-flat="1"/>'
        # The mountain's outline again over its snow (the white hid the slope).
        '<path d="M5 26.5V23.6L12 13.5L20.5 26.5Z" fill="none" stroke="#36752f" stroke-width=".8" '
        'stroke-linejoin="round" class="large"/></g>'
        '<rect x="3.5" y="5.5" width="25" height="21" fill="none" stroke="#5d6873"/>',
    ),
    "printer": (
        _lg("a", (0, "#e7eaee"), (1, "#98a2ad")),
        '<rect x="9.5" y="3.5" width="13" height="9" fill="#ffffff" stroke="#7d8792"/>' + _lines(11.5, (6,), 9)
        + '<rect x="4.5" y="11.5" width="23" height="11" rx="1.5" fill="url(#a)" stroke="#5d6873"/>'
        ''
        '<rect x="7.5" y="18.5" width="17" height="2.5" fill="#3d4650"/>'
        '<circle cx="24" cy="15" r="1.1" fill="#56c25a" stroke="#2f7a33" stroke-width=".5"/>'
        '<rect x="9.5" y="20.5" width="13" height="8" fill="#ffffff" stroke="#7d8792"/>'
        + _lines(11.5, (23,), 9) + _lines(11.5, (25.5,), 6),
    ),
    "toolbox": (
        _lg("a", (0, "#eb8276"), (1, "#ba3f35")) + _lg("l", (0, "#f09287"), (1, "#ce5248"))
        + _lg("m", (0, "#f4f6f8"), (1, "#a4adb7")),
        '<path d="M12.5 8.5V5.5H19.5V8.5" stroke="#8a939d" stroke-width="1.6" class="bg"/>'
        '<rect x="3.5" y="11.5" width="25" height="15" fill="url(#a)" stroke="#7a241e"/>'
        '<path d="M3.5 11.5L6 8.5H26L28.5 11.5Z" fill="url(#l)" stroke="#7a241e" stroke-linejoin="round"/>'
        '<rect x="4" y="16" width="24" height="1.5" fill="#7a241e" opacity=".45"/>'
        '<rect x="13.5" y="14.5" width="5" height="5" rx=".8" fill="url(#m)" stroke="#4f5a66"/>'
        '<rect x="15.3" y="16.3" width="1.4" height="1.4" fill="#4f5a66"/>',
    ),
    "map-pin": (
        _lg("a", (0, "#f08a7f"), (1, "#b2362d")),
        '<path d="M16 28.5C16 28.5 25.5 19 25.5 12.5A9.5 9.5 0 0 0 6.5 12.5C6.5 19 16 28.5 16 28.5Z" '
        'fill="url(#a)" stroke="#86271f"/>'
        '<circle cx="16" cy="12.5" r="3.7" fill="#ffffff" stroke="#86271f"/>'
        '',
    ),
    # Georeferencer: a source point (red pin) linked to its place on the
    # map (blue pin) by an arrow; each pin with a large white centre.
    "map-pins": (
        _lg("a", (0, "#f08a7f"), (1, "#b2362d")) + _lg("b", (0, "#6aa9e6"), (1, "#2c66ab")),
        '<path d="M9.5 21.5C9.5 21.5 15.5 14.6 15.5 9.5A6 6 0 0 0 3.5 9.5C3.5 14.6 9.5 21.5 9.5 21.5Z" '
        'fill="url(#a)" stroke="#86271f"/>'
        '<circle cx="9.5" cy="9.5" r="2.5" fill="#ffffff" stroke="#86271f"/>'
        '<path d="M22.5 29.5C22.5 29.5 28.5 22.6 28.5 17.5A6 6 0 0 0 16.5 17.5C16.5 22.6 22.5 29.5 22.5 29.5Z" '
        'fill="url(#b)" stroke="#1f4c80"/>'
        '<circle cx="22.5" cy="17.5" r="2.5" fill="#ffffff" stroke="#1f4c80"/>'
        '<path d="M16.5 5.5H22.5V8.5" fill="none" stroke="#3d4650" stroke-width="1.6"/>'
        '<path d="M19.5 8.5H25.5L22.5 11.5Z" fill="#3d4650"/>',
    ),
    "pencil": (
        _lg("m", (0, "#f2f4f6"), (1, "#9aa3ad")),
        '<g transform="rotate(-45 16 16)">'
        '<rect x="7" y="13" width="15" height="2" fill="#ffe08a"/>'
        '<rect x="7" y="15" width="15" height="2" fill="#f2bb3c"/>'
        '<rect x="7" y="17" width="15" height="2" fill="#d6951f"/>'
        '<rect x="22" y="13" width="3" height="6" fill="url(#m)"/>'
        '<path d="M22.7 13V19M24.3 13V19" stroke="#7d8792" stroke-width=".5"/>'
        '<rect x="25" y="13" width="3" height="6" rx=".6" fill="#ea8f95"/>'
        '<path d="M7 13L2.5 16L7 19Z" fill="#f3d3a3"/><path d="M4 15L2.5 16L4 17Z" fill="#3d4650"/>'
        '<path d="M2.5 16L7 13H25M2.5 16L7 19H25M25 13H27.4A.6 .6 0 0 1 28 13.6V18.4A.6 .6 0 0 1 27.4 19H25" '
        'stroke="#8a5a12" stroke-width=".8" stroke-linejoin="round"/></g>',
    ),
    "lock": (
        _lg("b", (0, "#ffdc85"), (1, "#dc9d32")) + _lg("s", (0, "#d9dee3"), (1, "#7d8792"), x2=1, y2=0),
        '<path d="M10.5 14V10A5.5 5.5 0 0 1 21.5 10V14" stroke="#5d6873" stroke-width="3.2"/>'
        '<path d="M10.5 14V10A5.5 5.5 0 0 1 21.5 10V14" stroke="url(#s)" stroke-width="1.8"/>'
        '<rect x="6.5" y="13.5" width="19" height="14" rx="1.5" fill="url(#b)" stroke="#a0711a"/>'
        ''
        '<circle cx="16" cy="19.5" r="2" fill="#6b4a12"/><rect x="15.2" y="20" width="1.6" height="4" fill="#6b4a12"/>',
    ),
    # An industrial gear, as in Fluent and ArcGIS Pro: eight tapered teeth
    # on softly shaded steel and a hub hole the background shows through
    # (the hole's edges on half units, so they meet pixel centres).
    "settings": (
        _lg("a", (0, "#eef1f4"), (1, "#9ea8b3")),
        f'<path d="{_gear(16, 16, 13.5, 10.2, 8)}{_circle(16, 16, 4.5)}" fill="url(#a)" fill-rule="evenodd" '
        'stroke="#4f5a66" stroke-linejoin="round"/>',
    ),
    # A plain slate funnel (filter by expression adds a sigma badge,
    # COLOR_BADGED).
    "filter": ("", _flat_funnel()),
    # An eye: white, a slate iris and a dark pupil with a glint.
    "eye": ("", EYE),
    # Hide All Layers: the same eye with a red slash in a cut-out gap, as
    # Tabler's eye-off (it was an ink outline beside the detailed eye).
    "eye-off": (
        '<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32">'
        '<rect x="0" y="0" width="32" height="32" fill="#fff"/>'
        '<path d="M6.5 5.5L26.5 25.5" stroke="#000" stroke-width="5"/></mask>',
        f'<g mask="url(#m)">{EYE}</g><path d="M6.5 5.5L26.5 25.5" stroke="#c9443a" stroke-width="2" class="bg"/>',
    ),
    # Cut (Edit Cut, Clip): a blue shape split along a diagonal, its right
    # piece in a lighter blue lifted away from the cut (scissors read
    # poorly at icon sizes).
    "cut": (
        "",
        '<path d="M4.5 6.5H19L11 28.5H4.5Z" fill="#6aa0d8" stroke="#24548c" stroke-linejoin="round"/>'
        '<path d="M22.5 3.5H28.5V25.5H14.5Z" fill="#a9c9ee" stroke="#24548c" stroke-linejoin="round"/>',
    ),
    # Shapefile: a green page with a green polygon (a vector file).
    "shp-raised": (
        "",
        '<path d="M6.5 3.5H18.5L24.5 9.5V28.5H6.5Z" fill="#c4e5b5" stroke="#3b7a32"/>'
        '<path d="M18.5 3.5V9.5H24.5Z" fill="#8fc87e" stroke="#3b7a32"/>'
        '<path d="M9.5 19.5L11.5 12.5L17.5 11L21.5 15.5L17 20.5Z" fill="#6fb85e" stroke="#2f6a28"/>'
        '<circle cx="11.5" cy="12.5" r="1.3" fill="#c9443a"/>',
    ),
    # Virtual layers (an SQL query): a violet database with a magnifier on
    # its left, the handle to the lower left, clear of any badge.
    "sql-raised": ("", QUERY), "sql": ("", QUERY),
    # Documentation: a closed blue book, its spine, page block and label.
    "book": (
        "",
        '<rect x="9.5" y="24.5" width="16" height="4" fill="#ffffff" stroke="#7d8792"/>'
        '<path d="M27 26H10M27 27.5H10" stroke="#c6ccd3" stroke-width=".6"/>'
        '<rect x="6.5" y="3.5" width="19" height="21" fill="#5c9ade" stroke="#1d4677"/>'
        '<rect x="6.5" y="3.5" width="3.5" height="25" fill="#3f7fc4" stroke="#1d4677"/>'
        '<rect x="13" y="8" width="9.5" height="4" fill="#ffffff"/>',
    ),
    # Support: a lifebuoy, four red bands on a white ring.
    "lifebuoy": (
        "",
        f'<path d="{_circle(16, 16, 12.5)}{_circle(16, 16, 5.5)}" fill="#ffffff" fill-rule="evenodd"/>'
        + "".join(f'<path d="{_sector(16, 16, 12.5, 5.5, a - 24, a + 24)}" fill="#d9473d"/>'
                  for a in (-45, 45, 135, 225))
        + f'<path d="{_circle(16, 16, 12.5)}{_circle(16, 16, 5.5)}" fill="none" stroke="#7d2620"/>',
    ),
    # Get Involved: two people, the one behind lighter.
    "users": (
        "",
        '<circle cx="20.5" cy="9.5" r="3.5" fill="#d7dbe0" stroke="#5d6873"/>'
        '<path d="M14 24.5V21L16.5 16.5H24.5L27 21V24.5Z" fill="#a9c7e8" stroke="#2f5f93"/>'
        '<circle cx="12" cy="11.5" r="4.5" fill="#e6e9ed" stroke="#5d6873"/>'
        '<path d="M4 28.5V24L7 18.5H17L20 24V28.5Z" fill="#5b93cf" stroke="#24548c"/>',
    ),
    # SpatiaLite's feather: a filled light quill with a thin spine, like the
    # other filled icons (as ink lines alone it read heavy and spiky).
    "feather": (
        "",
        '<path d="M28 4C20.5 4 12 9 8.5 19L7.5 24.5L13 23.5C23 20 28 12 28 4Z" fill="#d5dce4" '
        'stroke="#4f5a66" stroke-linejoin="round"/>'
        '<path d="M14.5 17.5H19M11.5 20.5H15" stroke="#9aa3ad"/>'
        '<path d="M26 6L4 28" stroke="#4f5a66" stroke-linecap="round"/>',
    ),
    # List by Data Source: one plain database cylinder (a page beside a
    # database was too busy for a panel's tool row).
    "layers-source": (
        "",
        '<path d="M6.5 7.5V24.5A9.5 3.5 0 0 0 25.5 24.5V7.5" fill="#6a9fd6" stroke="#1d4677"/>'
        '<path d="M6.5 16A9.5 3.5 0 0 0 25.5 16" stroke="#1d4677"/>'
        '<ellipse cx="16" cy="7.5" rx="9.5" ry="3.5" fill="#b5d5f3" stroke="#1d4677"/>',
    ),
    # The layer stack at small sizes (SMALL_VARIANTS): the large stack's
    # three layers in its colours (yellow on green on blue, see the
    # colour rule at SMALL_VARIANTS), flat, wider apart and larger so each
    # reads in a panel's tool row; drawn to the top left so, enlarged for
    # its badge (BADGED_SCALE), it fills the whole square.
    "stack-2-small": (
        "",
        '<path d="M0.5 19.5L14.5 11.5L28.5 19.5L14.5 27.5Z" fill="#6198d4" stroke="#204f86" stroke-linejoin="round"/>'
        '<path d="M0.5 14.5L14.5 6.5L28.5 14.5L14.5 22.5Z" fill="#7bbb6b" stroke="#36752f" stroke-linejoin="round"/>'
        '<path d="M0.5 9.5L14.5 1.5L28.5 9.5L14.5 17.5Z" fill="#f1c35f" stroke="#a0711a" stroke-linejoin="round"/>',
    ),
    "clipboard": (
        _lg("w", (0, "#dca56c"), (1, "#a4652c")) + _lg("m", (0, "#f2f4f6"), (1, "#9aa3ad")),
        '<rect x="5.5" y="4.5" width="21" height="25" rx="1.5" fill="url(#w)" stroke="#6b4218"/>'
        '<rect x="7.5" y="6.5" width="17" height="21" fill="#ffffff" stroke="#a5835c"/>'
        '<path d="M10.5 12.5L11.8 13.8L14 11.2M10.5 17.5L11.8 18.8L14 16.2" stroke="#4f9d46" stroke-width="1.1"/>'
        + _lines(15.5, (12, 17), 6) + _lines(10.5, (21.5,), 11)
        + '<rect x="11.5" y="2.5" width="9" height="5" rx="1" fill="url(#m)" stroke="#4f5a66"/>'
        '<circle cx="16" cy="4.5" r=".9" fill="#4f5a66"/>',
    ),
}
# Sharper corners since 1.6: miter joins everywhere, half the rounding of
# rounded rectangles (rectangles only: an ellipse's rx is its size).
for _glyph, (_defs, _body) in list(DETAILED.items()):
    _body = _body.replace(' stroke-linejoin="round"', "")
    DETAILED[_glyph] = (_defs, re.sub(r'(<rect\b[^>]*?)rx="([\d.]+)"',
                                      lambda m: f'{m.group(1)}rx="{float(m.group(2)) / 2:g}"', _body))
# Since 1.6 every detailed drawing is used at every size, so an icon looks
# the same in a menu as on the ribbon (the simpler drawings differed: a
# grey lock, a globe of blue lines), except those that turn faint small.
DETAIL_EVERYWHERE = frozenset(set(DETAILED) - DETAIL_ONLY_LARGE)
_DETAIL_ID = re.compile(r'id="(\w+)"|url\(#(\w+)\)')


def _detailed(glyph, transform, edge=1, snap=None, mode="light"):
    """(defs, drawing) of a detailed glyph placed by `transform` (from its
    32 px grid), or with `snap` (factor, offset) drawn in device pixels on
    the pixel grid; edges `edge` wide unless drawn otherwise, its ids
    prefixed so they never meet a badge's mask."""
    defs, body = DETAILED[glyph]
    if snap is not None:
        defs, body = _snap_detailed(defs, *snap), _snap_detailed(body, *snap)

    def rename(match):
        return f'id="d{match.group(1)}"' if match.group(1) else f"url(#d{match.group(2)})"

    def stroke(match):
        # Since 1.6 dark edges are as dark as the outlines (_outline_color)
        # and mid-light ones half way to black; highlights keep their colour.
        lum = _luminance(match.group(1))
        if lum <= 0.55:
            return f'stroke="{_outline_color(match.group(1), mode)}"'
        if lum <= 0.8:
            return f'stroke="{_mix(match.group(1), OUTLINE, DETAIL_LIGHT_DARKEN)}"'
        return match.group(0)

    def element(match):
        tag = match.group(0)
        # Details for large icons only (class "large": a mountain's snow).
        if 'class="large"' in tag and (getattr(_ICON_TARGET, "size", None) or 32) < 24:
            return ""
        if 'class="bg"' in tag:
            return tag
        tag = _EDGE.sub(stroke, tag)
        # The lines of text on pages, as dark as the light edges.
        return tag.replace(f'fill="{_TEXT}"', f'fill="{_mix(_TEXT, OUTLINE, DETAIL_LIGHT_DARKEN)}"')
    body = _TAG.sub(element, body)

    return (f"<defs>{_DETAIL_ID.sub(rename, defs)}</defs>",
            f'<g transform="{transform}" fill="none" stroke-linecap="butt" stroke-linejoin="miter" '
            f'stroke-width="{_num(edge)}">{_DETAIL_ID.sub(rename, body)}</g>')


def _grid(factor, offset):
    """Map a coordinate of the 32 px grid to device pixels at `factor`
    (and `offset`), keeping it on the pixel grid as drawn: whole units
    (fill boundaries) on pixel edges, half units (the centres of 1 px
    edges) on pixel centres, anything between in proportion. Scaling the
    drawing as a whole instead put the edges between pixels at 1.31x (42 px,
    150 percent ribbons), smearing each over two."""
    def place(value):
        whole = math.floor(value + 1e-9)
        part = value - whole
        start = round(offset + whole * factor)
        if abs(part - 0.5) < 1e-6:
            return start + 0.5
        return start + part * (round(offset + (whole + 1) * factor) - start)
    return place


_ELEMENT = re.compile(r"<(\w+)\b([^>]*?)(/?)>")
_ATTR = re.compile(r'([\w:-]+)="([^"]*)"')
_ARGS_DETAIL = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "A": 7, "Z": 0}


def _snap_detailed(markup, factor, offset):
    """A detailed drawing's markup (32 px grid, absolute coordinates) in
    device pixels on the pixel grid (see _grid): sharp at any size."""
    place = _grid(factor, offset)

    def path(d):
        tokens = _TOKEN.findall(d)
        out, i = [], 0
        # The current point, as drawn (32 px grid) and as snapped, and the
        # sub-path's start (for Z).
        here = snapped = start = snapped_start = (0.0, 0.0)
        while i < len(tokens):
            command = tokens[i]
            i += 1
            count = _ARGS_DETAIL[command]
            while True:
                args = [float(v) for v in tokens[i:i + count]]
                i += count
                if command == "Z":
                    end, snapped_end = start, snapped_start
                elif command == "H":
                    end = (args[0], here[1])
                    args = [place(args[0])]
                    snapped_end = (args[0], snapped[1])
                elif command == "V":
                    end = (here[0], args[0])
                    args = [place(args[0])]
                    snapped_end = (snapped[0], args[0])
                elif command == "A":
                    end = (args[5], args[6])
                    snapped_end = (place(args[5]), place(args[6]))
                    rx, ry = args[0] * factor, args[1] * factor
                    # A half circle keeps meeting its snapped ends: a radius
                    # only scaled, when the ends snapped a pixel closer,
                    # bent a flatter arc between them (an oval hub hole).
                    if args[0] == args[1] and abs(math.dist(here, end) - 2 * args[0]) < 1e-3:
                        rx = ry = math.dist(snapped, snapped_end) / 2
                    args = [rx, ry, *args[2:5], *snapped_end]
                else:  # M, L, C, S
                    end = (args[-2], args[-1])
                    args = [place(v) for v in args]
                    snapped_end = (args[-2], args[-1])
                out.append(command + " ".join(_num(v) for v in args))
                here, snapped = end, snapped_end
                if command == "M":
                    start, snapped_start = here, snapped
                # Implicit repeats of the command (none in the drawings, but
                # keep to the SVG grammar).
                if count == 0 or i >= len(tokens) or tokens[i].isalpha():
                    break
        return "".join(out)

    def span(start, length):
        """(start, length) of a box side; thin ones (text lines) stay whole
        pixels so every line of a page is as thick as the next."""
        if length <= 1.5:
            # On a whole pixel, even from a half unit (a line at 17.5).
            return math.floor(place(start) + 0.5), max(1, round(length * factor))
        return place(start), place(start + length) - place(start)

    def element(match):
        tag, text, close = match.groups()
        if tag in ("linearGradient", "radialGradient", "stop"):
            return match.group(0)  # fractions of the shape they paint
        attrs = dict(_ATTR.findall(text))
        num = {k: float(v) for k, v in attrs.items() if re.fullmatch(r"-?[\d.]+", v)}
        if tag == "rect":
            attrs["x"], attrs["width"] = (_num(v) for v in span(num["x"], num["width"]))
            attrs["y"], attrs["height"] = (_num(v) for v in span(num["y"], num["height"]))
            if "rx" in num:
                attrs["rx"] = _num(num["rx"] * factor)
        elif tag in ("circle", "ellipse"):
            rx = num.get("r", num.get("rx"))
            ry = num.get("r", num.get("ry"))
            left, right = place(num["cx"] - rx), place(num["cx"] + rx)
            top, bottom = place(num["cy"] - ry), place(num["cy"] + ry)
            attrs["cx"], attrs["cy"] = _num((left + right) / 2), _num((top + bottom) / 2)
            if tag == "circle":
                attrs["r"] = _num(((right - left) + (bottom - top)) / 4)
            else:
                attrs["rx"], attrs["ry"] = _num((right - left) / 2), _num((bottom - top) / 2)
        elif tag == "path":
            attrs["d"] = path(attrs["d"])
        elif tag == "g" and attrs.get("transform", "").startswith("rotate("):
            angle, cx, cy = (float(v) for v in attrs["transform"][7:-1].split())
            attrs["transform"] = f"rotate({_num(angle)} {_num(place(cx))} {_num(place(cy))})"
        if "stroke-width" in num:
            attrs["stroke-width"] = _num(num["stroke-width"] * factor)
        if "stroke-dasharray" in attrs:
            attrs["stroke-dasharray"] = " ".join(_num(float(v) * factor) for v in attrs["stroke-dasharray"].split())
        return f"<{tag}" + "".join(f' {k}="{v}"' for k, v in attrs.items()) + f"{close}>"

    return _ELEMENT.sub(element, markup)


def _badge_mask(center, radius, size):
    return (f'<defs><mask id="b" maskUnits="userSpaceOnUse" x="0" y="0" width="{size}" height="{size}">'
            f'<rect width="{size}" height="{size}" fill="#fff"/>'
            f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(radius)}" fill="#000"/></mask></defs>')


_DARK_LIGHT = re.compile(r'<path([^>]*?)stroke="#000000"([^>]*data-dark="1"[^>]*)/>')


def _detailed_px(glyph, badge, size, width, layer, accent, danger, mode, hairline=True):
    """render_icon_color_px for a detailed glyph: fixed colours (nothing
    in the ink layer), badges as usual; with `hairline`, edges exactly one
    device pixel at any size (see color_stroke_px)."""
    px = size / 24
    open_ = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
             f'viewBox="0 0 {size} {size}" fill="none" {COLOR_STROKE}>')
    if layer == "ink":
        return open_ + "</svg>"
    if badge:
        badged = BADGED_SCALE_SMALL if size <= 20 else BADGED_SCALE
        factor, offset = badged * size / 32, 0.2 * px
    else:
        # Enlarged around the centre (DETAIL_GROW), as the other glyphs are.
        factor = size / 32 * DETAIL_GROW
        offset = (size - 32 * factor) / 2
    if hairline:
        # Device pixels, every coordinate on the pixel grid, 1 px edges.
        defs, body = _detailed(glyph, "translate(0 0)", _look()[2], snap=(factor, offset), mode=mode)
    else:
        transform = f"translate({_num(offset)} {_num(offset)}) scale({_num(factor)})"
        defs, body = _detailed(glyph, transform, mode=mode)
    body = _deepen(body, mode)
    if mode == "dark":
        # Lines black on light themes, light on dark ones (the tree line).
        body = _DARK_LIGHT.sub(r'<path\1stroke="#c9ced4"\2/>', body)
    parts = [open_, defs]
    if not badge:
        parts += [body, "</svg>"]
        return "".join(parts)
    disc = badge in COLOR_BADGE_MARKS
    if disc:
        center, hole = _badge_hole(size)
    else:
        center, radius = _snap_circle(BADGE_CENTER * px, BADGE_RADIUS * px)
        hole = radius + max(1, round(BADGE_GAP * px))
    parts += [_badge_mask(center, hole, size), f'<g mask="url(#b)">{body}</g>']
    if disc:
        parts.append(_disc_badge(COLOR_BADGE_MARKS[badge], mode, size))
    elif layer == "all":
        fill = danger if badge == "x" else accent
        parts.append(f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(radius)}" fill="{fill}"/>')
    parts.append("</svg>")
    return "".join(parts)


# How the paths of COLOR_GLYPHS are named for _glyph_paths.
COLOR_PREFIX = "color:"
# Drawings lying wholly at 45 degrees (the hammer) are not snapped to the
# pixel grid: moving each corner onto it bent their edges (a pale near-
# vertical column down the hammer head's side); exact diagonals are
# smoothed evenly instead.
# The styling brush (45 degrees, curved) too: snapped, its sides came out
# lumpy, every pixel showing.
UNSNAPPED = frozenset(("tool", "chevrons-down", "chevrons-up", "barrier-block", "brush", "palette"))
# Colourful lines: square ends and sharp joins since 1.6 (round ends and
# joins cut at a miter of 2 looked soft); a line ending on a pixel centre
# then ends on a pixel edge.
COLOR_STROKE = 'stroke-linecap="square" stroke-linejoin="miter" stroke-miterlimit="4"'
# Glyphs whose Tabler drawing leaves a corner to a symbol (an arrow, a gear,
# a check): drawn whole with a disc badge instead, in the Colourful style
# (the other styles keep the Tabler drawing). A badge on the spec itself
# wins over the glyph's own. Project Properties (file-settings) keeps its
# page with the gear on it: a blue dot said nothing about settings.
COLOR_BADGED = {
    # Styling (Style Manager, Symbology, Layer Styling, colours): the brush,
    # clearer than a palette's curved board at icon sizes.
    "palette": "brush",
    "database-plus": "database+plus", "database-cog": "database+cog",
    "database-export": "database+out", "database-import": "database+down",
    "world-download": "world+down", "world-share": "world+out", "world-cog": "world+cog",
    "world-search": "world+search",
    "eye-check": "eye+check", "eye-minus": "eye+minus", "eye-x": "eye+x",
    "shield-check": "shield+check", "clock-play": "clock+play",
    "file-export": "file+out", "file-import": "file+down", "file-x": "file+x",
    "pencil-cog": "pencil+cog", "pencil-bolt": "pencil+bolt", "pencil-cancel": "pencil+x",
    "photo-down": "photo+down", "map-pin-search": "map-pin+search",
    "pointer-plus": "pointer+plus", "pointer-minus": "pointer+minus",
    "cloud-download": "cloud+down", "cloud-upload": "cloud+up", "table-options": "table+cog",
    "filter-code": "filter+expr",
}


def _color_spec(spec):
    """(glyph, badge) of a spec as the Colourful style draws it."""
    glyph, _, badge = spec.partition("+")
    # Specs drawn whole by studio_pxicons (a chain with its own arrow).
    if spec in PX_SPEC_OWN:
        return PX_SPEC_OWN[spec], ""
    # Exact drawings (studio_pixel) draw their own arrows, no badge.
    if glyph in COLOR_BADGED and glyph not in PIXEL_EXACT:
        glyph, _, own = COLOR_BADGED[glyph].partition("+")
        badge = badge or own
    return glyph, badge


# Marks (class "mark": a zoom plus or minus) are drawn MARK_GROW-th of the
# icon wide in whole pixels with square ends, the centre snapped once so
# every arm has the same length; dots (class "dot") are DOT_PX squares;
# discs (class "disc") filled circles with a whole-pixel box; bold strokes
# and dots (class "bold", "bolddot": the About i) are solid bars and
# squares at least 2 px wide.
MARK_GROW, DOT_PX = 20, 2


def _mark_drawer(size, place):
    """draw(segments, kind) -> (path data, width) for marks, dots and discs
    of an icon of `size` px whose units `place` maps to pixels."""
    unit = place(1, 0)[0] - place(0, 0)[0]

    def draw(segments, kind):
        if kind == "disc":
            left, top, right, bottom = _extent(segments)
            (x1, y1), (x2, y2) = place(left, top), place(right, bottom)
            dia = max(2, round(2.6 * unit + 0.4))
            off = 0.5 if dia % 2 else 0.0
            cx = math.floor((x1 + x2) / 2 - off + 0.5) + off
            cy = math.floor((y1 + y2) / 2 - off + 0.5) + off
            r = _num(dia / 2)
            return f"M{_num(cx - dia / 2)} {_num(cy)}a{r} {r} 0 1 0 {dia} 0a{r} {r} 0 1 0 -{dia} 0z", dia
        if kind in ("bold", "bolddot"):
            w = max(2, round(size / 11))
            off = 0.5 if w % 2 else 0.0
            (x1, y1), (x2, y2) = place(*segments[0][1:3]), place(*segments[-1][-2:])
            cx = math.floor((x1 + x2) / 2 - off + 0.5) + off
            if kind == "bolddot":
                cy = math.floor(y1 - off + 0.5) + off
                return f"M{_num(cx - w / 2)} {_num(cy - w / 2)}h{w}v{w}h-{w}z", w
            top, bottom = round(min(y1, y2)), round(max(y1, y2))
            return f"M{_num(cx - w / 2)} {top}h{w}V{bottom}h-{w}z", w
        w = max(1, round(size / MARK_GROW)) if kind == "mark" else DOT_PX
        off = 0.5 if w % 2 else 0.0

        def sn(v):
            return math.floor(v - off + 0.5) + off
        d = []
        for sub, _closed in _subpaths(segments):
            (x1, y1), (x2, y2) = place(*sub[0][1:3]), place(*sub[-1][-2:])
            cx, cy = sn((x1 + x2) / 2), sn((y1 + y2) / 2)
            hx, hy = round(abs(x2 - x1) / 2), round(abs(y2 - y1) / 2)
            if kind == "dot":
                d.append(f"M{_num(cx - w / 2)} {_num(cy - w / 2)}h{w}v{w}h-{w}z")
            else:
                d.append(f"M{_num(cx - hx)} {_num(cy - hy)}L{_num(cx + hx)} {_num(cy + hy)}")
        return "".join(d), w
    return draw
# Rounded corners up to this radius (units) are drawn square in Colourful
# icons; larger arcs (circles, curves) keep their shape.
SQUARE_RADIUS = 3.6


def _square_corners(segments):
    """Segments with every small rounded corner (a quarter arc) turned into
    a right angle: two straight lines meeting where the arc's tangents do."""
    out = []
    here = start = (12.0, 12.0)
    for segment in segments:
        if segment[0] == "A":
            rx, ry, _rotation, large, sweep, x, y = segment[1:8]
            if rx <= SQUARE_RADIUS and _arc_kind(rx, ry, x - here[0], y - here[1]) == "quarter":
                points = _arc_points(*here, rx, ry, large, sweep, x, y, steps=4)
                mx, my = points[len(points) // 2]
                # Of the two corners of the arc's box, the one it bulges to.
                a, b = (x, here[1]), (here[0], y)
                corner = a if (a[0] - mx) ** 2 + (a[1] - my) ** 2 < (b[0] - mx) ** 2 + (b[1] - my) ** 2 else b
                out += [("L", *corner), ("L", x, y)]
                here = (x, y)
                continue
        out.append(segment)
        if segment[0] == "Z":
            here = start
        else:
            here = (segment[-2], segment[-1])
            if segment[0] == "M":
                start = here
    return tuple(out)


@functools.lru_cache(maxsize=None)
def _color_paths(glyph):
    """The paths of a glyph's Colourful drawing: its own (COLOR_GLYPHS) or
    the line drawing, with square corners."""
    name = COLOR_PREFIX + glyph if glyph in COLOR_GLYPHS else glyph
    return tuple((_square_corners(segments), attrs) for segments, attrs in _glyph_paths(name))


@functools.lru_cache(maxsize=None)
def _color_reach(glyph):
    return _paths_reach(_color_paths(glyph))


# Since 1.6 the outline of every filled shape, and every detail drawn on a
# fill, is 1 px and dark: sharp and clear on light bodies, like the
# database's thin edge. Its looks:
#   crisp:  pure black;
#   medium: a deep shade of each object's own colour, 65 percent of the
#           way to black (Colourful icons);
#   soft:   each object's own edge colour, only 20 percent of the way to
#           black;
#   pro:    Colourful Pro (studio_pro): drawn crisp, then given outlines in
#           each object's own colour, soft fills and sharp shading.
OUTLINE = "#000000"
OUTLINE_STYLES = ("crisp", "medium", "soft", "pro")
DEFAULT_OUTLINE = "medium"
PRO_OUTLINE = "pro"
# The look of Colourful Pro's scalable fallback (render_icon_color).
PRO_FALLBACK = "soft"
# Colourful Pro drawings with lighter outlines at every size (their small
# shapes turned dark when small): the photo and the model.
PRO_BRIGHT = frozenset(("photo", "sitemap"))
# ---- Colourful Pro drawings with real letters ------------------------------
# Drawn as SVG at the icon's pixel size (Colourful Pro adds its outlines and
# shading): letters in the bundled Inter SemiBold, the plugin registers it.
_FONT = 'font-family="Inter" font-weight="600"'


def _pro_svg(px, body, grid=24):
    """An SVG of `px` pixels drawing `body` in a `grid` unit square, its
    lines one device pixel wide."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 {grid} {grid}" '
            f'stroke-width="{grid / px:.4f}" stroke-linejoin="round">{body}</svg>')


# Tags: a band across the middle (TAG_TOP, TAG_HEIGHT units), leaving the
# lower right corner to a badge dot; letters as large as fit its width
# (TAG_WIDTH units of TAG_FONT_MAX at most), from the letters' widths in
# Inter SemiBold (em): wide, narrow, the rest.
TAG_TOP, TAG_HEIGHT, TAG_WIDTH, TAG_FONT_MAX = 8, 9.5, 18.5, 10.5
# The band's sides: narrower than the drum and the globe, which show
# beside it.
TAG_LEFT, TAG_RIGHT = 2.5, 21.5
_WIDE, _NARROW = {"W": 0.98, "M": 0.86, "H": 0.74, "O": 0.78}, {"I": 0.3, "/": 0.4, ".": 0.3, "1": 0.45}


# A tag's colour darkened (in steps of TAG_STEP towards black) until its
# white letters have TAG_CONTRAST:1 contrast at least (4.5:1 or more once
# shaded).
TAG_CONTRAST, TAG_STEP = 5.0, 0.04
# Type tags in one even colour (no Colourful Pro shadow across them), so
# their white letters read crisp.
FLAT_TAGS = True


@functools.lru_cache(maxsize=None)
def _tag_colour(colour):
    for step in range(25):
        darker = _mix(colour, "#000000", step * TAG_STEP)
        if _contrast(darker, "#ffffff") >= TAG_CONTRAST:
            return darker
    return darker


@functools.lru_cache(maxsize=None)
def _glyph_box(char):
    """(advance, ink left, ink width) of a letter in Inter SemiBold (em),
    measured by Qt once; from the rough table when Qt or the font is not
    at hand."""
    try:
        from qgis.PyQt.QtGui import QFont, QFontMetricsF  # pylint: disable=import-outside-toplevel
        font = QFont("Inter")
        font.setPixelSize(100)
        font.setWeight(QFont.Weight.DemiBold)
        metrics = QFontMetricsF(font)
        advance, ink = metrics.horizontalAdvance(char) / 100, metrics.tightBoundingRect(char)
        if 0.1 < advance < 1.5 and ink.width() > 0:
            return advance, ink.left() / 100, ink.width() / 100
    except Exception:  # noqa: BLE001  pylint: disable=broad-except
        pass
    advance = _WIDE.get(char, _NARROW.get(char, 0.68))
    return advance, 0.06, advance - 0.12


def _tag_band(label, colour, px, top=TAG_TOP, height=TAG_HEIGHT, sides=(TAG_LEFT, TAG_RIGHT),
              text_width=TAG_WIDTH, font_max=TAG_FONT_MAX, gap=None):
    """A coloured tag across the whole square from `top`, its label in
    white letters as large as fits (drawn by Qt at the icon's own size,
    clear at every size, as in the ribbon)."""
    letters = label.replace("&lt;", "<").replace("&gt;", ">")
    colour = _tag_colour(colour)
    left, right = sides
    flat = ' data-flat="1"' if FLAT_TAGS else ""
    band = (f'<rect x="{left}" y="{top}" width="{right - left}" height="{height}" rx="1.5" '
            f'fill="{colour}" stroke="#000000"{flat}/>')
    if gap is not None:
        # Each letter placed on its own by its ink (not its advance, whose
        # side bearings left wide gaps), `gap` em apart, as large as the
        # tag allows (QtSvg has no letter-spacing).
        boxes = [_glyph_box(c) for c in letters]
        span = sum(ink for _a, _l, ink in boxes) + gap * (len(boxes) - 1)
        font = round(min(font_max, text_width / span), 2)
        if len(boxes) > 1 and font * span < text_width:
            # Letters already at their largest (ZIP, PG): the tag's spare
            # width goes between them, up to 0.12 em more (one pixel apart,
            # rounded to pixels they touched).
            extra = min((text_width / font - span) / (len(boxes) - 1), 0.12)
            gap += extra
            span += extra * (len(boxes) - 1)
        baseline = top + height / 2 + 0.36 * font
        x = 12 - font * span / 2
        parts = []
        for char, (advance, left_ink, ink) in zip(letters, boxes):
            shown = char.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            # A middle-anchored letter's ink starts at x - advance / 2 + its ink left.
            centre = x + font * (advance / 2 - left_ink)
            parts.append(f'<text x="{centre:.2f}" y="{baseline:.2f}" text-anchor="middle" '
                         f'font-size="{font}" {_FONT} fill="#ffffff" stroke="none">{shown}</text>')
            x += font * (ink + gap)
        return band + "".join(parts)
    width = sum(_WIDE.get(c, _NARROW.get(c, 0.68)) for c in letters)
    font = round(min(font_max, text_width / width), 2)
    return (band + f'<text x="12" y="{top + height / 2 + 0.36 * font:.2f}" text-anchor="middle" font-size="{font}" '
            f'{_FONT} fill="#ffffff" stroke="none">{label}</text>')


# ---- Types: databases, web services, files ---------------------------------
# A plain shape says what kind of thing it is (a pale blue database or
# globe, a white page), a tag in the type's colour across it its name in
# white letters, the same colour for the same type everywhere. Every size
# has the tag: panels and the ribbon are 20 px and larger.
TYPE_COLOURS = {"blue": "#3f73a8", "red": "#d0584a", "orange": "#d98a2b", "teal": "#2a9494", "green": "#4f9a4f",
                "purple": "#8462bd"}
# The plain shapes under a tag: a pale blue database or globe (body, lid).
PLAIN_BLUE, PLAIN_BLUE_LIGHT = "#a3c4eb", "#dbe8f7"
# A web service globe's meridians and parallels.
GLOBE_GRID = "#5b8cc6"
# The icon's final size while its drawing is made (drawings are made a
# little larger, then cropped, so their px is not it): per thread.
_ICON_TARGET = threading.local()


def _page_tag(label, colour):
    """A file: a white page, its fold and a text line, a tag in its type's
    colour with its short name."""
    colour = TYPE_COLOURS[colour]

    def draw(px, mode):  # pylint: disable=unused-argument
        return _pro_svg(px, '<path d="M3.5 .5H15.5L20.5 5.5V23.5H3.5Z" fill="#ffffff" stroke="#000000"/>'
                            '<path d="M15.5 .5V5.5H20.5Z" fill="#dfe4ea" stroke="#000000"/>'
                            '<path d="M6.5 20.5H17.5" fill="none" stroke="#000000"/>'
                        + _store_tag(label, colour, px))
    return draw


def _html(px, mode):  # pylint: disable=unused-argument
    return _pro_svg(px, f'<text x="12" y="15.6" text-anchor="middle" font-size="7.2" {_FONT} fill="#c5672a" '
                        'stroke="none">HTML</text>')


def _numbers(px, mode):
    return _pro_svg(px, f'<text x="12" y="16" text-anchor="middle" font-size="10.5" {_FONT} '
                        f'fill="{THEME_INK.get(mode, THEME_INK["light"])}" stroke="none">123</text>')


# The letters a, b, c of a label: their advance widths in Inter SemiBold
# (em) and the extra gap between them (em), each letter placed on its own
# (QtSvg has no letter-spacing).
_ABC_WIDTHS, _ABC_GAP = (0.575, 0.61, 0.54), 0.09


def _abc(cx, baseline, size, fill, gap=_ABC_GAP):
    """"abc" centred on `cx`, its letters a little apart."""
    widths = [w * size for w in _ABC_WIDTHS]
    gap = gap * size
    x = cx - (sum(widths) + 2 * gap) / 2
    parts = []
    for letter, width in zip("abc", widths):
        parts.append(f'<text x="{x + width / 2:.2f}" y="{baseline}" text-anchor="middle" font-size="{size}" '
                     f'{_FONT} fill="{fill}" stroke="none">{letter}</text>')
        x += width + gap
    return "".join(parts)


def _label_abc(px, mode):  # pylint: disable=unused-argument
    """A label: a tall yellow tag, abc centred on it, letters apart."""
    return _pro_svg(px, '<path d="M.5 3H18L23.5 12L18 21H.5Z" fill="#eccc78" stroke="#000000"/>'
                    + _abc(10.9, 15.8, 10.4, "#26292d", gap=0.05))


def _browser_www(px, mode):  # pylint: disable=unused-argument
    """QGIS Home Page: a white browser window, its pale blue title bar, a
    blue WWW tag."""
    return _pro_svg(px, '<rect x="1.5" y="2.5" width="21" height="19" rx="1" fill="#ffffff" stroke="#000000"/>'
                        f'<rect x="1.5" y="2.5" width="21" height="4" fill="{PLAIN_BLUE}" stroke="#000000"/>'
                    + _tag_band("WWW", TYPE_COLOURS["blue"], px, 9.5, 9.5))


def _annotation(px, mode):  # pylint: disable=unused-argument
    """Annotation layer: a white callout card (a pale blue title bar,
    lines of text), its tail pinned to a red point on the map."""
    return _pro_svg(px, '<path d="M6.5 1.5H22.5V14.5H13L6 20.5L9 14.5H6.5Z" fill="#ffffff" stroke="#000000"/>'
                        '<path d="M6.5 1.5H22.5V4.5H6.5Z" fill="#a3c4eb" stroke="#000000"/>'
                        '<path d="M9 8H20M9 11H16.5" fill="none" stroke="#5d6874"/>'
                        '<circle cx="4" cy="20.5" r="2.5" fill="#d9534a" stroke="#000000"/>')


def _label_tag(fill, letters="#26292d"):
    """A label tag in the upper half (the lower right left to a sign)."""
    return (f'<path d="M1 1.5H17L21.5 8L17 14.5H1Z" fill="{fill}" stroke="#000000"/>'
            + _abc(10, 10.8, 8, letters))


def _label_eye(px, mode):  # pylint: disable=unused-argument
    """Show/Hide Labels: the label and an eye."""
    return _pro_svg(px, _label_tag("#eccc78")
                    + '<path d="M8.5 18Q15.5 10.5 22.5 18Q15.5 25.5 8.5 18Z" fill="#ffffff" stroke="#000000"/>'
                    '<circle cx="15.5" cy="18" r="2.8" fill="#2f6fb5" stroke="#000000"/>')


def _label_unplaced(px, mode):  # pylint: disable=unused-argument
    """Show Unplaced Labels: the label red with white letters (QGIS draws
    them red; the red of the type tags, 5:1 for white), a dashed frame
    where it found no room."""
    return _pro_svg(px, '<path d="M8.5 13.5H22.5V22.5H8.5Z" fill="none" stroke="#d9534a" stroke-dasharray="2 1.5"/>'
                    + _label_tag(_tag_colour(TYPE_COLOURS["red"]), "#ffffff"))


# Text annotations, drawn like the other annotation items: the text (a
# blue A) where their callout sits, the item it follows below.
_TEXT_A = '<text x="17" y="12.3" text-anchor="middle" font-size="14" {font} fill="#2f6fb5" stroke="none">A</text>'


def _text_anno(item):
    def draw(px, mode):  # pylint: disable=unused-argument
        return _pro_svg(px, item + _TEXT_A.format(font=_FONT))
    return draw


# ---- v1.7: symbols as real letters, GIS drawings ---------------------------
def _letters(text, size, y, fill, x=12, style=""):
    """Letters centred on x; `text` may hold <tspan>s of their own colour."""
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-size="{size}" {_FONT} {style}fill="{fill}" '
            f'stroke="none">{text}</text>')


def _sign(shape, text, size, y, fill="#ffffff"):
    """A sign: a filled shape and its mark in letters (? ! i)."""
    def draw(px, mode):  # pylint: disable=unused-argument
        return _pro_svg(px, shape + _letters(text, size, y, fill))
    return draw


# Signs: a bright blue (the darker #3d7cc4 read heavy).
SIGN_BLUE = "#4f92dc"
_CIRCLE = f'<circle cx="12" cy="12" r="10.5" fill="{SIGN_BLUE}" stroke="#000000"/>'


def _text_only(text, size, y, fill, style=""):
    """Letters alone (fx, {}, %): coloured, the theme's ink for "ink"."""
    def draw(px, mode):
        colour = THEME_INK.get(mode, THEME_INK["light"]) if fill == "ink" else fill
        return _pro_svg(px, _letters(text, size, y, colour, style=style))
    return draw


def _panel(text, panel, colour, size=9):
    """An editor or console: a dark panel, its text in a bright colour."""
    def draw(px, mode):  # pylint: disable=unused-argument
        return _pro_svg(px, f'<rect x="1.5" y="3.5" width="21" height="17" rx="1.5" fill="{panel}" stroke="#000000"/>'
                            f'<rect x="1.5" y="3.5" width="21" height="3" fill="#8b96a3" stroke="#000000"/>'
                            + _letters(text, size, 17.2, colour))
    return draw


def _tag(text, colour):
    """A coloured tag across the square, its label in white letters."""
    def draw(px, mode):  # pylint: disable=unused-argument
        return _pro_svg(px, _tag_band(text, colour, px, 6, 12))
    return draw


# Databases and web services, drawn like the files: a plain shape behind (a
# pale blue database or globe, narrower than the tag so the tag stands out
# past its sides, as a tag does on a page) and the tag in the type's colour
# with its short name (letters, no vendor logos: those are trademarks). Both
# fill the square (they read small in the Browser at 20 px when they did
# not): the shape from the top edge down, the tag the full width and low
# (STORE_TAG_TOP), leaving the lid of the database and the dome of the
# globe in view, so the kind reads at a glance.
# 1.12.2026 (user): the tag across the middle of the shape, the shape in
# view above and below it; the files' tags the same (full width).
# The shapes reach the square's top and bottom, the tag its sides, so
# all is as large as the icon allows.
STORE_TAG_TOP, STORE_TAG_HEIGHT, STORE_TAG_SIDES = 9, 14.5, (0.5, 23.5)
STORE_TEXT_WIDTH, STORE_FONT_MAX = 21.5, 14
# The gap between a tag's letters (em): they fill the tag, a little apart.
STORE_LETTER_GAP = 0.07  # room for letters rounded to whole pixels


def _store_tag(label, colour, px):
    return _tag_band(label, colour, px, STORE_TAG_TOP, STORE_TAG_HEIGHT, STORE_TAG_SIDES,
                     STORE_TEXT_WIDTH, STORE_FONT_MAX, STORE_LETTER_GAP)


def _database_tag(label, colour):
    """A database provider: a pale blue database (lid, a ring) behind a tag
    with its short name."""
    colour = TYPE_COLOURS[colour]

    def draw(px, mode):  # pylint: disable=unused-argument
        # A slimmer drum (the tag stands out past its sides), its top and
        # bottom as far from the icon's middle, where the tag is.
        # Its lid whole above the tag (the tag covered its lower half).
        return _pro_svg(px, f'<path d="M3.5 3V21A8.5 2.5 0 0 0 20.5 21V3" fill="{PLAIN_BLUE}" stroke="#000000"/>'
                            f'<ellipse cx="12" cy="3" rx="8.5" ry="2.5" fill="{PLAIN_BLUE_LIGHT}" stroke="#000000"/>'
                        + _store_tag(label, colour, px))
    return draw


def _globe_tag(label, colour):
    """A web service: a pale blue globe (meridians, parallels) behind a tag
    with the service's name."""
    colour = TYPE_COLOURS[colour]

    def draw(px, mode):  # pylint: disable=unused-argument
        # Centred on the icon's middle (the tag's); meridians and parallels
        # in a mid blue (near black read heavy).
        # As wide as the drum and the page (narrower than the tag), its
        # dome above the tag; three meridians well apart.
        return _pro_svg(px, f'<circle cx="12" cy="9" r="8.5" fill="{PLAIN_BLUE}" stroke="#000000"/>'
                            f'<path d="M12 .5C6.5 3.5 6.5 14.5 12 17.5M12 .5C17.5 3.5 17.5 14.5 12 17.5M12 .5V17.5" '
                            f'fill="none" stroke="{GLOBE_GRID}"/>'
                        + _store_tag(label, colour, px))
    return draw


# A small calculator in the lower right corner (the calculators' tool).
_CALC = ('<rect x="13.5" y="10.5" width="9" height="12" rx="1" fill="#5d6874" stroke="#000000"/>'
         '<rect x="15" y="12" width="6" height="3" fill="#d6ead2" stroke="none"/>'
         + "".join(f'<rect x="{x}" y="{y}" width="2" height="1.6" fill="#eef1f4" stroke="none"/>'
                   for y in (16.6, 19.4) for x in (15.5, 18.5)))
# A raster's cells: a colour ramp from water blue to hot red.
_RAMP = ("#2b83ba", "#7fbfd4", "#abdda4", "#ffffbf", "#fdc274", "#f08a4b", "#d7191c")


def _raster_cells(x0, y0, width, cells, px):
    """A raster: `cells` x `cells` coloured cells on whole device pixels of
    a `px` pixel drawing, 1 px white lines between them (a grid of
    smoothed lines between pixels blurred grey at small sizes). From 20 px
    down a cell fewer each way (the flat look: busy small icons simpler)."""
    if (getattr(_ICON_TARGET, "size", None) or px) <= 20 and cells > 2:
        cells -= 1
    unit = 24 / px
    first, last = round(x0 / unit), round((x0 + width) / unit)
    top = round(y0 / unit)
    edges = [round(first + k * (last - first) / cells) for k in range(cells + 1)]
    rows = [top + e - first for e in edges]
    parts = [f'<rect x="{edges[i] * unit:.4f}" y="{rows[j] * unit:.4f}" width="{(edges[i + 1] - edges[i]) * unit:.4f}" '
             f'height="{(rows[j + 1] - rows[j]) * unit:.4f}" '
             f'fill="{_RAMP[round((i + j) * (len(_RAMP) - 1) / (2 * cells - 2))]}" stroke="none"/>'
             for j in range(cells) for i in range(cells)]
    lines = "".join(f'M{(edges[k] + .5) * unit:.4f} {rows[0] * unit:.4f}V{rows[-1] * unit:.4f}'
                    f'M{edges[0] * unit:.4f} {(rows[k] + .5) * unit:.4f}H{edges[-1] * unit:.4f}'
                    for k in range(1, cells))
    parts.append(f'<path d="{lines}" fill="none" stroke="#ffffff"/>')
    parts.append(f'<rect x="{(edges[0] + .5) * unit:.4f}" y="{(rows[0] + .5) * unit:.4f}" '
                 f'width="{(edges[-1] - edges[0] - 1) * unit:.4f}" height="{(rows[-1] - rows[0] - 1) * unit:.4f}" '
                 'fill="none" stroke="#000000"/>')
    return "".join(parts)


def _mesh(points, triangles, colours, px):
    """A mesh (TIN): its triangles shaded, the edges they share as thin
    white lines (dark ones read heavy), the outer edge outlined; a dot on
    every vertex from 24 px (smaller, they turned into blobs)."""
    def segment(a, b):
        return f"M{points[a][0]} {points[a][1]}L{points[b][0]} {points[b][1]}"
    counts = {}
    for tri in triangles:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            key = (min(a, b), max(a, b))
            counts[key] = counts.get(key, 0) + 1
    parts = [f'<path d="M{points[a][0]} {points[a][1]}L{points[b][0]} {points[b][1]}L{points[c][0]} {points[c][1]}Z" '
             f'fill="{colour}" stroke="none"/>' for (a, b, c), colour in zip(triangles, colours)]
    inner = "".join(segment(a, b) for (a, b), n in counts.items() if n > 1)
    outer = "".join(segment(a, b) for (a, b), n in counts.items() if n == 1)
    parts.append(f'<path d="{inner}" fill="none" stroke="#ffffff" stroke-linecap="round"/>')
    parts.append(f'<path d="{outer}" fill="none" stroke="#000000" stroke-linejoin="round"/>')
    if (getattr(_ICON_TARGET, "size", None) or px) >= 24:
        parts += [f'<circle cx="{x}" cy="{y}" r="1" fill="#26292d" stroke="none"/>' for x, y in points]
    return "".join(parts)


_MESH_GREENS = ("#7fb8e0", "#a9d79a", "#5b9bd0", "#cde6a6", "#8cc9a9")


def _vector_layer(px, mode):  # pylint: disable=unused-argument
    """Vector data: a polygon (its vertices marked), a line and a small
    point in the corner, clear of both."""
    polygon = ((1.5, 8), (9, 1.5), (16, 5.5), (13.5, 14.5), (3.5, 14))
    line = ((2.5, 21.5), (9, 17.5), (15, 20), (22.5, 12.5))
    d = "M" + "L".join(f"{x} {y}" for x, y in polygon) + "Z"
    return _pro_svg(px, f'<path d="{d}" fill="{_GREEN_FILL}" stroke="#000000"/>'
                    + "".join(f'<rect x="{x - 1.4}" y="{y - 1.4}" width="2.8" height="2.8" fill="#ffffff" '
                              'stroke="#000000"/>' for x, y in polygon)
                    + '<path d="M' + "L".join(f"{x} {y}" for x, y in line) + '" fill="none" stroke="#2f6fb5" '
                    'stroke-linecap="round" stroke-linejoin="round"/>'
                    + "".join(f'<circle cx="{x}" cy="{y}" r="1.5" fill="#2f6fb5" stroke="none"/>' for x, y in line)
                    + '<circle cx="21.5" cy="3" r="2" fill="#d9534a" stroke="#000000"/>')


def _raster_grid(px, mode):  # pylint: disable=unused-argument
    return _pro_svg(px, _raster_cells(1.5, 1.5, 21, 4, px))


def _mesh_tin(px, mode):  # pylint: disable=unused-argument
    points = ((1.5, 14), (9, 1.5), (22.5, 4), (13, 12), (6, 22.5), (20, 21))
    return _pro_svg(px, _mesh(points, ((0, 1, 3), (1, 2, 3), (0, 3, 4), (3, 2, 5), (4, 3, 5)), _MESH_GREENS, px))


def _calc_raster(px, mode):  # pylint: disable=unused-argument
    return _pro_svg(px, _raster_cells(1.5, 1.5, 15, 3, px) + _CALC)


def _calc_mesh(px, mode):  # pylint: disable=unused-argument
    points = ((1.5, 10), (7.5, 1.5), (18, 2.5), (11.5, 9), (2, 21), (10.5, 18.5))
    return _pro_svg(px, _mesh(points, ((0, 1, 3), (1, 2, 3), (0, 3, 5), (0, 5, 4)), _MESH_GREENS, px) + _CALC)


def _calc_field(px, mode):  # pylint: disable=unused-argument
    """Field Calculator: an attribute table and the calculator."""
    return _pro_svg(px, '<rect x="1.5" y="2.5" width="16" height="15" fill="#ffffff" stroke="#000000"/>'
                        '<rect x="1.5" y="2.5" width="16" height="4" fill="#6193c9" stroke="#000000"/>'
                        '<path d="M1.5 10.5H13.5M1.5 14H13.5M7.5 6.5V17.5" fill="none" stroke="#000000"/>'
                        + _CALC)


# ---- GIS drawings (v1.7) ----------------------------------------------------
# One sober language for features, as on the raster, mesh and keyboard
# drawings: polygons in a muted sage (_GREEN_FILL; pale: _PALE_GREEN), lines
# deep blue, vertices small white squares (_vertex), the one point a tool
# is about (a snap, a centroid, a crossing) amber (_dot), guides and ghosts
# dashed slate (_ghost), callouts white cards. Red is kept for map markers.
_BLUE_LINE, _GREEN_FILL, _RED, _YELLOW = "#2f6fb5", "#a7c19a", "#d9534a", "#f2cf63"
_PALE_BLUE, _PALE_GREEN = "#a3c4eb", "#d6e3cd"
_AMBER, _SLATE, _GHOST = "#e3922f", "#5d6874", "#7d8792"


def _dot(x, y, r=2.2, fill=_AMBER):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="#000000"/>'


def _vertex(x, y, size=3.2, fill="#ffffff"):
    """A vertex: a small square."""
    return (f'<rect x="{x - size / 2}" y="{y - size / 2}" width="{size}" height="{size}" fill="{fill}" '
            'stroke="#000000"/>')


def _ghost(d):
    """Where a feature was (or a guide): dashed slate."""
    return f'<path d="{d}" fill="none" stroke="{_GHOST}" stroke-dasharray="1.6 1.2"/>'


def _drawn(body):
    """A PRO_DRAWN drawing of a fixed SVG body (24 unit grid)."""
    def draw(px, mode):  # pylint: disable=unused-argument
        return _pro_svg(px, body() if callable(body) else body)
    return draw


# Annotation items: a white callout card over the item drawn.
_CALLOUT = ('<path d="M10.5 1.5H22.5V10.5H16.5L13.5 13.5V10.5H10.5Z" fill="#ffffff" stroke="#000000"/>'
            f'<path d="M12.5 4.5H20.5M12.5 7.5H18" fill="none" stroke="{_SLATE}"/>')
_ANNO_LINE = _CALLOUT + (f'<path d="M2 21.5L6 15L10 18.5L13.5 14" fill="none" stroke="{_BLUE_LINE}" '
                         'stroke-linejoin="round"/>' + _vertex(2.5, 21, 2.6) + _vertex(13.5, 14, 2.6))
_ANNO_POLYGON = _CALLOUT + f'<path d="M1.5 14L7 11.5L12 15L10 21.5L3 22.5Z" fill="{_GREEN_FILL}" stroke="#000000"/>'
_ANNO_MARKER = _CALLOUT + (f'<path d="M5.5 22.5C5.5 22.5 1.5 18 1.5 15.5A4 4 0 0 1 9.5 15.5C9.5 18 5.5 22.5 5.5 22.5Z" '
                           f'fill="{_RED}" stroke="#000000"/><circle cx="5.5" cy="15.5" r="1.4" fill="#ffffff" '
                           'stroke="none"/>')

# Two lines crossing, the crossing point marked.
_INTERSECTION = (f'<path d="M2 5.5L22 18.5M2 18.5L22 5.5" fill="none" stroke="{_BLUE_LINE}"/>'
                 + _dot(12, 12, 3))
# Clip: a polygon (dashed where it is cut away) filled inside the clip
# square only.
_CLIP = ('<path d="M1.5 9L9 1.5L19 4L22.5 15L14 22.5L4 19Z" fill="none" stroke="#7d8792" stroke-dasharray="2 1.5"/>'
         f'<path d="M20.3 8L22.5 15L14 22.5L8 20.4V8Z" fill="{_GREEN_FILL}" stroke="#000000"/>'
         f'<path d="M8 8H22.5V22.5H8Z" fill="none" stroke="{_SLATE}" stroke-dasharray="2.5 1.5"/>')
# A polygon with a ring (hole): a land parcel with a lake-shaped hole in
# its middle, large enough to read as a ring at a glance.
_RING = (f'<path d="M3 5L11.5 1.5L21 4L22.5 13.5L18 21.5L7 22.5L1.5 15ZM9 8.5L14.5 7.5L17 12L14 16.5L8.5 15.5L7 11.5Z" '
         f'fill="{_GREEN_FILL}" fill-rule="evenodd" stroke="#000000"/>')
# Inverted polygons: the area outside the polygon shaded.
_INVERTED = ('<path d="M1.5 1.5H22.5V22.5H1.5ZM6 8L12 4L19 8L17 18L8 19Z" fill="#8aa9c9" fill-rule="evenodd" '
             'stroke="#000000"/>')
# Vector tiles: a 2x2 tile frame, a polygon and a line across it.
_VECTOR_TILES = ('<rect x="1.5" y="1.5" width="21" height="21" fill="#e6eef6" stroke="#000000"/>'
                 '<path d="M12 1.5V22.5M1.5 12H22.5" fill="none" stroke="#9aa5b1"/>'
                 f'<path d="M3.5 14.5L8 11L13.5 14L11.5 20L4.5 20.5Z" fill="{_GREEN_FILL}" stroke="#000000"/>'
                 f'<path d="M3 5.5L9 8L15 4L20.5 9.5L18.5 18.5" fill="none" stroke="{_BLUE_LINE}" '
                 'stroke-linecap="round" stroke-linejoin="round"/>')
# Symmetrical difference: two squares, their overlap empty.
_SYMDIFF = ('<path d="M1.5 1.5H15.5V15.5H1.5ZM8.5 8.5H22.5V22.5H8.5Z" fill="#7fb0e0" fill-rule="evenodd" '
            'stroke="#000000"/>')
# Dissolve: two polygons become one, their shared border dashed.
_DISSOLVE = (f'<path d="M1.5 4L12 1.5L22.5 5L21 20L11 22.5L2 18Z" fill="{_GREEN_FILL}" stroke="#000000"/>'
             '<path d="M12 1.5L11 22.5" fill="none" stroke="#ffffff" stroke-dasharray="2 1.5"/>')
# Buffer: a line and the zone around it.
_BUFFER = (f'<path d="M9.2 21.2L21.2 9.2A4.5 4.5 0 0 0 14.8 2.8L2.8 14.8A4.5 4.5 0 0 0 9.2 21.2Z" fill="#cfe2f5" '
           'stroke="#000000"/>'
           f'<path d="M6 18L18 6" fill="none" stroke="{_BLUE_LINE}"/>' + _vertex(6, 18, 2.8)
           + _vertex(18, 6, 2.8))
# Invert selection: a selected and an unselected shape, swapping.
_INVERT = (f'<rect x="1.5" y="8" width="9" height="9" fill="{_YELLOW}" stroke="#000000"/>'
           f'<rect x="13.5" y="8" width="9" height="9" fill="#ffffff" stroke="{_SLATE}" stroke-dasharray="2 1.5"/>'
           '<path d="M6 5.5C8 2 16 2 18 5.5M16 3.5L18 5.5L19.5 3M18 19.5C16 23 8 23 6 19.5M8 21.5L6 19.5L4.5 22" '
           f'fill="none" stroke="{_BLUE_LINE}" stroke-linejoin="round"/>')
# Reverse line: a line, its direction arrow at the start, a turn arrow.
_REVERSE = (f'<path d="M2.5 20L8.5 13L14 17L21.5 9" fill="none" stroke="{_BLUE_LINE}" stroke-linecap="round" '
            'stroke-linejoin="round"/>'
            f'<path d="M1.5 21.5L2.5 15.5L6.5 19Z" fill="{_BLUE_LINE}" stroke="#000000"/>'
            '<path d="M13 4.5A4 4 0 1 1 17 8.5M17 8.5L15 6.5M17 8.5L15 10.5" fill="none" stroke="#5d6874" '
            'stroke-linejoin="round"/>')


def _floppy(x, y):
    return (f'<rect x="{x}" y="{y}" width="13" height="13" rx="1" fill="#4f86c6" stroke="#000000"/>'
            f'<rect x="{x + 3}" y="{y}" width="7" height="4.5" fill="#ffffff" stroke="#000000"/>'
            f'<rect x="{x + 2.5}" y="{y + 8}" width="8" height="5" fill="#dfe4ea" stroke="#000000"/>')


def _pencil(x, y):
    return (f'<path d="M{x} {y + 6}L{x + 12} {y - 6}L{x + 15} {y - 3}L{x + 3} {y + 9}Z" fill="#f2c14e" stroke="#000000"/>'
            f'<path d="M{x} {y + 6}L{x + 3} {y + 9}L{x - 1} {y + 10}Z" fill="#3a3d42" stroke="#000000"/>')


# Save / cancel all edits: two of them.
_FLOPPIES = _floppy(1.5, 1.5) + _floppy(9.5, 9.5)
_PENCILS = _pencil(2.5, 9) + _pencil(8.5, 13)
# Roll back all edits: a double undo arrow.
_UNDO_ALL = ('<path d="M2 8L6 4M2 8L6 12M7 8L11 4M7 8L11 12M7 8H16A5 5 0 0 1 16 18H10" fill="none" stroke="#3a3d42" '
             'stroke-linecap="round" stroke-linejoin="round"/>')
# Cumulative cut stretch: a histogram, two cut lines.
_HIST_CUT = ''.join(f'<rect x="{x}" y="{y}" width="3" height="{22.5 - y}" fill="#7fb0e0" stroke="#000000"/>'
                    for x, y in ((2, 15), (5, 9), (8, 5), (11, 3), (14, 6), (17, 11), (20, 16))) + \
    f'<path d="M6.5 1.5V22.5M18.5 1.5V22.5" fill="none" stroke="{_RED}"/>'
# Scale bar: alternating black and white segments, ticks above.
_SCALEBAR = ('<rect x="1.5" y="10" width="5.25" height="5" fill="#26292d" stroke="#000000"/>'
             '<rect x="6.75" y="10" width="5.25" height="5" fill="#ffffff" stroke="#000000"/>'
             '<rect x="12" y="10" width="5.25" height="5" fill="#26292d" stroke="#000000"/>'
             '<rect x="17.25" y="10" width="5.25" height="5" fill="#ffffff" stroke="#000000"/>'
             '<path d="M1.5 6.5V10M12 6.5V10M22.5 6.5V10" fill="none" stroke="#3a3d42"/>')
# Measure area: a polygon over a ruler.
_MEASURE_AREA = (f'<path d="M3 13L9 2.5L19 5L21 13Z" fill="{_GREEN_FILL}" stroke="#000000"/>'
                 f'<rect x="1.5" y="15.5" width="21" height="6.5" fill="#c9ced4" stroke="#000000"/>'
                 '<path d="M5 15.5V18.5M9 15.5V19.5M13 15.5V18.5M17 15.5V19.5" fill="none" stroke="#000000"/>')
# Snapping to a segment's middle or end: the segment, the point marked.
_SNAP_MIDDLE = (f'<path d="M2.5 19L21.5 5" fill="none" stroke="{_BLUE_LINE}"/>' + _vertex(2.5, 19, 2.8)
                + _vertex(21.5, 5, 2.8) + _dot(12, 12, 3))
_SNAP_END = (f'<path d="M2.5 19L19 7" fill="none" stroke="{_BLUE_LINE}"/>' + _vertex(2.5, 19, 2.8)
             + _dot(19, 7, 3))
# Elevation: a profile chart: slate axes, the terrain's profile line, the
# ground below it in a muted earth tone or the air above it pale blue.
_PROFILE = f'<path d="M4 14.5L8 9L12 12L16.5 5L22.5 10" fill="none" stroke="#6b4a2a" stroke-linejoin="round"/>'
_AXES = f'<path d="M2 1.5V21.5H22.5" fill="none" stroke="{_SLATE}"/>'
_ELEV_LINE = _AXES + _PROFILE
_ELEV_ABOVE = (_AXES + '<path d="M4 1.5V14.5L8 9L12 12L16.5 5L22.5 10V1.5Z" fill="#cfdcea" stroke="#000000"/>'
               + _PROFILE)
_ELEV_BELOW = (_AXES + '<path d="M4 19.5V14.5L8 9L12 12L16.5 5L22.5 10V19.5Z" fill="#b8a888" stroke="#000000"/>'
               + _PROFILE)


def _construct(shape, dots, lines=""):
    """A digitizing shape tool: the shape, its construction lines dashed and
    the points that define it as vertices (white squares)."""
    return (shape.format(fill=_PALE_GREEN)
            + (f'<path d="{lines}" fill="none" stroke="{_SLATE}" stroke-dasharray="1.5 1.5"/>' if lines else "")
            + "".join(_vertex(x, y, 3.4) for x, y in dots))


_CIRC = '<circle cx="12" cy="12" r="9" fill="{fill}" stroke="#000000"/>'
_ELL = '<ellipse cx="12" cy="12" rx="10" ry="6" fill="{fill}" stroke="#000000"/>'
_RECT = '<rect x="3" y="6" width="18" height="12" fill="{fill}" stroke="#000000"/>'
_HEX = '<path d="M22 12L17 20.66L7 20.66L2 12L7 3.34L17 3.34Z" fill="{fill}" stroke="#000000"/>'
SHAPE_TOOLS = {
    "shape-circle-2p": _construct(_CIRC, ((3, 12), (21, 12)), "M3 12H21"),
    "shape-circle-3p": _construct(_CIRC, ((12, 3), (4.2, 16.5), (19.8, 16.5))),
    "shape-circle-center": _construct(_CIRC, ((12, 12), (21, 12)), "M12 12H21"),
    "shape-circle-2tan": ('<path d="M3 1.5V22.5M1.5 21H22.5" fill="none" stroke="#2f6fb5"/>'
                          + _construct('<circle cx="12" cy="12" r="9" fill="{fill}" stroke="#000000"/>',
                                       ((18.4, 5.6),))),
    "shape-circle-3tan": ('<path d="M12 1L23 21.5H1Z" fill="none" stroke="#2f6fb5" stroke-linejoin="round"/>'
                          + _construct('<circle cx="12" cy="14.6" r="6.2" fill="{fill}" stroke="#000000"/>', ())),
    "shape-ellipse-center-2p": _construct(_ELL, ((12, 12), (22, 12), (12, 6)), "M12 12H22M12 12V6"),
    "shape-ellipse-center-point": _construct(_ELL, ((12, 12), (22, 18)), "M12 12L22 18"),
    "shape-ellipse-extent": _construct(_ELL, ((2, 6), (22, 18)), "M2 6H22V18H2Z"),
    "shape-ellipse-foci": _construct(_ELL, ((4, 12), (20, 12), (12, 6)), "M4 12L12 6L20 12"),
    "shape-rect-3p-distance": _construct(_RECT, ((3, 18), (21, 18), (21, 6))),
    "shape-rect-3p-projected": _construct(_RECT, ((3, 18), (21, 18), (14, 6)), "M14 6V18"),
    "shape-rect-center": _construct(_RECT, ((12, 12), (21, 18)), "M12 12L21 18"),
    "shape-rect-extent": _construct(_RECT, ((3, 6), (21, 18)), "M3 6L21 18"),
    "shape-polygon-2p": _construct(_HEX, ((7, 20.66), (17, 20.66))),
    "shape-polygon-center-corner": _construct(_HEX, ((12, 12), (22, 12)), "M12 12H22"),
    "shape-polygon-center-point": _construct(_HEX, ((12, 12), (19.5, 16.33)), "M12 12L19.5 16.33"),
}


def _boxes(rects, guides, arrows=""):
    """Layout distribute / resize: boxes, red guide lines, red arrows."""
    out = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{_PALE_BLUE}" stroke="#000000"/>'
                  for x, y, w, h in rects)
    out += f'<path d="{guides}" fill="none" stroke="{_RED}"/>' if guides else ""
    out += arrows
    return out


def _transpose(rects):
    return [(y, x, h, w) for x, y, w, h in rects]


def _flip_path(d):
    """Swap x and y in a path of M/L/H/V commands (H <-> V)."""
    out = []
    for cmd, nums in re.findall(r"([MLHV])([^MLHV]*)", d):
        values = nums.split()
        if cmd in "ML":
            out.append(cmd + " ".join(values[::-1]))
        else:
            out.append(("V" if cmd == "H" else "H") + nums.strip())
    return "".join(out)


_DIST_ROW = {  # (boxes, guides) of a horizontal distribution
    "left": ([(1.5, 6, 5, 8), (9, 10, 6, 8), (16.5, 4, 5, 8)], "M1.5 1.5V22.5M9 1.5V22.5M16.5 1.5V22.5"),
    "center": ([(2, 6, 4, 8), (9, 10, 6, 8), (17.5, 4, 5, 8)], "M4 1.5V22.5M12 1.5V22.5M20 1.5V22.5"),
    "right": ([(1.5, 6, 5, 8), (8, 10, 6, 8), (16.5, 4, 5, 8)], "M6.5 1.5V22.5M14 1.5V22.5M21.5 1.5V22.5"),
    "space": ([(1.5, 6, 4, 8), (8.5, 10, 7, 8), (18.5, 4, 4, 8)], "M5.5 19.5H8.5M15.5 19.5H18.5"),
}
LAYOUT_TOOLS = {}
for _key, (_rects, _guides) in _DIST_ROW.items():
    LAYOUT_TOOLS[f"distribute-h-{_key}"] = _boxes(_rects, _guides)
    LAYOUT_TOOLS[f"distribute-v-{_key}"] = _boxes(_transpose(_rects), _flip_path(_guides))
_ARROW_LEFT = f'<path d="M21 7H13M15.5 4.5L13 7L15.5 9.5" fill="none" stroke="{_RED}" stroke-linecap="round"/>'
_ARROW_RIGHT = f'<path d="M13 7H21M18.5 4.5L21 7L18.5 9.5" fill="none" stroke="{_RED}" stroke-linecap="round"/>'
LAYOUT_TOOLS["resize-narrowest"] = (_boxes([(1.5, 3, 21, 8), (1.5, 14, 10, 8)], "")
                                    + '<path d="M11.5 1.5V22.5" fill="none" stroke="#5d6874" stroke-dasharray="1.5 1.5"/>'
                                    + _ARROW_LEFT.replace("M21 7H13", "M20 7H12.5").replace("15.5", "15"))
LAYOUT_TOOLS["resize-widest"] = (_boxes([(1.5, 3, 10, 8), (1.5, 14, 21, 8)], "")
                                 + '<path d="M22.5 1.5V22.5" fill="none" stroke="#5d6874" stroke-dasharray="1.5 1.5"/>'
                                 + _ARROW_RIGHT)
LAYOUT_TOOLS["resize-shortest"] = (_boxes(_transpose([(1.5, 3, 21, 8), (1.5, 14, 10, 8)]), "")
                                   + '<path d="M1.5 11.5H22.5" fill="none" stroke="#5d6874" stroke-dasharray="1.5 1.5"/>'
                                   + f'<path d="M7 20V12.5M4.5 15L7 12.5L9.5 15" fill="none" stroke="{_RED}" '
                                   'stroke-linecap="round"/>')
LAYOUT_TOOLS["resize-tallest"] = (_boxes(_transpose([(1.5, 3, 10, 8), (1.5, 14, 21, 8)]), "")
                                  + '<path d="M1.5 22.5H22.5" fill="none" stroke="#5d6874" stroke-dasharray="1.5 1.5"/>'
                                  + f'<path d="M7 13V21M4.5 18.5L7 21L9.5 18.5" fill="none" stroke="{_RED}" '
                                  'stroke-linecap="round"/>')

# Hulls: points and the hull around them; centroids: a polygon's centre.
# The points: small soft slate squares, no outline (dark outlined round
# dots read big and hard, user 7.12.2026).
_HULL_DOTS = "".join(f'<rect x="{x - .75}" y="{y - .75}" width="1.5" height="1.5" fill="#5d6874" stroke="none"/>'
                     for x, y in ((6, 11), (11, 6), (16, 9), (12, 16), (8, 17)))
_HULL_CONVEX = (f'<path d="M3 10L10 2.5L20 5L21.5 16L12 21.5L4 18Z" fill="{_PALE_GREEN}" stroke="#000000"/>'
                + _HULL_DOTS)
_HULL_CONCAVE = (f'<path d="M3 10L10 2.5L20 5L14 12L21.5 16L12 21.5L4 18Z" fill="{_PALE_GREEN}" stroke="#000000"/>'
                 + _HULL_DOTS)
_CENTROIDS = (f'<path d="M2 8L10 2L21 6L19 19L8 22L3 16Z" fill="{_GREEN_FILL}" stroke="#000000"/>' + _dot(12, 12, 2.6))
# Simplify: a zig-zag line and its simpler version.
_SIMPLIFY = ('<path d="M2 18L4 14L6 16L8 10L10 13L12 7L14 10L16 5L18 8L22 4" fill="none" stroke="#9aa5b1" '
             'stroke-linejoin="round"/>'
             f'<path d="M2 18L12 7L22 4" fill="none" stroke="{_BLUE_LINE}" stroke-linejoin="round"/>'
             + "".join(_vertex(x, y, 2.8) for x, y in ((2.5, 18), (12, 7), (21.5, 4.5))))
# Tracing: a line following a polygon's edges.
_TRACING = (f'<rect x="3" y="3" width="18" height="18" fill="{_PALE_GREEN}" stroke="#000000"/>'
            f'<path d="M4.5 19.5V4.5H19.5" fill="none" stroke="{_BLUE_LINE}" stroke-linejoin="round"/>'
            + _vertex(4.5, 19.5, 2.8) + _dot(19.5, 4.5, 2.2))
# Voronoi: cells around points.
_VORONOI = ('<rect x="1.5" y="1.5" width="21" height="21" fill="#e8eef4" stroke="#000000"/>'
            '<path d="M1.5 9L8 11L13 4L12 1.5M8 11L10 18L1.5 20M13 4L19 9L22.5 8M19 9L17 17L10 18M17 17L22.5 20'
            'M17 17L18 22.5M10 18L11 22.5" fill="none" stroke="#5d6874"/>'
            + "".join(_dot(x, y, 1.4, "#3a4654")
                      for x, y in ((5, 5), (17.5, 4.5), (5, 15.5), (14, 12), (20.5, 14.5), (14, 20))))
# A temporary (scratch) layer: a layer drawn dashed.
_TEMP_LAYER = ('<path d="M12 3L22 8.5L12 14L2 8.5Z" fill="#dfe7ef" stroke="#000000" stroke-dasharray="2 1.5"/>'
               '<path d="M2 13.5L12 19L22 13.5" fill="none" stroke="#3a3d42" stroke-dasharray="2 1.5"/>')
# Single parts to multipart: parts in one dashed frame; and back apart.
_PARTS_JOIN = ('<rect x="1.5" y="1.5" width="21" height="21" rx="2" fill="none" stroke="#5d6874" '
               'stroke-dasharray="2 1.5"/>'
               + "".join(f'<rect x="{x}" y="{y}" width="6" height="6" fill="{_GREEN_FILL}" stroke="#000000"/>'
                         for x, y in ((4.5, 4.5), (13.5, 6.5), (7.5, 13.5))))
_PARTS_SPLIT = "".join(f'<rect x="{x}" y="{y}" width="7" height="7" fill="{_GREEN_FILL}" stroke="#000000"/>'
                       for x, y in ((1.5, 1.5), (15.5, 3.5), (6.5, 15.5)))

# Feature editing (the Modify tab): a sage polygon (or a blue line), where
# it was dashed, the motion a blue arrow.
_POLY = f'fill="{_GREEN_FILL}" stroke="#000000"'
_ARROW = f'fill="none" stroke="{_BLUE_LINE}" stroke-linejoin="round"'
FEATURE_TOOLS = {
    "feat-move": (_ghost("M2 8.5L6.5 2L13 4L12 10.5L4.5 12.5Z")
                  + f'<path d="M10.5 18L15 11.5L21.5 13.5L20.5 20L13 22Z" {_POLY}/>'
                  + f'<path d="M7.5 7.5L14 14M14 14V10.5M14 14H10.5" {_ARROW}/>'),
    "feat-rotate": (_ghost("M4 8H16V20H4Z")
                    + f'<path d="M7.1 6L18 11.1L12.9 22L2 16.9Z" {_POLY}/>'
                    + f'<path d="M14.5 2A8.5 8.5 0 0 1 22 9M22 9L22.5 5.5M22 9L18.5 8" {_ARROW}/>'),
    "feat-scale": (f'<path d="M2 7.5H16.5V22H2Z" {_POLY}/>' + _ghost("M2 14.5H9.5V22H2Z")
                   + f'<path d="M15 9L22 2M22 2H18M22 2V6" {_ARROW}/>'),
    "feat-offset": (_ghost("M2 13L8 7L14 10L22 3")
                    + f'<path d="M2 20.5L8 14.5L14 17.5L22 10.5" fill="none" stroke="{_BLUE_LINE}" '
                    'stroke-linejoin="round"/>' + _vertex(2.5, 20, 2.8) + _vertex(21.5, 11, 2.8)),
    "feat-chamfer": (_ghost("M3.5 11V3.5H11")
                     + f'<path d="M3.5 22V11A7.5 7.5 0 0 1 11 3.5H22" fill="none" stroke="{_BLUE_LINE}"/>'
                     + _vertex(3.5, 21, 2.8) + _vertex(21, 3.5, 2.8)),
    # Trim / extend: a line drawn on to the edge of a polygon.
    "feat-trim": (f'<path d="M16.5 1.5H22.5V22.5H16.5Z" {_POLY}/>'
                  + f'<path d="M2 12H9.5" fill="none" stroke="{_BLUE_LINE}"/>' + _ghost("M9.5 12H16.5")
                  + _vertex(2.5, 12, 2.8) + _dot(16.5, 12, 2.4)),
    # Split: a polygon in two pieces along the cut, the cut line amber.
    "feat-split": (f'<path d="M2 7L9 2.5L10.6 2.9L7.4 21.4L2.5 17.5Z" {_POLY}/>'
                   + f'<path d="M13 3.4L21.5 5.5L22 17L12 22L9.7 21.7Z" {_POLY}/>'
                   + f'<path d="M10.8 .5L8.2 23.5" fill="none" stroke="{_AMBER}" stroke-dasharray="2 1.2"/>'),
    # A multipart feature: two polygons of one feature (Add / Delete Part).
    "feat-parts": (f'<path d="M2 4.5L9 2L12.5 8L8 13L2 11Z" {_POLY}/>'
                   + f'<path d="M10.5 14L17.5 10L22 15L18.5 22L11.5 21Z" {_POLY}/>'),
    "feat-reshape": (f'<path d="M2 9L9 2.5L20 5L21.5 16L12 21.5L3 17Z" {_POLY}/>'
                     + f'<path d="M11 23L15 13L23 11.5" fill="none" stroke="{_BLUE_LINE}" stroke-linejoin="round"/>'
                     + _vertex(15, 13, 2.8) + _vertex(21.5, 11.8, 2.8)),
}


def _undo_all(px, mode):
    """Roll back all edits: a double undo arrow in the theme's ink."""
    return _pro_svg(px, _UNDO_ALL.replace("#3a3d42", THEME_INK.get(mode, THEME_INK["light"])))


# CRS: a blue globe with its meridians and parallels in thin white lines
# (light: no web of dark lines); every CRS icon uses it (world-latitude).
_CRS_GLOBE = ('<circle cx="12" cy="12" r="10.5" fill="#5f97d6" stroke="#000000"/>'
              '<path d="M12 1.5C6.5 5 6.5 19 12 22.5M12 1.5C17.5 5 17.5 19 12 22.5M12 1.5V22.5'
              'M3 7H21M1.5 12H22.5M3 17H21" fill="none" stroke="#ffffff" stroke-opacity=".85"/>')
# Keyboard shortcuts: a keyboard, three rows of keys and a space bar.
_KEYBOARD = ('<rect x="1.5" y="5" width="21" height="14" rx="1.5" fill="#8b96a3" stroke="#000000"/>'
             + "".join(f'<rect x="{x}" y="{y}" width="2.2" height="2.2" fill="#ffffff" stroke="none"/>'
                       for y in (7, 10.2) for x in (3.5, 6.5, 9.5, 12.5, 15.5, 18.5))
             + "".join(f'<rect x="{x}" y="13.4" width="2.2" height="2.2" fill="#ffffff" stroke="none"/>'
                       for x in (3.5, 18.5))
             + '<rect x="6.5" y="13.4" width="11" height="2.2" fill="#ffffff" stroke="none"/>')
# System (Options > System): a computer, its screen and stand.
_SYSTEM = ('<rect x="1.5" y="2.5" width="21" height="14.5" rx="1.2" fill="#5d6874" stroke="#000000"/>'
           '<rect x="3.5" y="4.5" width="17" height="10.5" fill="#7fb0e0" stroke="none"/>'
           '<path d="M9.5 17L8.5 21.5H15.5L14.5 17Z" fill="#8b96a3" stroke="#000000"/>'
           '<path d="M6 21.5H18" fill="none" stroke="#000000"/>')
# Find next / previous (the code editor's find bar): solid blue block
# arrows; Close (panels, tabs, the find bar): a grey disc with a bold
# white X (the thin grey arrows and X read faint beside coloured icons).
_SEARCH_NEXT = f'<path d="M9.5 1.5H14.5V12.5H20L12 22.5L4 12.5H9.5Z" fill="{SIGN_BLUE}" stroke="#000000"/>'
_SEARCH_PREV = f'<path d="M9.5 22.5H14.5V11.5H20L12 1.5L4 11.5H9.5Z" fill="{SIGN_BLUE}" stroke="#000000"/>'
_CLOSE_X = ('<circle cx="12" cy="12" r="10.5" fill="#8b96a3" stroke="#000000"/>'
            '<path d="M7.6 6.2L12 10.6L16.4 6.2L17.8 7.6L13.4 12L17.8 16.4L16.4 17.8L12 13.4L7.6 17.8L6.2 16.4'
            'L10.6 12L6.2 7.6Z" fill="#ffffff" stroke="none"/>')
# A table (white, a blue header, its grid) with one column or one row
# highlighted: New / Delete Field and New Row (the Tabler column and row
# were a bare outline with a small mark, odd in Colourful Pro).
_TABLE_BODY = '<rect x="1.5" y="3.5" width="21" height="17" rx="1" fill="#ffffff" stroke="#000000"/>'
_TABLE_GRID = ('<path d="M8.5 7.5V20.5M15.5 7.5V20.5M1.5 12H22.5M1.5 16.5H22.5" fill="none" stroke="#000000"/>'
               '<rect x="1.5" y="3.5" width="21" height="4" fill="#6193c9" stroke="#000000"/>')
_TABLE_COLUMN = (_TABLE_BODY + '<rect x="8.5" y="7.5" width="7" height="13" fill="#b9d3f0" stroke="none"/>'
                 + _TABLE_GRID)
_TABLE_ROW = (_TABLE_BODY + '<rect x="1.5" y="12" width="21" height="4.5" fill="#b9d3f0" stroke="none"/>'
              + _TABLE_GRID)
# Drawings that fill the square (the Tabler ones were narrow or spindly:
# Dev Tools' rail showed them small beside the puzzle piece).
# A database: a wide blue drum, its lid and two rings.
_DATABASE = ('<path d="M1.5 4.5V19.5A10.5 3.5 0 0 0 22.5 19.5V4.5" fill="#6193c9" stroke="#000000"/>'
             '<ellipse cx="12" cy="4.5" rx="10.5" ry="3.5" fill="#a0c0e2" stroke="#000000"/>'
             '<path d="M1.5 10A10.5 3.5 0 0 0 22.5 10M1.5 15A10.5 3.5 0 0 0 22.5 15" fill="none" stroke="#000000"/>')
# A network: a large globe on a short stem, joined to a line by a green node.
_NETWORK = ('<circle cx="12" cy="9" r="8.5" fill="#a0c0e2" stroke="#000000"/>'
            '<path d="M12 .5C7.5 3.5 7.5 14.5 12 17.5M12 .5C16.5 3.5 16.5 14.5 12 17.5M4.5 5H19.5M3.5 9H20.5'
            'M4.5 13H19.5M12 17.5V20" fill="none" stroke="#000000"/>'
            '<rect x="1.5" y="20.2" width="21" height="1.6" fill="#5d6874" stroke="#000000"/>'
            '<circle cx="12" cy="21" r="2.2" fill="#66a466" stroke="#000000"/>')
_PX_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)")
_PX_TOK = re.compile(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)")


def _px_units(body, px):
    """A body drawn in device pixels (`px` square) in the 24 unit grid the
    rest of the pipeline expects (studio_pro's snapping reads 24 units):
    coordinates, sizes and arc radii scaled, arc flags and angles kept."""
    unit = 24 / px

    def path(m):
        out, cmd, i = [], "", 0
        for tok in _PX_TOK.findall(m.group(2)):
            if tok.isalpha():
                cmd, i = tok, 0
                out.append(tok)
                continue
            keep = cmd in "Aa" and i % 7 in (2, 3, 4)
            out.append(tok if keep else f"{float(tok) * unit:.4f}")
            i += 1
        return m.group(1) + " ".join(out) + m.group(3)
    body = re.sub(r'(\sd=")([^"]*)(")', path, body)
    return re.sub(r'(\s(?:cx|cy|r|x|y|width|height)=")([^"]*)(")',
                  lambda m: f"{m.group(1)}{float(m.group(2)) * unit:.4f}{m.group(3)}", body)


def _globe_grid(m, cy, radius, n_parallels):
    """A globe's lines in pixel units, every one on a pixel centre: the
    equator and `n_parallels` parallels each side (chords of the circle),
    a meridian ellipse whose widest points are pixel centres. (Drawn as
    one curve pole to pole, a meridian's middle fell between pixels: a
    thick, doubled line at 20-24 px, broken at the equator.)"""
    lines = []
    step = radius / (n_parallels + 1)
    for k in range(-n_parallels, n_parallels + 1):
        y = cy + round(k * step)
        half = math.floor(math.sqrt(max(0.0, radius * radius - (y - cy) ** 2)))
        if half >= 1:
            lines.append(f"M{m - half + .5} {y + .5}H{m + half + .5}")
    # The meridians: a lens, two circular arcs pole to pole whose widest
    # points (on the equator) are pixel centres; curved all along (a tall
    # ellipse ran straight down its middle rows, a bar more than a curve).
    rx = max(1, round(radius * 0.55))
    arc = (radius * radius + rx * rx) / (2 * rx)
    top, bottom = cy - radius, cy + radius
    ellipse = (f"M{m + .5} {top + .5}A{arc:.4f} {arc:.4f} 0 0 0 {m + .5} {bottom + .5}"
               f"A{arc:.4f} {arc:.4f} 0 0 0 {m + .5} {top + .5}Z")
    return "".join(lines), ellipse


def _crs_globe(px, mode):  # pylint: disable=unused-argument
    """CRS: a blue globe, its parallels, central meridian and meridian
    ellipse in thin white lines, each on its own pixel row or column."""
    a = 1
    b = px - 2 if (px - 3) % 2 == 0 else px - 3
    m, radius = (a + b) // 2, (b - a) // 2
    lines, ellipse = _globe_grid(m, m, radius, 1)
    body = (f'<circle cx="{m + .5}" cy="{m + .5}" r="{radius}" fill="#5f97d6" stroke="#000000"/>'
            f'<path d="{lines}M{m + .5} {a + 1.5}V{b - .5}" fill="none" stroke="#ffffff" stroke-opacity=".75" '
            'stroke-linecap="butt"/>'
            f'<path d="{ellipse}" fill="none" stroke="#ffffff" stroke-opacity=".75"/>')
    return _pro_svg(px, _px_units(body, px))


def _network(px, mode):  # pylint: disable=unused-argument
    """Network: a light globe (parallels and a meridian ellipse, each on
    its own pixel row or column) on a stem, a bar and a green node."""
    radius = round(px * 0.34)
    m = px // 2 - (1 if px % 2 == 0 else 0)
    cy = 1 + radius
    bar = px - 4
    lines, ellipse = _globe_grid(m, cy, radius, 1)
    node = max(1.5, round(px * 0.09 * 2) / 2)
    body = (f'<circle cx="{m + .5}" cy="{cy + .5}" r="{radius}" fill="#a0c0e2" stroke="#000000"/>'
            f'<path d="{lines}" fill="none" stroke="#000000"/>'
            f'<path d="{ellipse}" fill="none" stroke="#000000"/>'
            f'<path d="M{m + .5} {cy + radius + .5}V{bar}" fill="none" stroke="#000000"/>'
            f'<rect x="1" y="{bar}" width="{px - 2}" height="{max(1, round(px / 16))}" fill="#5d6874" '
            'stroke="#000000"/>'
            f'<circle cx="{m + .5}" cy="{bar + max(1, round(px / 16)) / 2}" r="{node}" fill="#66a466" '
            'stroke="#000000"/>')
    return _pro_svg(px, _px_units(body, px))


# Options gear (user, 8.12.2026: a bigger hole; the diagonal teeth stood out
# further than the axis ones on the pixel grid, a plus/cross look).
GEAR_HOLE = 5.6 / 13.5
GEAR_DIAGONAL = 0.6


def _settings_gear(px, mode, hole_share=GEAR_HOLE, diagonal=GEAR_DIAGONAL):  # pylint: disable=unused-argument
    """Settings: an eight-toothed steel gear and its hub hole drawn on the
    pixel grid of each size, symmetric about the square's exact centre
    (snapped at 24 units, its teeth came out uneven and the hole a pixel
    off centre). Every offset from the centre is rounded the same way in
    all directions, so the teeth match and the hole is centred."""
    c = px / 2

    def off(v):
        # Lines on pixel centres: from a centre on a pixel boundary (even
        # px) half pixels out, from a pixel centre (odd px) whole ones.
        k = math.floor(abs(v)) + 0.5 if px % 2 == 0 else round(abs(v))
        return math.copysign(k, v)
    tip = c - 0.5
    root, hole = tip * 10.2 / 13.5, max(1.5, off(tip * hole_share))
    pitch = 2 * math.pi / 8
    base, top = 0.62 * pitch / 2, 0.42 * pitch / 2
    pts = []
    for i in range(8):
        a = i * pitch - math.pi / 2
        reach = tip - (diagonal if i % 2 else 0)   # diagonal teeth read longer on the grid
        for r, t in ((root, a - base), (reach, a - top), (reach, a + top), (root, a + base)):
            pts.append((c + off(r * math.cos(t)), c + off(r * math.sin(t))))
    outline = "M" + "L".join(f"{x:g} {y:g}" for x, y in pts) + "Z"
    hub = f"M{c - hole:g} {c:g}A{hole:g} {hole:g} 0 1 1 {c + hole:g} {c:g}A{hole:g} {hole:g} 0 1 1 {c - hole:g} {c:g}Z"
    body = f'<path d="{outline}{hub}" fill="#c6ccd4" fill-rule="evenodd" stroke="#4f5a66"/>'
    return _pro_svg(px, _px_units(body, px))


# A stopwatch: a grey bezel round a white face, crown and side button, a hand.
_STOPWATCH = ('<rect x="9.5" y=".5" width="5" height="2.5" rx=".6" fill="#8b96a3" stroke="#000000"/>'
              '<path d="M18.2 5.6L20.3 3.5L22.4 5.6L20.3 7.7Z" fill="#8b96a3" stroke="#000000"/>'
              '<circle cx="12" cy="13" r="10" fill="#8b96a3" stroke="#000000"/>'
              '<circle cx="12" cy="13" r="8" fill="#ffffff" stroke="#000000"/>'
              '<path d="M12 6.5V8M12 18V19.5M5.5 13H7M17 13H18.5" fill="none" stroke="#5d6874"/>'
              '<path d="M12 13L15.5 8.5" fill="none" stroke="#d9534a"/>'
              '<circle cx="12" cy="13" r="1.3" fill="#3a3d42" stroke="none"/>')


def _zip_file(px, mode):  # pylint: disable=unused-argument
    """A zip archive: a white page with a zipper down its middle (teeth
    and a pull tab) and an amber ZIP tag, like the other file types."""
    teeth = "".join(f'<rect x="{11 if i % 2 else 12}" y="{y}" width="1.2" height="1" fill="#5d6874" stroke="none"/>'
                    for i, y in enumerate((1.5, 2.8, 4.1, 5.4, 6.7, 18.5, 19.8, 21.1, 22.4)))
    return _pro_svg(px, '<path d="M3.5 .5H15.5L20.5 5.5V23.5H3.5Z" fill="#ffffff" stroke="#000000"/>'
                        '<path d="M15.5 .5V5.5H20.5Z" fill="#dfe4ea" stroke="#000000"/>'
                    + teeth + _store_tag("ZIP", "#b07a2a", px))


def _mesh_edit(px, mode):  # pylint: disable=unused-argument
    """Mesh digitizing: a mesh and a pencil."""
    points = ((1.5, 9), (8, 1.5), (16, 3), (10, 9.5), (2.5, 17), (9, 15))
    return _pro_svg(px, _mesh(points, ((0, 1, 3), (1, 2, 3), (0, 3, 5), (0, 5, 4)), _MESH_GREENS, px)
                    + '<path d="M13.5 20L20 13.5L22.5 16L16 22.5Z" fill="#f2c14e" stroke="#000000"/>'
                    '<path d="M13.5 20L16 22.5L12.5 23.5Z" fill="#3a3d42" stroke="#000000"/>')


def _interpolate(px, mode):  # pylint: disable=unused-argument
    """Interpolation: a raster surface from points."""
    return _pro_svg(px, _raster_cells(1.5, 1.5, 21, 4, px)
                    + "".join(_dot(x, y, 1.6, "#26292d") for x, y in ((6, 6), (17, 8), (9, 17), (18, 18))))


# ---- Field types (attribute tables, the expression builder) ----------------
def _chip(text, colour, size=12):
    """A value type: a coloured chip, its type in white letters."""
    def draw(px, mode):  # pylint: disable=unused-argument
        # Inter at every size: a chip is tall enough for larger letters
        # than a tag's (pixel letters read smaller there).
        return _pro_svg(px, f'<rect x="1.5" y="3" width="21" height="18" rx="2.5" fill="{colour}" stroke="#000000"/>'
                            + _letters(text, size, 12 + 0.36 * size, "#ffffff"))
    return draw


_CALENDAR = ('<rect x="2.5" y="3.5" width="19" height="18" rx="1.5" fill="#ffffff" stroke="#000000"/>'
             '<path d="M4 3.5H20A1.5 1.5 0 0 1 21.5 5V8.5H2.5V5A1.5 1.5 0 0 1 4 3.5Z" fill="#d9534a" stroke="#000000"/>'
             '<rect x="6.5" y="1.5" width="2" height="4" rx=".5" fill="#5d6874" stroke="none"/>'
             '<rect x="15.5" y="1.5" width="2" height="4" rx=".5" fill="#5d6874" stroke="none"/>')


def _clock(cx, cy, r):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ffffff" stroke="#000000"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - 1.6}" fill="#e3eefa" stroke="none"/>'
            f'<path d="M{cx} {cy - r * .62}V{cy}L{cx + r * .5} {cy + r * .3}" fill="none" stroke="#2f6fb5" '
            'stroke-linecap="round"/>')


def _field_date(px, mode):  # pylint: disable=unused-argument
    return _pro_svg(px, _CALENDAR + _letters("31", 9.5, 18.6, "#3a3d42"))


def _field_datetime(px, mode):  # pylint: disable=unused-argument
    return _pro_svg(px, _CALENDAR.replace('width="19"', 'width="16"').replace("H20A1.5", "H17A1.5")
                    .replace("0 0 1 21.5 5V8.5", "0 0 1 18.5 5V8.5")
                    .replace('x="15.5" y="1.5"', 'x="13" y="1.5"')
                    + _clock(16, 16, 7))


def _field_time(px, mode):  # pylint: disable=unused-argument
    return _pro_svg(px, _clock(12, 12, 10.5))


def _field_bool(px, mode):  # pylint: disable=unused-argument
    """Boolean: a switch turned on."""
    return _pro_svg(px, '<rect x="1.5" y="5.5" width="21" height="13" rx="6.5" fill="#4d9a4f" stroke="#000000"/>'
                        '<circle cx="16" cy="12" r="4.6" fill="#ffffff" stroke="#000000"/>')


def _field_geom(px, mode):  # pylint: disable=unused-argument
    """Geometry: a polygon, its vertices marked."""
    points = ((2.5, 9), (11, 2.5), (21.5, 7), (19, 20.5), (6, 21.5))
    d = "M" + "L".join(f"{x} {y}" for x, y in points) + "Z"
    return _pro_svg(px, f'<path d="{d}" fill="{_GREEN_FILL}" stroke="#000000"/>'
                    + "".join(f'<rect x="{x - 1.6}" y="{y - 1.6}" width="3.2" height="3.2" fill="#ffffff" '
                              'stroke="#000000"/>' for x, y in points))


FIELD_TEXT, FIELD_INT, FIELD_REAL = "#d9772f", "#2f6fb5", "#2a8a8a"


# Glyph: draw(px, mode) for Colourful Pro (and its scalable fallback).
PRO_DRAWN = {
    "file-type-pdf": _page_tag("PDF", "red"),
    "file-type-csv": _page_tag("CSV", "green"),
    "file-type-svg": _page_tag("SVG", "orange"),
    "file-code": _page_tag("&lt;/&gt;", "blue"),
    "shp-raised": _page_tag("SHP", "teal"),
    "html": _html,
    "number-123": _numbers,
    "abc": _label_abc,
    "browser-www": _browser_www,
    "annotation": _annotation,
    # Signs: their marks in letters.
    "help-circle": _sign(_CIRCLE, "?", 15, 17.4),
    "info-circle": _sign(_CIRCLE, "i", 15, 17.4),
    "info-square-rounded": _sign(f'<rect x="1.5" y="1.5" width="21" height="21" rx="2.5" fill="{SIGN_BLUE}" '
                                 'stroke="#000000"/>', "i", 15, 17.4),
    "alert-triangle": _sign('<path d="M12 1.5L22.5 21.5H1.5Z" fill="#e8b04a" stroke="#000000"/>', "!", 13, 19.6,
                            "#2b2b2b"),
    # Code, console and values: letters.
    "code": _panel("&lt;/&gt;", "#2f4a6b", "#9fd6ff"),
    "terminal-2": _panel("&gt;_", "#26292d", "#ffffff", 10),
    "math-function": _text_only('<tspan fill="#2f6fb5">f</tspan><tspan fill="#d9772f">x</tspan>', 15, 17,
                                "#2f6fb5", 'font-style="italic" '),
    "variable": _text_only('<tspan fill="#2f6fb5">(</tspan><tspan fill="#d9772f">x</tspan>'
                           '<tspan fill="#2f6fb5">)</tspan>', 13, 16.5, "#2f6fb5"),
    "braces": _text_only("{ }", 15, 17.2, "#7d5bb5"),
    "binary": _text_only("01", 13, 16.7, "#2a8a8a"),
    "decimal": _text_only(".00", 12.5, 16.5, "#2f6fb5"),
    "sum": _text_only("Σ", 17, 18.2, "#2f6fb5"),
    "percentage": _text_only("%", 16, 17.8, "#2f6fb5"),
    "equal": _text_only("=", 18, 18.3, "ink"),
    "api": _tag("API", "#5b6fc4"),
    "sql": _database_tag("SQL", "purple"),
    # Database providers: the database with the provider's short name.
    "db-postgres": _database_tag("PG", "blue"),
    "db-oracle": _database_tag("ORA", "red"),
    "db-mssql": _database_tag("MS", "orange"),
    "db-hana": _database_tag("HANA", "teal"),
    "db-spatialite": _database_tag("LITE", "green"),
    # Web services: the globe with the service's name.
    "web-wms": _globe_tag("WMS", "orange"),
    "web-wfs": _globe_tag("WFS", "green"),
    "web-wcs": _globe_tag("WCS", "purple"),
    # GIS data and their calculators.
    "vector-layer": _vector_layer,
    "raster-grid": _raster_grid,
    "mesh-tin": _mesh_tin,
    "calc-raster": _calc_raster,
    "calc-mesh": _calc_mesh,
    "calc-field": _calc_field,
    # Field types.
    "field-text": _chip("Aa", FIELD_TEXT, 13),
    "field-int": _chip("123", FIELD_INT, 11),
    "field-real": _chip("1.5", FIELD_REAL, 12),
    "field-binary": _chip("01", "#5d6874", 12.5),
    "field-json": _chip("{}", "#7d5bb5", 13),
    "field-array-text": _chip("[]", FIELD_TEXT, 13),
    "field-array-int": _chip("[]", FIELD_INT, 13),
    "field-array-real": _chip("[]", FIELD_REAL, 13),
    "field-date": _field_date,
    "field-datetime": _field_datetime,
    "field-time": _field_time,
    "field-bool": _field_bool,
    "field-geom": _field_geom,
    # Search options, text tools and tags: letters.
    "brackets": _chip(".*", "#5d6874", 17),
    "letter-case": _text_only("Aa", 14, 17.1, "ink"),
    "typography": _text_only("A", 21, 19.6, "#2f6fb5"),
    "text-size": _text_only('<tspan font-size="19">T</tspan><tspan font-size="12">T</tspan>', 19, 19, "#2f6fb5"),
    "text-increase": _text_only('A<tspan fill="#4d9a4f">+</tspan>', 16, 17.8, "ink"),
    "text-decrease": _text_only('A<tspan fill="#d9534a">−</tspan>', 16, 17.8, "ink"),
    "message-question": _sign('<path d="M3 2.5H21A1.5 1.5 0 0 1 22.5 4V16A1.5 1.5 0 0 1 21 17.5H11L5.5 22V17.5H3'
                              'A1.5 1.5 0 0 1 1.5 16V4A1.5 1.5 0 0 1 3 2.5Z" fill="' + SIGN_BLUE + '" stroke="#000000"/>', "?", 13, 14.7),
    "hexagon-letter-q": _sign('<path d="M12 1.5L21.5 7V17L12 22.5L2.5 17V7Z" fill="#589632" stroke="#000000"/>', "Q", 12,
                              16.4),
    "sql-raised": _database_tag("SQL", "purple"),
    "world-www": _browser_www,
    # The icon audit: GIS drawings.
    "anno-line": _drawn(_ANNO_LINE), "anno-polygon": _drawn(_ANNO_POLYGON), "anno-marker": _drawn(_ANNO_MARKER),
    "label-eye": _label_eye, "label-unplaced": _label_unplaced,
    "text-point": _text_anno(_ANNO_MARKER[len(_CALLOUT):]),
    "text-line": _text_anno(_ANNO_LINE[len(_CALLOUT):]),
    "text-rect": _text_anno('<rect x="1.5" y="13.5" width="11" height="9" fill="#ffffff" stroke="#000000"/>'
                            '<path d="M4 16.5H10M4 19.5H8.5" fill="none" stroke="#000000"/>'),
    "intersection": _drawn(_INTERSECTION), "clip": _drawn(_CLIP), "ring-polygon": _drawn(_RING),
    "inverted-polygon": _drawn(_INVERTED), "vector-tiles": _drawn(_VECTOR_TILES), "mesh-edit": _mesh_edit,
    "layers-symdiff": _drawn(_SYMDIFF), "dissolve": _drawn(_DISSOLVE), "buffer": _drawn(_BUFFER),
    "select-invert": _drawn(_INVERT), "reverse-line": _drawn(_REVERSE), "floppies": _drawn(_FLOPPIES),
    "pencils": _drawn(_PENCILS), "undo-all": _undo_all, "histogram-cut": _drawn(_HIST_CUT),
    "scalebar": _drawn(_SCALEBAR), "measure-area": _drawn(_MEASURE_AREA), "snap-middle": _drawn(_SNAP_MIDDLE),
    "snap-end": _drawn(_SNAP_END), "elev-line": _drawn(_ELEV_LINE), "elev-above": _drawn(_ELEV_ABOVE),
    "elev-below": _drawn(_ELEV_BELOW), "hull-convex": _drawn(_HULL_CONVEX), "hull-concave": _drawn(_HULL_CONCAVE),
    "centroids": _drawn(_CENTROIDS), "simplify": _drawn(_SIMPLIFY), "tracing": _drawn(_TRACING),
    "voronoi": _drawn(_VORONOI), "interpolate": _interpolate, "temp-layer": _drawn(_TEMP_LAYER),
    "file-zip": _zip_file, "world-latitude": _crs_globe, "keyboard": _drawn(_KEYBOARD), "system": _drawn(_SYSTEM),
    "table-column": _drawn(_TABLE_COLUMN), "table-row": _drawn(_TABLE_ROW),
    "search-next": _drawn(_SEARCH_NEXT), "search-prev": _drawn(_SEARCH_PREV), "close-x": _drawn(_CLOSE_X),
    "database": _drawn(_DATABASE), "network": _network, "settings": _settings_gear, "stopwatch": _drawn(_STOPWATCH),
    "parts-join": _drawn(_PARTS_JOIN), "parts-split": _drawn(_PARTS_SPLIT),
    "web-afs": _globe_tag("AFS", "teal"), "web-ams": _globe_tag("AMS", "blue"),
    **{name: _drawn(body) for name, body in SHAPE_TOOLS.items()},
    **{name: _drawn(body) for name, body in FEATURE_TOOLS.items()},
    **{name: _drawn(body) for name, body in LAYOUT_TOOLS.items()},
}


def _flat_look_drawings():
    """The flat look: icons that read badly redrawn on the 32 unit grid
    (lines on pixel centres, slopes 1:1 or 2:1), replacing their
    drawn versions."""
    lg = _lg
    blue = lg("a", (0, "#b3cff0"), (1, "#6f9fd6"))
    green = lg("g", (0, "#b4e09f"), (1, "#5ea94d"))
    B, G, SL, GR, RED, GOLD, LG = "#2f5f96", "#2e6b2a", "#3d4650", "#8a939d", "#d9534a", "#8a6a1c", "#b0b8c1"
    frame = '<rect x="3.5" y="3.5" width="25" height="25" fill="#eef3f9" stroke="#7d8792"/>'
    bars = "".join(f'<rect x="{4.5 + 3 * k}" y="{t}" width="3" height="{27.5 - t}" fill="url(#a)" stroke="{B}"/>'
                   for k, t in enumerate((22.5, 17.5, 11.5, 6.5, 8.5, 13.5, 19.5, 23.5)))
    new = {
        "triangle": (blue, f'<path d="M16.5 4.5L28.5 27.5H4.5Z" fill="url(#a)" stroke="{B}"/>'),
        "triangles": ("",
                      '<path d="M16.5 4.5L16.5 21.5L4.5 27.5Z" fill="#b4e09f"/>'
                      '<path d="M16.5 4.5L28.5 27.5L16.5 21.5Z" fill="#7cc067"/>'
                      '<path d="M4.5 27.5L16.5 21.5L28.5 27.5Z" fill="#5ea94d"/>'
                      '<path d="M16.5 4.5V21.5M4.5 27.5L16.5 21.5L28.5 27.5" fill="none" stroke="#ffffff"/>'
                      f'<path d="M16.5 4.5L28.5 27.5H4.5Z" fill="none" stroke="{G}"/>'),
        "simplify": ("",
                     f'<path d="M4.5 12.5L8.5 8.5L12.5 12.5L16.5 8.5L20.5 12.5L24.5 8.5L28.5 12.5" fill="none" '
                     f'stroke="{LG}" class="bg"/>'
                     '<rect x="4.5" y="22.5" width="24" height="2" fill="#3d7fc8"/>'
                     + "".join(f'<rect x="{x}" y="21.5" width="4" height="4" fill="#ffffff" stroke="{SL}"/>'
                               for x in (2.5, 14.5, 26.5))),
        "feat-offset": ("",
                        f'<path d="M4.5 14.5L12.5 6.5L20.5 14.5L28.5 6.5" fill="none" stroke="{LG}" class="bg"/>'
                        '<path d="M4.5 24.5L12.5 16.5L20.5 24.5L28.5 16.5" fill="none" stroke="#2f6fb5" class="bg"/>'
                        + "".join(f'<rect x="{x - 1.5}" y="{y - 1.5}" width="3" height="3" fill="#ffffff" '
                                  f'stroke="{SL}"/>' for x, y in ((4.5, 24.5), (28.5, 16.5)))),
        "reverse-line": ("",
                         f'<path d="M4.5 9.5H24.5" fill="none" stroke="{LG}" class="bg"/>'
                         f'<path d="M23.5 5.5L28.5 9.5L23.5 13.5Z" fill="{LG}"/>'
                         '<path d="M8.5 22.5H28.5" fill="none" stroke="#2f6fb5" class="bg"/>'
                         '<path d="M9.5 18.5L4.5 22.5L9.5 26.5Z" fill="#2f6fb5"/>'
                         + "".join(f'<circle cx="{x}" cy="22.5" r="2" fill="#2f6fb5"/>' for x in (15.5, 22.5))),
        "lasso-polygon": ("",
                          f'<path d="M6.5 10.5L16.5 5.5L26.5 10.5V20.5L16.5 25.5L6.5 20.5Z" fill="#fff6d6" '
                          f'stroke="{SL}" stroke-dasharray="3 2"/>'
                          f'<path d="M5.5 23.5L3.5 28.5" fill="none" stroke="{GOLD}"/>'
                          f'<circle cx="6.5" cy="20.5" r="2.5" fill="#e3b04a" stroke="{GOLD}"/>'),
        "vector-tiles": (green, frame
                         + '<path d="M16.5 4V28M4 16.5H28" fill="none" stroke="#c5cdd6" class="bg"/>'
                         '<path d="M4 12.5H9.5L13.5 8.5H20.5L24.5 12.5V20.5L28 24" fill="none" stroke="#2f6fb5" class="bg"/>'
                         f'<path d="M9.5 18.5L13.5 21.5L12.5 26.5H6.5L5.5 21.5Z" fill="url(#g)" stroke="{G}"/>'),
        "voronoi": ("", frame
                    + '<path d="M3.5 15.5H9.5L15.5 9.5V3.5M15.5 9.5H21.5L27.5 3.5M21.5 9.5V19.5H28.5'
                    'M21.5 19.5L13.5 23.5V28.5M9.5 15.5L13.5 23.5" fill="none" stroke="#6f8fb8" class="bg"/>'
                    + "".join(f'<circle cx="{x}" cy="{y}" r="1.8" fill="{SL}"/>'
                              for x, y in ((8.5, 8.5), (19.5, 6.5), (25.5, 13.5), (16.5, 15.5), (7.5, 22.5),
                                           (22.5, 24.5)))),
        "histogram-cut": (blue, bars + f'<rect x="12" y="3" width="1" height="25" fill="{RED}"/>'
                          f'<rect x="23" y="3" width="1" height="25" fill="{RED}"/>'),
        "chart-pie-off": (blue,
                          f'<circle cx="15.5" cy="16.5" r="11" fill="url(#a)" stroke="{B}"/>'
                          f'<path d="M15.5 16.5V5.5A11 11 0 0 1 26.5 16.5Z" fill="#e3b04a" stroke="{GOLD}"/>'
                          '<path d="M4.5 4.5L28.5 28.5" fill="none" stroke="#ffffff" stroke-width="4" class="bg"/>'
                          f'<path d="M4.5 4.5L28.5 28.5" fill="none" stroke="{RED}" stroke-width="2" class="bg"/>'),
        "feat-split": (green,
                       f'<path d="M4.5 5.5H18.5L13.5 25.5H4.5Z" fill="url(#g)" stroke="{G}"/>'
                       f'<path d="M21.5 5.5H27.5V25.5H16.5Z" fill="url(#g)" stroke="{G}"/>'),
    }
    for name, drawing in new.items():
        DETAILED[name] = drawing
        PRO_DRAWN.pop(name, None)
    PRO_DRAWN["html"] = _page_tag("HTML", "orange")
    lg = _lg
    blue = lg("a", (0, "#b3cff0"), (1, "#6f9fd6"))
    B, SL, LG = "#2f5f96", "#3d4650", "#b0b8c1"

    def tracks(mirror):
        # Two 45 degree triangles, 4 units apart (clear of the gap step).
        pts = (((4.5, 6.5), (14.5, 16.5), (4.5, 26.5)), ((18.5, 6.5), (28.5, 16.5), (18.5, 26.5)))
        body = ""
        for tri in pts:
            q = [((33 - x) if mirror else x, y) for x, y in tri]
            body += (f'<path d="M{q[0][0]} {q[0][1]}L{q[1][0]} {q[1][1]}L{q[2][0]} {q[2][1]}Z" '
                     f'fill="url(#a)" stroke="{B}"/>')
        return (blue, body)

    new = {
        "simplify": ("",
                     f'<path d="M4.5 12.5L8.5 8.5L12.5 12.5L16.5 8.5L20.5 12.5L24.5 8.5L28.5 12.5" fill="none" '
                     f'stroke="{LG}" class="bg"/>'
                     '<rect x="5" y="22" width="23" height="2" fill="#3d7fc8"/>'
                     + "".join(f'<rect x="{x}" y="21.5" width="3" height="3" fill="#ffffff" stroke="{SL}"/>'
                               for x in (3.5, 15, 26.5))),
        "player-track-next": tracks(False),
        "player-track-prev": tracks(True),
        "buffer": (blue,
                   '<g transform="rotate(-45 16 16)">'
                   f'<path d="M9 11H23A5 5 0 0 1 23 21H9A5 5 0 0 1 9 11Z" fill="url(#a)" stroke="{B}"/></g>'
                   '<path d="M11 21L21 11" fill="none" stroke="#2f6fb5" class="bg"/>'
                   + "".join(f'<rect x="{x - 1.5}" y="{y - 1.5}" width="3" height="3" fill="#ffffff" '
                             f'stroke="{SL}"/>' for x, y in ((11, 21), (21, 11)))),
    }
    green = lg("g", (0, "#c4e8b3"), (1, "#8fcc78"))
    # A triangle's inscribed circle (incircle of the triangle redraw:
    # r 7.3 about (16.5, 20.2)), touching all three sides.
    new["shape-circle-3tan"] = (green,
                                '<path d="M16.5 4.5L28.5 27.5H4.5Z" fill="none" stroke="#2f6fb5" class="bg"/>'
                                '<circle cx="16.5" cy="20.2" r="7.3" fill="url(#g)" stroke="#2e6b2a"/>')
    # Side build 5: icons that still read badly at 20 px.
    tile = '<rect x="{}" y="{}" width="10" height="10" fill="#eef3f9" stroke="#7d8792"/>'
    new2 = {
        # Vector tiles: four separate tiles (3 units clear), a road over
        # the top two, a green shape in each lower one.
        "vector-tiles": (green,
                         "".join(tile.format(x, y) for x in (4.5, 18.5) for y in (4.5, 18.5))
                         + '<path d="M6.5 12.5L9.5 9.5H23.5L26.5 12.5" fill="none" stroke="#2f6fb5" class="bg"/>'
                         '<rect x="7.5" y="21.5" width="4" height="4" fill="url(#g)" stroke="#2e6b2a"/>'
                         '<rect x="21.5" y="21.5" width="4" height="4" fill="url(#g)" stroke="#2e6b2a"/>'),
        # Cut: a blue shape split along a 2:1 diagonal, its right piece
        # lighter and lifted away.
        "cut": ("",
                '<path d="M3.5 5.5H17.5L6.5 27.5H3.5Z" fill="#6aa0d8" stroke="#24548c"/>'
                '<path d="M21.5 3.5H28.5V25.5H10.5Z" fill="#a9c9ee" stroke="#24548c"/>'),
        # Dissolve: two shapes made one, their old border dashed.
        "dissolve": (green,
                     '<path d="M4.5 8.5H17.5V4.5H28.5V24.5H15.5V28.5H4.5Z" fill="url(#g)" stroke="#2e6b2a"/>'
                     '<path d="M16.5 9V24" fill="none" stroke="#ffffff" stroke-dasharray="2 2" class="bg"/>'),
        # Colour swatches: a red card lying, a yellow one at 45 degrees, a
        # blue one standing, its hole near the foot.
        "color-swatch": ("",
                         '<rect x="3.5" y="20.5" width="20" height="8" fill="#d9534a" stroke="#7a241e"/>'
                         '<path d="M20.5 26.5L26.5 20.5L12.5 6.5L6.5 12.5Z" fill="#f0c64e" stroke="#8a6a1c"/>'
                         '<rect x="19.5" y="3.5" width="9" height="25" fill="#4f8fd6" stroke="#1f4c80"/>'
                         '<rect x="23" y="24" width="2" height="2" fill="#ffffff"/>'),
        # Interpolation: a colour ramp over 3 x 3 cells, each diagonal band
        # one shape (single cells read as accents and turned loud), from
        # three points (white dots, kept round: studio_sharp._round_dots).
        "interpolate": ("",
                        "".join('<path d="' + "".join(f"M{4.5 + 8 * i} {4.5 + 8 * (k - i)}H{12.5 + 8 * i}V{12.5 + 8 * (k - i)}H{4.5 + 8 * i}Z"
                                                      for i in range(3) if 0 <= k - i < 3)
                                + f'" fill="{colour}"/>'
                                for k, colour in enumerate(("#4f8fd6", "#5fb8a8", "#8cc96e", "#f0c64e", "#e8964a")))
                        + '<rect x="4.5" y="4.5" width="24" height="24" fill="none" stroke="#5d6874"/>'
                        + "".join(f'<circle cx="{x}" cy="{y}" r="2.5" fill="#ffffff" stroke="#3d4650" data-flat="1" data-dot="1"/>'
                                  for x, y in ((9.5, 9.5), (23.5, 16.5), (16.5, 23.5)))),
        # Paint: a yellow roller, its wire handle, a grey grip, clear of
        # the bottom edge.
        "paint": ("",
                  '<rect x="4.5" y="4.5" width="19" height="7" fill="#f0c64e" stroke="#8a6a1c"/>'
                  '<path d="M23.5 8H27.5V15.5H16.5V19.5" fill="none" stroke="#5d6874" class="bg"/>'
                  '<rect x="14.5" y="19.5" width="4" height="8" fill="#a4adb7" stroke="#5d6874"/>'),
    }
    # A cube on 2:1 pixel slopes (a true isometric angle stepped
    # unevenly and its top point came out flat, as if cut off): a light
    # top, a mid left side, a darker right side.
    new2["cube"] = ("",
                    '<path d="M16.5 4.5L28.5 10.5L16.5 16.5L4.5 10.5Z" fill="#b3cff0" stroke="#2f5f96"/>'
                    '<path d="M4.5 10.5L16.5 16.5V28.5L4.5 22.5Z" fill="#7aa8dc" stroke="#2f5f96"/>'
                    '<path d="M28.5 10.5L16.5 16.5V28.5L28.5 22.5Z" fill="#5a8fcf" stroke="#2f5f96"/>')
    # Temporary layer: a layer on 2:1 pixel slopes over the dashed edge of
    # one below; the dashes drawn as three pieces (one a V through the
    # point), dashes and gaps 4 units, at least 2 px at 16 px (a dash
    # pattern on a 1 px line all but vanished).
    new2["temp-layer"] = ("",
                          '<path d="M4.5 17.5L8.5 19.5M12.5 21.5L16.5 23.5L20.5 21.5M24.5 19.5L28.5 17.5" '
                          'fill="none" stroke="#3d4650" stroke-linecap="square" stroke-linejoin="miter" class="bg"/>'
                          '<path d="M16.5 5.5L28.5 11.5L16.5 17.5L4.5 11.5Z" fill="#cfe0f3" stroke="#2f5f96"/>')
    # Clip: a dashed clip frame (dashes and gaps 4 units: at least 2 px at
    # 16 px; a dash pattern on a slanted 1 px line broke into dots) round
    # the green shape cut to it.
    new2["clip"] = ("",
                    '<path d="M9.5 9.5H20.5L24.5 13.5V24.5H14.5L9.5 19.5Z" fill="#9fd08c" stroke="#2e6b2a"/>'
                    '<path d="M4.5 8.5V4.5H8.5M12.5 4.5H19.5M23.5 4.5H27.5V8.5M27.5 12.5V19.5M27.5 23.5V27.5H23.5'
                    'M19.5 27.5H12.5M8.5 27.5H4.5V23.5M4.5 19.5V12.5" fill="none" stroke="#3d4650" '
                    'stroke-linecap="square" stroke-linejoin="miter" class="bg"/>')
    new.update(new2)
    for name, drawing in new.items():
        DETAILED[name] = drawing
        PRO_DRAWN.pop(name, None)


_flat_look_drawings()
DETAIL_EVERYWHERE = frozenset(set(DETAILED) - DETAIL_ONLY_LARGE)


# Colourful Pro drawings with darker exterior outlines: the layer stack's
# light layers faded into dark panels.
PRO_FIRM = frozenset(("stack-2", "stack-2-small"))
# Colourful Pro symbols drawn flat, without the curved shadow (boxes:
# their faces already show their shape).
PRO_FLAT = frozenset(("tree-expand", "tree-collapse", "package", "packages"))
# Colourful Pro drawings whose marks keep their own dark colour (a
# warning's !, a label's letters), not the fill's shade.
PRO_MARKS = frozenset(("alert-triangle", "abc", "label-eye", "label-unplaced"))
# Colourful Pro drawings of letters: their lines are not widened nor
# sharpened (that distorted the letters).
PRO_TEXT = frozenset(("file-type-pdf", "file-type-csv", "file-type-svg", "html", "world-www", "api",
                      "binary", "decimal", "number-123", "abc", "label-eye", "label-unplaced", "text-point",
                      "text-line", "text-rect"))
# Colourful Pro symbols drawn straight in device pixels (_tree_px), so they
# are exactly symmetric at every size.
PRO_PIXEL = frozenset(("tree-expand", "tree-collapse"))
# Colourful Pro drawings kept at their own size (not enlarged to fill the
# square): a lone point would grow far beyond its kin's vertices.
PRO_NATIVE = frozenset(("layer-point",))


def _tree_px(expand, size, mode):
    """Expand All (two triangles pointing away from the middle) or Collapse
    All (towards it) at `size` px, every edge placed so they are exactly
    symmetric: the gap between them odd on an odd height, even on an even
    one, the triangles centred. The height is a pixel short from 20 px, as
    Colourful Pro's other icons (studio_pro.upgrade)."""
    height = size - 1 if size >= 20 else size
    line = 1 if height % 2 else 2
    gap = max(1, round(height * 0.07))
    tall = (height - line - 2 * gap) // 2
    top = (height - (2 * tall + 2 * gap + line)) // 2
    half = tall + (0.5 if size % 2 else 0)
    cx = size / 2
    lower = top + tall + 2 * gap + line

    def triangle(base, apex):
        return f'<path d="M{_num(cx - half)} {base}H{_num(cx + half)}L{_num(cx)} {apex}Z" fill="#6193c9"/>'
    if expand:
        shapes = triangle(top + tall, top) + triangle(lower, lower + tall)
    else:
        shapes = triangle(top, top + tall) + triangle(lower + tall, lower)
    # The gap where the centre line was is kept, so the triangles stay
    # exactly symmetric (mode is kept for callers).
    del mode
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            + shapes + '</svg>')
# (share of the way to black, None for pure black; extra width of
# Colourful lines in device pixels; width of detailed drawings' edges).
OUTLINE_LOOKS = {
    "crisp": (None, 0.0, 1.0),
    "medium": (0.65, 0.0, 1.0),
    "soft": (0.2, 0.0, 1.0),
    "pro": (None, 0.0, 1.0),
}
# The outline style of the icon being drawn, per thread (masks are drawn in
# worker threads while the GUI thread may draw an icon of another style).
_DRAWING = threading.local()


@contextlib.contextmanager
def _outlined(outline):
    """Draw in the outline style `outline` (OUTLINE_STYLES; None: the
    default) within the block."""
    previous = getattr(_DRAWING, "outline", DEFAULT_OUTLINE)
    _DRAWING.outline = outline if outline in OUTLINE_LOOKS else DEFAULT_OUTLINE
    try:
        yield
    finally:
        _DRAWING.outline = previous


def _look():
    return OUTLINE_LOOKS[getattr(_DRAWING, "outline", DEFAULT_OUTLINE)]


def _outline_color(edge, mode):
    """The outline drawn for an object whose own edge colour is `edge`: pure
    black, or that colour moved so that _deepen (which deepens it again)
    brings it to the style's share of the way to black: towards black, or
    for a share below _deepen's, lightened beforehand."""
    share = _look()[0]
    if share is None:
        return OUTLINE
    factor = (1 - share) / (1 - OUTLINE_DEEPEN[mode])
    if factor <= 1:
        return _mix(edge, "#000000", 1 - factor)
    lifted = "#" + "".join(f"{min(255, round(int(edge[i:i + 2], 16) * factor)):02x}" for i in (1, 3, 5))
    # So light that _deepen would leave it (or clipped at white): the
    # share itself, as drawn (a light grid line on a page).
    if _luminance(lifted) > 0.55 or "ff" in (lifted[1:3], lifted[3:5], lifted[5:7]):
        return _mix(edge, "#000000", share)
    return lifted


def _material(name, mode, sign):
    """(fill colour or None, line colour or None for the theme's icon
    colour, fill open lines too) of a part's material on a `mode` ("light"
    or "dark") theme, in a sign or not: a filled shape outlined in black
    (OUTLINE), unless its line is its fill's own colour."""
    fill, line, whole = _material_colors(name, mode, sign)
    glass = name.rstrip("/!~") == "glass"
    if fill and (line != fill or glass):
        line = _outline_color(COLOR_HUES["blue"][2] if glass or not line else line, mode)
    return fill, line, whole


def _material_colors(name, mode, sign):
    """_material, the line in the hue's own edge colour."""
    if name == "ink":
        return None, None, False
    if name.endswith("~"):
        # Filled, its line in the fill's colour: no outline.
        fill, _line, whole = _material(name[:-1], mode, sign)
        return fill, fill, whole
    base = name.rstrip("/!")
    whole = name.endswith("!")
    line_only = name.endswith("/")
    hue = MATERIAL_HUES[base]
    if hue == "white":
        return (None if line_only else "#ffffff"), "#ffffff", whole
    if hue == "dark":
        return None, DARK_MARK, whole
    if hue in ("paper", "sheet"):
        fill, edge = PAPER[mode]
        if hue == "sheet" and mode == "dark":
            fill = SHEET_DARK
        return (None if line_only else fill), edge, whole
    if hue == "glass":
        return (None if line_only else GLASS), None, whole
    light, medium, edge = COLOR_HUES[hue]
    if line_only:
        return None, medium if mode == "dark" else edge, whole
    if sign:
        return medium, medium, whole
    return (medium if base.endswith("S") or base == "folder" else light), edge, whole


def _area(segments):
    """The area of a path's bounding box, in square units."""
    left, top, right, bottom = _extent(segments)
    return (right - left) * (bottom - top)


def _extent(segments):
    """(left, top, right, bottom) of a path's segments, in units."""
    xs, ys = [], []
    here = start = (12.0, 12.0)
    for segment in segments:
        if segment[0] == "Z":
            here = start
            continue
        if segment[0] == "A":
            points = _arc_points(*here, segment[1], segment[2], *segment[4:8])
        elif segment[0] == "C":
            points = [segment[1:3], segment[3:5], segment[5:7]]
        else:
            points = [segment[1:3]]
        for x, y in points:
            xs.append(x)
            ys.append(y)
        here = (segment[-2], segment[-1])
        if segment[0] == "M":
            start = here
    return (min(xs), min(ys), max(xs), max(ys)) if xs else (0.0, 0.0, 0.0, 0.0)


def _luminance(color):
    """Relative luminance (WCAG) of a #rrggbb colour."""
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(int(color[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _legible(candidates, under):
    """The first of `candidates` that reads on the fill colour `under`
    (DETAIL_CONTRAST), else the one that reads best."""
    for color in candidates:
        if _contrast(color, under) >= DETAIL_CONTRAST:
            return color
    return max(candidates, key=lambda color: _contrast(color, under))


def _color_body(glyph, mode, ink, draw, mark=None):
    """A glyph's parts in colour as SVG: (the coloured parts, the ink parts
    in `ink`), drawn by draw(segments) -> path data, and marks, dots and
    discs by mark(segments, kind) -> (path data, width) when given (see
    _mark_drawer; without it they are drawn like any part). Every fill
    comes first, the largest first (a body under its window), then the
    lines."""
    recipe = COLOR_RECIPES.get(glyph, ("ink",))
    sign = glyph in SIGNS
    paths = _color_paths(glyph)
    parts = [_material(recipe[min(i, len(recipe) - 1)], mode, sign) for i in range(len(paths))]
    # The fills, to give the details drawn on them a colour that reads.
    areas = [
        (_extent(shape), fill)
        for (segments, attrs), (fill, _line, whole) in zip(paths, parts)
        if fill and "fill=" not in attrs and 'class="disc"' not in attrs
        for shape, closed in _subpaths(segments) if closed or whole
    ]
    fills, colored, inked = [], [], []
    for i, (segments, attrs) in enumerate(paths):
        fill, line, whole = parts[i]
        kind = next((k for k in ("mark", "dot", "disc", "bolddot", "bold") if f'class="{k}"' in attrs), None)
        # Signs keep their designed marks (white on the disc).
        if not sign and (fill is None or "fill=" in attrs) and kind != "disc":
            line = _on_fill(segments, line, areas, mode, recipe[min(i, len(recipe) - 1)])
        lines = colored if line else inked
        if kind and mark is not None:
            d, width = mark(segments, kind)
            if kind == "disc":
                # A filled dot: its own colour, else a little deeper than
                # its hue's body.
                own = re.search(r'fill="(#[0-9a-fA-F]{6})"', attrs)
                color = own.group(1) if own else _mix(fill, "#000000", 0.12)
                colored.append(f'<path d="{d}" fill="{color}" stroke="none" class="bg"/>')
            elif kind in ("bold", "bolddot"):
                lines.append(f'<path d="{d}" fill="{line or ink}" stroke="none" class="bg"/>')
            elif kind == "dot":
                lines.append(f'<path d="{d}" fill="{line or ink}" stroke="none" class="bg"/>')
            else:
                lines.append(f'<path d="{d}" stroke="{line or ink}" stroke-width="{width}" '
                             'stroke-linecap="square" class="bg"/>')
            continue
        if "fill=" in attrs:
            # A part the glyph fills itself (a dot): solid, like its line.
            lines.append(f'<path d="{draw(segments)}" fill="{fill or line or ink}" stroke="none"/>')
            continue
        if fill:
            for shape, closed in _subpaths(segments):
                if closed or whole:
                    # Flat, as ArcGIS Pro's icons (no top-to-bottom shading
                    # since 1.4; _shading then has nothing to define).
                    fills.append((-_area(shape), i, f'<path d="{draw(shape)}" fill="{fill}" stroke="none"/>'))
        # A coloured line standing on the window, not the edge of a fill nor
        # a detail on one (a route, an arrow, a curve): marked so that
        # _deepen leaves its colour, which reads on light and dark windows.
        # Likewise a line in its fill's own colour ("name~"): no outline.
        free = ' class="bg"' if line and ((fill is None and not _covered(segments, areas)) or line == fill) else ""
        heavy = ' data-heavy="1"' if 'class="heavy"' in attrs else ""
        lines.append(f'<path d="{draw(segments)}" stroke="{line or ink}"{free}{heavy}/>')
    return [path for _, _, path in sorted(fills)] + colored, inked


def _covered(segments, areas):
    """Whether a part lies within one of the fills `areas` (as _on_fill
    finds the fill under a detail)."""
    left, top, right, bottom = _extent(segments)
    return any(left >= area[0] - 0.5 and top >= area[1] - 0.5 and right <= area[2] + 0.5 and bottom <= area[3] + 0.5
               for area, _fill in areas)


def _on_fill(segments, line, areas, mode, material):
    """The colour of a detail (a part without a fill of its own): `line`
    (None: the theme's icon colour), or, when it lies on a fill it does
    not read on, a deeper shade of its hue, dark grey or white."""
    left, top, right, bottom = _extent(segments)
    under = [
        (area, fill) for area, fill in areas
        if left >= area[0] - 0.5 and top >= area[1] - 0.5 and right <= area[2] + 0.5 and bottom <= area[3] + 0.5
    ]
    if not under:
        return line
    # The smallest fill holding it lies on top.
    _area_box, color = min(under, key=lambda item: (item[0][2] - item[0][0]) * (item[0][3] - item[0][1]))
    # Since 1.6 as dark as the outlines (_outline_color), in its own hue or
    # that of the fill under it; white and dark marks keep their colour.
    if material.rstrip("/!~") not in ("white", "dark"):
        hue = MATERIAL_HUES.get(material.rstrip("/!~"))
        if hue not in COLOR_HUES:
            hue = FILL_HUES.get(color)
        return _outline_color(COLOR_HUES[hue][2] if hue in COLOR_HUES else "#4a5058", mode)
    # The theme's icon colour is drawn in one layer for every theme: it
    # must read in both kinds of theme, or the detail gets a fixed colour.
    current = [line] if line else list(THEME_INK.values())
    if min(_contrast(c, color) for c in current) >= DETAIL_CONTRAST:
        return line
    # A detail keeps to its own hue, or that of the fill under it (an ink
    # detail): its edge, then that edge deepened, as professional colour
    # sets draw a globe's meridians in deep blue and a page's lines in
    # grey. Near-black only when no shade of the hue reads.
    hue = MATERIAL_HUES.get(material.rstrip("/!"))
    if hue not in COLOR_HUES:
        hue = FILL_HUES.get(color)
    deeper = []
    if hue in COLOR_HUES:
        edge = COLOR_HUES[hue][2]
        deeper = [edge, _mix(edge, "#000000", DEEP), _mix(edge, "#000000", 2 * DEEP)]
    return _legible(deeper + [DARK_MARK, "#ffffff"], color)


def render_icon_color(spec, colors, scale=SCALE, mode="light", outline=None):
    """The Colourful version of render_icon (same glyph placement and
    badges) for a `mode` theme, its outlines in the style `outline`: ink
    parts in colors["icon"]. Detailed glyphs are drawn detailed: this SVG
    serves the large sizes without a pre-rendered PNG."""
    # Colourful Pro is drawn in device pixels only: the scalable fallback
    # (shown until the pre-rendered PNGs are ready) is plain Colourful with
    # soft outlines in each object's own colour, close to Colourful Pro (the
    # medium look's dark outlines flashed black on every new install).
    if outline == PRO_OUTLINE and _color_spec(spec)[0] in PRO_DRAWN:
        # Its black sketch lines in the outline colours Colourful Pro gives
        # them (they showed black until the final icons were drawn).
        try:
            from . import studio_pro  # pylint: disable=import-outside-toplevel
        except ImportError:  # loaded outside the plugin package (previews)
            import studio_pro  # pylint: disable=import-outside-toplevel
        studio_pro.AA.keep = True   # font glyphs stay in the drawing (no finish_icon here)
        try:
            return studio_pro.fallback_outlines(PRO_DRAWN[_color_spec(spec)[0]](24, mode))
        finally:
            studio_pro.AA.keep = False
    with _outlined(PRO_FALLBACK if outline == PRO_OUTLINE else outline):
        return _render_color(spec, colors, scale, mode)


def _render_color(spec, colors, scale, mode):
    """render_icon_color in the current outline style."""
    glyph, badge = _color_spec(spec)
    if glyph in DETAILED:
        # Scalable: its edges scale with it (no device pixel to keep to).
        return _detailed_px(glyph, badge, 24, 1, "all", colors["accent"], colors["danger"], mode, hairline=False)
    if badge:
        scale, transform = BADGED_SCALE, f"translate(0.2 0.2) scale({BADGED_SCALE})"
    else:
        reach = _color_reach(glyph)
        if reach > 0:
            scale = min(scale, (12 - STROKE / 2) / reach)
        offset = round(12 * (1 - scale), 3)
        transform = f"translate({offset} {offset}) scale({scale})"
    stroke = round(STROKE / scale, 3)
    colored, inked = _color_body(glyph, mode, colors["icon"], _plain_path)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
             f'fill="none" {COLOR_STROKE}>']
    mask = ""
    if badge:
        center, hole = _badge_hole(24) if badge in COLOR_BADGE_MARKS else (BADGE_CENTER, BADGE_RADIUS + BADGE_GAP)
        parts.append(_badge_mask(center, hole, 24))
        mask = ' mask="url(#b)"'
    # Coloured edges and details finer than ink lines (see color_stroke_px).
    fine = stroke if glyph in SIGNS else round(stroke * 2 / 3, 3)
    coloured = f'<g stroke-width="{fine}">{"".join(colored)}</g>'.replace(
        ' data-heavy="1"', f' stroke-width="{round(fine * 2, 3)}"')
    body = _deepen(coloured, mode) + "".join(inked)
    parts.append(_shading(body))
    parts.append(f'<g{mask}><g transform="{transform}" stroke-width="{stroke}">{body}</g></g>')
    if badge in COLOR_BADGE_MARKS:
        parts.append(_disc_badge(COLOR_BADGE_MARKS[badge], mode, 24))
    elif badge:
        fill = colors["danger"] if badge == "x" else colors["accent"]
        parts.append(f'<circle cx="{BADGE_CENTER}" cy="{BADGE_CENTER}" r="{BADGE_RADIUS}" fill="{fill}"/>')
    parts.append("</svg>")
    return _finish("".join(parts), 24, colors["icon"], mode)


# Since 1.6 every colour darker than this (luminance) is pure black, the
# theme's icon colour excepted: near-black edges read soft beside black ones
# (with pure-black outlines only).
BLACK_BELOW = 0.07
# Small markers (vertices, the model designer's boxes: no wider or higher
# than this share of the icon) in vivid colours instead of the medium
# tones, which sank beside their black outlines.
MARKER_SHARE = 0.3
VIVID = {"blue": "#3a8ef0", "green": "#3fb54e", "amber": "#f5b82a",
         "orange": "#f58a35", "purple": "#9b67e6", "teal": "#22b8a8"}
_VIVID = {COLOR_HUES[hue][1]: vivid for hue, vivid in VIVID.items()}
_COLOR = re.compile(r'(stroke|fill|stop-color)="(#[0-9a-fA-F]{6})"')
_SOLID = re.compile(r'<path d="([^"]*)" fill="(#[0-9a-fA-F]{6})" stroke="none"/>')
_BOX_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "A": 7, "Z": 0}
_BOX_TOKEN = re.compile(r"[A-Za-z]|-?\d*\.?\d+")


def _box(d):
    """(left, top, right, bottom) of the end points of path data `d`."""
    tokens, xs, ys, i, command = _BOX_TOKEN.findall(d), [], [], 0, None
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i].upper()
            i += 1
            if command == "Z":
                continue
        count = _BOX_ARGS.get(command, 2)
        args = [float(v) for v in tokens[i:i + count]]
        i += count
        if len(args) >= 2:
            xs.append(args[-2])
            ys.append(args[-1])
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def _finish(svg, size, ink, mode="light"):  # pylint: disable=unused-argument
    """A Colourful icon's last touches: near-black colours black
    (BLACK_BELOW), small markers vivid (MARKER_SHARE)."""
    ink = ink.lower()

    black_below = BLACK_BELOW if _look()[0] is None else 0

    def black(match):
        color = match.group(2).lower()
        if color == ink or _luminance(color) >= black_below:
            return match.group(0)
        return f'{match.group(1)}="#000000"'

    def vivid(match):
        color, box = match.group(2).lower(), _box(match.group(1))
        if color in _VIVID and box and box[2] - box[0] <= size * MARKER_SHARE and box[3] - box[1] <= size * MARKER_SHARE:
            return match.group(0).replace(match.group(2), _VIVID[color])
        return match.group(0)
    return _SOLID.sub(vivid, _COLOR.sub(black, svg))


# Glyphs drawn simpler at small sizes (panel tool rows, menus): up to
# SMALL_VARIANT_MAX device pixels per screen line width.
# Rule for every icon: its colours never change with its size. A smaller
# drawing may have fewer details (SMALL_VARIANTS, DETAIL_ONLY_LARGE), but
# each object keeps the colour it has at large sizes.
SMALL_VARIANTS = {"stack-2": "stack-2-small"}
SMALL_VARIANT_MAX = 20


def _small_variant(spec, size, width):
    """`spec` with its glyph's simpler drawing at small sizes."""
    glyph, badge = _color_spec(spec)
    if glyph in SMALL_VARIANTS and size <= SMALL_VARIANT_MAX * (width or 1):
        return SMALL_VARIANTS[glyph] + (f"+{badge}" if badge else "")
    return spec


def render_icon_color_px(spec, size, scale=SCALE, width=None, layer="all", ink="#000000",
                         accent="#000000", danger="#000000", mode="light", outline=None, page=None):
    """The Colourful version of render_icon_px for a `mode` theme, on the
    same pixel grid, its outlines in the style `outline` (OUTLINE_STYLES).
    `page`: the colour (RGB 0-1) Colourful Pro icons are judged against
    (the theme's ribbon; default studio_pro.CALM_PAGE[mode]).
    `layer`: "color" draws the coloured parts and the badge marks (fixed
    colours), "ink" the ink parts in `ink` (a mask the theme tints), "all"
    everything (badge dots in `accent` and `danger`).
    Colourful Pro (`outline` PRO_OUTLINE) draws everything in the colour
    layer, its ink in the theme's usual ink (THEME_INK), and nothing in the
    ink layer: its shading covers ink lines too."""
    spec = _small_variant(spec, size, width)
    if outline == PRO_OUTLINE:
        if layer == "ink":
            return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
                    f'viewBox="0 0 {size} {size}"/>')
        try:
            from . import studio_pro  # pylint: disable=import-outside-toplevel
        except ImportError:  # imported on its own (tools/)
            import studio_pro  # pylint: disable=import-outside-toplevel
        # v1.8: sharp and on the pixel grid (studio_sharp), the last pixel
        # step on the finished icon.
        studio_pro.aa_clear()
        with studio_pro.studio_sharp.drawing(spec, mode):
            out = studio_pro.finish_icon(_pro_color_px(spec, size, scale, width, mode), size, mode, page)
        if spec in SPEC_BADGE_KINDS:
            at = out.rfind("</svg>")
            out = out[:at] + _ring_badge(spec, size, mode) + out[at:]
        return out
    with _outlined(outline):
        return _finish(_render_color_px(spec, size, scale, width, layer, ink, accent, danger, mode), size, ink, mode)


def _pro_color_px(spec, size, scale, width, mode):
    """render_icon_color_px's colour layer in Colourful Pro, the icon's
    size known to the drawings meanwhile (_ICON_TARGET: details shown only
    on large icons)."""
    before = getattr(_ICON_TARGET, "size", None)
    _ICON_TARGET.size = size
    try:
        return _pro_color_px_at(spec, size, scale, width, mode)
    finally:
        _ICON_TARGET.size = before


def _pro_color_px_at(spec, size, scale, width, mode):
    try:
        from . import studio_pro  # pylint: disable=import-outside-toplevel
    except ImportError:  # imported on its own (tools/)
        import studio_pro  # pylint: disable=import-outside-toplevel
    pro_ink = THEME_INK.get(mode, THEME_INK["light"])

    def draw(px):
        # Badge dots in the accent and danger colours stay in their
        # masks; the screen's line width is kept at every px.
        return render_icon_color_px(spec, px, scale, width, "all", pro_ink, "none", "none", mode, "crisp")
    glyph, badge = _color_spec(spec)
    line = stroke_px(size) if width is None else width
    if glyph in PRO_DRAWN:
        _ICON_TARGET.size = size
        try:
            return _pro_drawn(glyph, badge, size, pro_ink, line, mode)
        finally:
            _ICON_TARGET.size = None
    if glyph in PRO_PIXEL and not badge:
        return studio_pro.upgrade(lambda px: _tree_px(glyph == "tree-expand", px, mode), size, pro_ink,
                                  fill=False, line=line, shade=False)
    if badge in COLOR_BADGE_MARKS:
        # A coloured dot badge: the drawing alone enlarged to fill the
        # square like any other icon, then the hole and the dot in the
        # corner (badged icons looked smaller than their neighbours).
        def plain(px):
            return render_icon_color_px(glyph, px, scale, width, "all", pro_ink, "none", "none", mode, "crisp")
        body = studio_pro.upgrade(plain, size, pro_ink, fill=True, bright=glyph in PRO_BRIGHT, line=line,
                                  shade=glyph not in PRO_FLAT, firm=glyph in PRO_FIRM,
                                  marks=glyph in PRO_MARKS, text=glyph in PRO_TEXT, dark=mode == "dark")
        return _pro_badged(body, badge, size, glyph)
    # Other badges (drawn in the accent masks) keep the drawing's place,
    # so the masks line up.
    return studio_pro.upgrade(draw, size, pro_ink, fill=not badge and glyph not in PRO_NATIVE,
                              bright=glyph in PRO_BRIGHT, line=line,
                              shade=glyph not in PRO_FLAT, firm=glyph in PRO_FIRM,
                              marks=glyph in PRO_MARKS, text=glyph in PRO_TEXT, dark=mode == "dark")


_IMAGE = re.compile(r"<image\b[^>]*/>")


# A PRO_DRAWN glyph may have a variant drawn when it carries a badge (name + this).
BADGED_VARIANT = "~badged"


def _pro_drawn(glyph, badge, size, pro_ink, line, mode):
    """render_icon_color_px for a PRO_DRAWN glyph in Colourful Pro."""
    try:
        from . import studio_pro  # pylint: disable=import-outside-toplevel
    except ImportError:  # imported on its own (tools/)
        import studio_pro  # pylint: disable=import-outside-toplevel
    drawn = PRO_DRAWN[glyph]
    if badge and glyph + BADGED_VARIANT in PRO_DRAWN:   # a drawing of its own under a badge (puzzle: no hole)
        drawn = PRO_DRAWN[glyph + BADGED_VARIANT]
    own = f"{glyph}+{badge}" in SPEC_BADGE_KINDS          # a badge of its own colour (plugins)
    if badge and badge not in COLOR_BADGE_MARKS and not own:
        # A badge drawn in the accent masks (an active dot): the drawing in
        # the badged place, the hole cut, no dot here. Exact drawings stay
        # at their own size and place (scaled, their pixels tore).
        def place(px):
            return drawn(px, mode) if glyph in PIXEL_EXACT else _badged_place(drawn(px, mode), px)
        body = studio_pro.upgrade(place, size, pro_ink,
                                  fill=False, line=line, dark=mode == "dark")
        return _pro_holed(body, size)
    # Exact drawings (studio_pixel) are drawn at the icon's own size: a
    # larger in-between size would move their points off the pixel grid.
    body = studio_pro.upgrade(lambda px: drawn(px, mode), size, pro_ink, fill=glyph not in PIXEL_EXACT,
                              line=line, dark=mode == "dark")
    return _pro_badged(body, badge, size, glyph, mode) if badge in COLOR_BADGE_MARKS or own else body


_SVG_OPEN = re.compile(r"(<svg\b[^>]*>)(.*)(</svg>)", re.S)


def _badged_place(svg, px):
    """A PRO_DRAWN SVG (24 unit grid) moved to where badged drawings sit
    (_render_color_px's place), its lines still one device pixel."""
    badged = BADGED_SCALE_SMALL if px <= 20 else BADGED_SCALE
    head, body, tail = _SVG_OPEN.match(svg).groups()
    return (f'{head}<g transform="translate(.2 .2) scale({badged})" stroke-width="{24 / px / badged:.4f}">'
            f'{body}</g>{tail}')


def _pro_holed(body, size):
    """A Colourful Pro drawing with the hole for an accent-mask badge cut
    out of its corner (the dot is drawn in the mask)."""
    image = _IMAGE.search(body)
    if image is None:  # no numpy: plain Colourful
        return body
    px = size / 24
    center, radius = _snap_circle(BADGE_CENTER * px, BADGE_RADIUS * px)
    hole = radius + max(1, round(BADGE_GAP * px))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            + _badge_mask(center, hole, size) + f'<g mask="url(#b)">{image.group(0)}</g></svg>')


def _ring_badge_place(size):
    """(centre, hole radius) of a ringed badge: a pixel further in, the
    hole a pixel wider than a plain badge's."""
    center, hole = _badge_hole(size)
    return center - 1, hole + 1


def _ring_badge(spec, size, mode):
    """A ringed badge dot (SPEC_BADGE_KINDS) as SVG circles: drawn after the
    pixel passes, which broke a two-colour disc apart."""
    color = BADGE_COLORS[SPEC_BADGE_KINDS[spec]]
    color = RING_BADGE_COLOURS.get(color, color)
    center, _hole = _ring_badge_place(size)
    r = _badge_size(size) / 2
    edge = SPEC_BADGE_RING["dark" if mode == "dark" else "light"]
    return (f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(r + 1)}" fill="{edge}"/>'
            f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(r)}" fill="{color}"/>')


def _pro_badged(body, badge, size, glyph=None, mode="light"):
    """A Colourful Pro drawing (an SVG holding its PNG) with a dot badge:
    a hole cut around the corner and the dot, in Colourful Pro's colours."""
    try:
        from . import studio_pro  # pylint: disable=import-outside-toplevel
    except ImportError:  # imported on its own (tools/)
        import studio_pro  # pylint: disable=import-outside-toplevel
    image = _IMAGE.search(body)
    if image is None:  # no numpy: plain Colourful
        return body
    center, hole = _badge_hole(size)
    mark = COLOR_BADGE_MARKS.get(badge, badge)
    color = BADGE_COLORS[SPEC_BADGE_KINDS.get(f"{glyph}+{badge}") or BADGE_KINDS.get(mark, "other")]
    ring = f"{glyph}+{badge}" in SPEC_BADGE_KINDS
    if ring:   # the hole a pixel wider; the ringed dot is laid on the finished icon (_ring_badge)
        center, hole = _ring_badge_place(size)
        sign = ""
    elif mark in ARROW_MARKS:
        sign = _arrow_badge(mark, center, _badge_size(size), color)
    else:
        r = _badge_size(size) / 2 - 0.5
        sign = (f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(r)}" fill="{color}" '
                f'stroke="{studio_pro._badge_edge(color)}" stroke-width="1"/>')  # pylint: disable=protected-access
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            + _badge_mask(center, hole, size) + f'<g mask="url(#b)">{image.group(0)}</g>' + sign + '</svg>')


# Badges for a direction: an arrow in the badge's corner, not a dot, so
# import and export (download and upload) differ: down (import,
# download) points down, out and up (export, upload) point up.
ARROW_MARKS = {"down": 1, "out": -1, "up": -1}


def _arrow_badge(mark, center, d, color):
    """A solid arrow `d` px high and wide centred on `center` (the badge
    dot's place), pointing down or up (ARROW_MARKS), on whole pixels."""
    half = d / 2
    stem = max(0.5, round(d / 3) / 2)
    way = ARROW_MARKS[mark]
    # The stem on one half, the head (as wide as the badge) on the other.
    tip, base, tail = center + way * half, center, center - way * half
    c = center
    path = (f"M{_num(c - stem)} {_num(tail)}H{_num(c + stem)}V{_num(base)}H{_num(c + half)}"
            f"L{_num(c)} {_num(tip)}L{_num(c - half)} {_num(base)}H{_num(c - stem)}Z")
    return f'<path d="{path}" fill="{color}" stroke="none"/>'


def _render_color_px(spec, size, scale, width, layer, ink, accent, danger, mode):
    """render_icon_color_px before _finish."""
    glyph, badge = _color_spec(spec)
    px = size / 24
    width = stroke_px(size) if width is None else width
    if _detailed_at(glyph, size):
        return _detailed_px(glyph, badge, size, color_ink_px(width), layer, accent, danger, mode)
    if badge:
        badged = BADGED_SCALE_SMALL if size <= 20 else BADGED_SCALE
        unit = badged * px

        def place(x, y):
            return (0.2 + badged * x) * px, (0.2 + badged * y) * px
    else:
        reach = _color_reach(glyph)
        unit = scale * px
        if reach > 0:
            unit = min(unit, (size / 2 - width / 2) / reach)
        middle = size / 2

        def place(x, y):
            return middle + (x - 12) * unit, middle + (y - 12) * unit
    def snapper(line):
        # Lines of odd width sit on pixel centres, even ones on pixel edges.
        offset = 0.5 if line % 2 else 0.0
        low, high = line / 2, size - line / 2
        if glyph in UNSNAPPED:
            return lambda value: min(max(value, low), high)
        return lambda value: min(max(math.floor(value - offset + 0.5) + offset, low), high)

    # Ink lines and badge marks (color_ink_px), on their own grid.
    ink_width = color_ink_px(width)
    snap = snapper(ink_width)
    # A sign's mark is a symbol, not an edge: it keeps the screen's width.
    thin = width if glyph in SIGNS else color_stroke_px(width)
    snap_thin = snapper(thin)
    # The coloured parts are drawn finer than the ink ones, each on the
    # grid of its own width so both stay sharp.
    mark = _mark_drawer(size, place)
    colored = inked = ""
    if layer != "ink":
        colored = "".join(
            _color_body(glyph, mode, ink, lambda segments: _snapped_path(segments, place, snap_thin, unit), mark)[0])
        # Heavy lines (a page's letters): from 20 px twice the line, moved
        # half a pixel so the even width covers whole pixels; smaller, the
        # line itself (twice ran the letters together). Whole pixels only:
        # 1.5 px left a dark fringe around the letters.
        if size >= HEAVY_FROM:
            heavy = f' stroke-width="{2 * thin}"' + (' transform="translate(.5 .5)"' if thin % 2 else "")
        else:
            heavy = ""
        colored = colored.replace(' data-heavy="1"', heavy)
    if layer != "color":
        inked = "".join(
            _color_body(glyph, mode, ink, lambda segments: _snapped_path(segments, place, snap, unit), mark)[1])
    extra = _look()[1]
    drawn = _num(ink_width + extra)
    fine = _deepen(f'<g stroke-width="{_num(thin + extra)}">{colored}</g>', mode) if colored else ""
    body = fine + inked
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}" fill="none" {COLOR_STROKE}>',
        _shading(body),
    ]
    mask = ""
    if badge:
        if badge in COLOR_BADGE_MARKS:
            center, hole = _badge_hole(size)
        else:
            center, radius = _snap_circle(BADGE_CENTER * px, BADGE_RADIUS * px)
            hole = radius + max(1, round(BADGE_GAP * px))
        parts.append(_badge_mask(center, hole, size))
        mask = ' mask="url(#b)"'
    parts.append(f'<g{mask} stroke-width="{drawn}">{body}</g>')
    if badge in COLOR_BADGE_MARKS and layer in ("color", "all"):
        parts.append(_disc_badge(COLOR_BADGE_MARKS[badge], mode, size))
    elif badge and badge not in COLOR_BADGE_MARKS and layer == "all":
        fill = danger if badge == "x" else accent
        parts.append(f'<circle cx="{_num(center)}" cy="{_num(center)}" r="{_num(radius)}" fill="{fill}"/>')
    parts.append("</svg>")
    return "".join(parts)


# ---- v1.9: drawings exactly on the pixel grid (studio_pixel) ---------------
# The arrows (solid, coloured by direction), the polygons with holes
# (a square, a square hole) and the icons that now show what they do (label
# mask, transparency, joins, relations, gamma, hillshade, the zooms, label
# tools, ...). Colourful Pro only; the other styles draw GLYPH_ALIASES.
def _pixel_drawn(body):
    def draw(px, mode):  # pylint: disable=unused-argument
        return studio_pixel.svg_at(body, px)
    return draw


PIXEL_EXACT = studio_pixel.drawings({
    "vertex": _vertex, "dot": _dot, "label_tag": _label_tag, "abc": _abc, "font": _FONT, "glass": GLASS,
    "blue": _BLUE_LINE, "green": _GREEN_FILL, "pale_green": _PALE_GREEN, "yellow": _YELLOW, "slate": _SLATE,
    "red": _RED,
})
for _name, _body in PIXEL_EXACT.items():
    PRO_DRAWN[_name] = _pixel_drawn(_body)


# ---- v1.9 (8.12.2026): drawings decided pixel by pixel (studio_pxicons) ----
# 144 Colourful Pro icons (polygons as squares, text tools, charts, line
# styles, clocks, chains, labels, shape tools, ...) drawn in device pixels at
# each size: bodies with a 1 px edge, every line 1 px, no blended pixels.
# They replace the studio_pixel drawings of the same name. Colourful Pro
# only; Monochrome and Classic keep their glyphs.
try:
    from . import studio_pxicons
except ImportError:  # imported on its own (tools/)
    import studio_pxicons  # pylint: disable=import-error


def _px_drawn(name):
    def draw(px, mode):
        return studio_pxicons.svg(name, px, mode)
    return draw


PX_SPEC_OWN = studio_pxicons.SPEC_OWN
for _name in studio_pxicons.ICONS:
    PRO_DRAWN[_name] = _px_drawn(_name)
    PIXEL_EXACT[_name] = "pixel"
    COLOR_BADGED.pop(_name, None)
try:
    from . import studio_pro as _studio_pro
except ImportError:  # imported on its own (tools/)
    import studio_pro as _studio_pro  # pylint: disable=import-error
_studio_pro.EXACT_SPECS.update(PIXEL_EXACT)
_studio_pro.DRAWN_BADGES.update(COLOR_BADGE_MARKS)
