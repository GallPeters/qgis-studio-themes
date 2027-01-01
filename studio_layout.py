"""The ribbon's own arrangement: the order of its tabs, and of the groups on
each tab (issue #12).

Tabs are dragged on the ribbon itself; the dialog (CustomizeDialog, from the
tabs' context menu or the plugin's Settings menu) orders tabs and groups in two
lists. Kept in QGIS's settings (LAYOUT_SETTING) as names, not positions, and
only where it differs from the default, so an arrangement survives plugin
updates: names no longer there are passed over, new ones show at their
default place (weave).
"""
import json

from qgis.core import QgsSettings
from qgis.PyQt.QtCore import Qt, pyqtSignal
from qgis.PyQt.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QVBoxLayout,
)

from .studio_i18n import tr

# JSON: {"tabs": [tab names], "groups": {tab name: [group names]}}, English
# names as in studio_ribbon.TABS (plugins' groups: see StudioRibbon.groups).
LAYOUT_SETTING = "studio_themes/ribbonLayout"
NATIVE_ICONS_SETTING = "studio_themes/useQgisIcons"


def use_qgis_icons():
    return QgsSettings().value(NATIVE_ICONS_SETTING, False, type=bool)


def weave(names, others):
    """`names` with those of `others` it lacks, each put after the one it
    follows in `others`."""
    result = list(dict.fromkeys(names))
    before = None
    for name in others:
        if name not in result:
            result.insert(0 if before is None else result.index(before) + 1, name)
        before = name
    return result


def ordered(default, saved):
    """`default` in the order `saved` (which may lack or add names)."""
    return weave([name for name in saved if name in default], default)


def _names(value):
    return [name for name in value if isinstance(name, str)] if isinstance(value, list) else []


class RibbonLayout:
    """The order of tabs and groups the user chose, from QGIS's settings."""

    def __init__(self):
        self._tabs = []
        self._groups = {}
        try:
            saved = json.loads(QgsSettings().value(LAYOUT_SETTING, "", type=str) or "{}")
        except (TypeError, ValueError):
            saved = {}
        if isinstance(saved, dict):
            self._tabs = _names(saved.get("tabs"))
            groups = saved.get("groups")
            if isinstance(groups, dict):
                self._groups = {tab: _names(names) for tab, names in groups.items()}

    @property
    def custom(self):
        """Whether anything differs from the default."""
        return bool(self._tabs or self._groups)

    def tabs(self, default):
        return ordered(default, self._tabs)

    def groups(self, tab, default):
        return ordered(default, self._groups.get(tab, ()))

    def set_tabs(self, names, default):
        self._tabs = [] if list(names) == list(default) else weave(names, self._tabs)
        self._save()

    def set_groups(self, tab, names, default):
        # Groups saved but not there now (a plugin turned off) keep their
        # place for when they are back.
        order = weave(names, self._groups.get(tab, ()))
        if order == list(default):
            self._groups.pop(tab, None)
        else:
            self._groups[tab] = order
        self._save()

    def reset(self):
        self._tabs, self._groups = [], {}
        self._save()

    def _save(self):
        settings = QgsSettings()
        if not self.custom:
            settings.remove(LAYOUT_SETTING)
            return
        settings.setValue(LAYOUT_SETTING, json.dumps({"tabs": self._tabs, "groups": self._groups}))


class _OrderList(QListWidget):
    """A list put in order by dragging its rows, or with move()."""

    reordered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSpacing(1)

    def show_names(self, entries, current=None):
        """Show [(name, title)], with `current` (a name) selected."""
        blocked = self.blockSignals(True)
        self.clear()
        for name, title in entries:
            item = QListWidgetItem(title, self)
            item.setData(Qt.ItemDataRole.UserRole, name)
            # Between rows only: dropped on a row, an item would replace it.
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
        names = self.names()
        self.setCurrentRow(names.index(current) if current in names else 0)
        self.blockSignals(blocked)

    def names(self):
        return [self.item(row).data(Qt.ItemDataRole.UserRole) for row in range(self.count())]

    def current(self):
        item = self.currentItem()
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)

    def move(self, step):
        """Move the current row `step` rows (-1: up)."""
        row = self.currentRow()
        if row < 0 or not 0 <= row + step < self.count():
            return
        blocked = self.blockSignals(True)
        item = self.takeItem(row)
        self.insertItem(row + step, item)
        self.setCurrentRow(row + step)
        self.blockSignals(blocked)
        self.reordered.emit()

    def dropEvent(self, event):  # pylint: disable=invalid-name
        before = self.names()
        super().dropEvent(event)
        if self.names() != before:
            self.reordered.emit()


class CustomizeDialog(QDialog):
    """The order of the ribbon's tabs and of each tab's groups. Every change
    shows on the ribbon at once, so there is only Restore Default and
    Close."""

    def __init__(self, ribbon, parent=None):
        super().__init__(parent)
        self._ribbon = ribbon
        self.setObjectName("studioCustomizeRibbon")
        self.setWindowTitle(tr("Customize Ribbon"))
        self.setMinimumSize(480, 460)
        hint = QLabel(tr("Drag the names into the order you like. The ribbon follows at once and stays this way."))
        hint.setWordWrap(True)
        self._tabs, self._groups = _OrderList(), _OrderList()
        self._moves = []
        grid = QGridLayout()
        for column, (title, view) in enumerate(((tr("Tabs"), self._tabs), (tr("Groups on this tab"), self._groups))):
            label = QLabel(title)
            label.setBuddy(view)
            grid.addWidget(label, 0, column)
            grid.addWidget(view, 1, column)
            row = QHBoxLayout()
            for text, step in ((tr("Move Up"), -1), (tr("Move Down"), 1)):
                button = QPushButton(text)
                button.setAutoDefault(False)
                button.clicked.connect(lambda _checked=False, view=view, step=step: view.move(step))
                row.addWidget(button)
                self._moves.append((button, view, step))
            grid.addLayout(row, 2, column)
            grid.setColumnStretch(column, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self._restore = buttons.addButton(tr("Restore Default"), QDialogButtonBox.ButtonRole.ResetRole)
        self._restore.setAutoDefault(False)
        self._restore.clicked.connect(self._reset)
        buttons.button(QDialogButtonBox.StandardButton.Close).setDefault(True)
        buttons.rejected.connect(self.close)
        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addLayout(grid, 1)
        native = QCheckBox(tr("Use QGIS icons in Studio themes after restarting QGIS"))
        native.setChecked(use_qgis_icons())
        native.toggled.connect(lambda checked: QgsSettings().setValue(NATIVE_ICONS_SETTING, checked))
        layout.addWidget(native)
        layout.addWidget(buttons)
        self._tabs.currentRowChanged.connect(self._show_groups)
        self._groups.currentRowChanged.connect(self._enable)
        self._tabs.reordered.connect(self._tabs_moved)
        self._groups.reordered.connect(self._groups_moved)
        self.refresh()

    def refresh(self):
        """Show the arrangement as it is now (tabs dragged on the ribbon)."""
        self._tabs.show_names(self._ribbon.tab_entries(), self._tabs.current() or self._ribbon.current_tab())
        self._show_groups()

    def _show_groups(self, _row=None):
        tab = self._tabs.current()
        self._groups.show_names([] if tab is None else self._ribbon.group_entries(tab), self._groups.current())
        self._enable()

    def _enable(self, _row=None):
        for button, view, step in self._moves:
            button.setEnabled(view.currentRow() >= 0 and 0 <= view.currentRow() + step < view.count())
        self._restore.setEnabled(self._ribbon.arranged)

    def _tabs_moved(self):
        self._ribbon.arrange_tabs(self._tabs.names())
        self._enable()

    def _groups_moved(self):
        tab = self._tabs.current()
        if tab is not None:
            self._ribbon.arrange_groups(tab, self._groups.names())
        self._enable()

    def _reset(self):
        self._ribbon.reset_layout()
        self.refresh()
