from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QMenu, QPlainTextEdit

try:
    import qtawesome as qta
except Exception:  # pragma: no cover
    qta = None


_MENU_STYLE = """
QMenu {
    background-color: #FFFFFF;
    border: 1px solid #D2DCF0;
    border-radius: 12px;
    padding: 6px;
}
QMenu::item {
    background-color: transparent;
    color: #1F2C4C;
    border-radius: 8px;
    padding: 8px 14px 8px 36px;
    font-family: 'Montserrat', 'Segoe UI', Arial;
    font-size: 12px;
    font-weight: 500;
    min-width: 160px;
}
QMenu::item:selected {
    background-color: #EEF3FF;
    color: #2B4C7E;
}
QMenu::item:disabled {
    color: #B8C5D8;
}
QMenu::separator {
    height: 1px;
    background: #E8EDF8;
    margin: 4px 8px;
}
QMenu::icon {
    padding-left: 10px;
}
"""


def _icon(name: str, color: str = "#4A72C4", disabled_color: str = "#B8C5D8"):
    if qta is None:
        return None
    try:
        return qta.icon(name, color=color)
    except Exception:
        return None


def _add_action(menu: QMenu, label: str, shortcut: str, icon_name: str | None, enabled: bool, slot):
    icon = _icon(icon_name) if icon_name else None
    action = menu.addAction(icon, label) if icon else menu.addAction(label)
    action.setShortcut(QKeySequence(shortcut))
    action.setEnabled(enabled)
    action.triggered.connect(slot)
    return action


class QuantumTextContextMenuMixin:
    def contextMenuEvent(self, event):  # type: ignore[override]
        menu = QMenu(self)  # type: ignore[arg-type]
        menu.setStyleSheet(_MENU_STYLE)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        read_only: bool = self.isReadOnly()  # type: ignore[attr-defined]

        if hasattr(self, "textCursor"):
            has_sel = self.textCursor().hasSelection()  # type: ignore[attr-defined]
        else:
            has_sel = self.hasSelectedText()  # type: ignore[attr-defined]

        undo_ok = getattr(self, "isUndoAvailable", lambda: True)()
        redo_ok = getattr(self, "isRedoAvailable", lambda: True)()
        clipboard_ok = bool(QApplication.clipboard().text())

        _add_action(menu, "Desfazer", "Ctrl+Z", "fa5s.undo", undo_ok and not read_only, self.undo)  # type: ignore[attr-defined]
        _add_action(menu, "Refazer", "Ctrl+Y", "fa5s.redo", redo_ok and not read_only, self.redo)  # type: ignore[attr-defined]

        menu.addSeparator()

        _add_action(menu, "Recortar", "Ctrl+X", "fa5s.cut", has_sel and not read_only, self.cut)  # type: ignore[attr-defined]
        _add_action(menu, "Copiar", "Ctrl+C", "fa5s.copy", has_sel, self.copy)  # type: ignore[attr-defined]
        _add_action(menu, "Colar", "Ctrl+V", "fa5s.paste", clipboard_ok and not read_only, self.paste)  # type: ignore[attr-defined]

        menu.addSeparator()

        _add_action(menu, "Selecionar tudo", "Ctrl+A", "fa5s.object-group", True, self.selectAll)  # type: ignore[attr-defined]

        menu.exec(event.globalPos())
        event.accept()


class QuantumPlainTextEdit(QuantumTextContextMenuMixin, QPlainTextEdit):
    pass


__all__ = ["QuantumTextContextMenuMixin", "QuantumPlainTextEdit"]
