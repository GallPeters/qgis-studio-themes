# Qt project of the plugin's translations. It only compiles them:
#
#     lrelease-pro i18n/qgis_studio_themes.pro
#
# writes a .qm file next to every .ts file of this folder, new languages
# included (as tools/update_translations.py --compile does). QGIS does not
# need this file.
#
# The .ts files are updated by tools/update_translations.py, never by
# lupdate: most texts are in tables (studio_ribbon.TABS, LABELS_BY_NAME...)
# that lupdate cannot read, so it would mark their translations as obsolete.
# That is why they are listed in EXTRA_TRANSLATIONS, which lrelease compiles
# and lupdate leaves alone, and not in TRANSLATIONS.

TEMPLATE = aux

SOURCES = $$files(../*.py)

EXTRA_TRANSLATIONS = $$files(qgis_studio_themes_*.ts)
