"""Translations of the plugin's own texts.

The source texts are English. A translation is a compiled Qt file,
i18n/qgis_studio_themes_<language>.qm, loaded by install_translator() when
the plugin starts and dropped by remove_translator() when it is unloaded.
Without a file for QGIS's language nothing is installed and every text
shows in English.

tr() looks a text up when it is shown, never when a module is imported: the
tables of the ribbon and the toolbars (studio_ribbon.TABS...) are read
before the translator is installed, and their English texts also serve as
identifiers (the tab saved in QGIS's settings, PLUGIN_TAB...). So the tables
stay in English, and only what reaches a widget goes through tr().
"""
from pathlib import Path

from qgis.core import QgsSettings
from qgis.PyQt.QtCore import QCoreApplication, QLocale, QTranslator

# The context of all the plugin's texts in the translation files.
CONTEXT = "QgisStudioThemes"
I18N_DIR = Path(__file__).parent / "i18n"
# The translation files' name, before "_<language>.qm".
FILE_PREFIX = "qgis_studio_themes"
# The language QGIS runs in. QGIS writes it at every start, also when it
# follows the system's or the --lang option, precisely so that plugins use
# the same one (src/app/main.cpp, QGIS 4.0 to 4.4).
LOCALE_SETTING = "locale/userLocale"

# What a text is for (Qt's "disambiguation"): shown to translators, and the
# same English word may need two translations (Select: a group's name is a
# noun, a button's label a verb).
TAB = "ribbon tab"
GROUP = "ribbon group"
BUTTON = "ribbon button"
SHORT_NAME = "toolbar name, up to 4 letters"
ABBREVIATION = "toolbar name, up to 3 letters"


def tr(text, comment=None):
    """`text` in QGIS's language, or as it is if it has no translation.
    `comment` is one of the uses above, None for ordinary texts."""
    return QCoreApplication.translate(CONTEXT, text, comment)


def install_translator():
    """Load the translation for QGIS's language and return its translator,
    or None if there is none (English among others). The caller keeps the
    translator: Qt does not own it, and drops it once it is deleted."""
    code = QgsSettings().value(LOCALE_SETTING, "", type=str) or QLocale().name()
    translator = QTranslator()
    # Given a locale, Qt tries the most specific file first (fr_CA), then
    # the language's (fr).
    if not translator.load(QLocale(code), FILE_PREFIX, "_", str(I18N_DIR)):
        return None
    QCoreApplication.installTranslator(translator)
    return translator


def remove_translator(translator):
    """Undo install_translator() (None: nothing was installed)."""
    if translator is not None:
        QCoreApplication.removeTranslator(translator)
