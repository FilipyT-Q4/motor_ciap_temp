from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.widgets.quantum_button import QuantumButton
from src.widgets.quantum_combobox import QuantumComboBox
from src.widgets.quantum_scroll_area import apply_quantum_scrollbar


_STATUS_STYLES = {
    "GREEN": ("#DFF4E8", "#147A3D"),
    "YELLOW": ("#FFF4D8", "#9A6200"),
    "RED": ("#FDE2E2", "#B42318"),
    "BLUE": ("#E5EEFF", "#1F4E8C"),
    "GRAY": ("#EDF1F8", "#4A5878"),
}


class _MaterialPill(QLabel):
    def __init__(self, text: str, *, color: str, parent: QWidget | None = None):
        super().__init__(text, parent)
        bg, fg = _STATUS_STYLES.get(color.upper(), _STATUS_STYLES["GRAY"])
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(
            f"""
            QLabel {{
                background: {bg};
                color: {fg};
                border: none;
                border-radius: 10px;
                padding: 3px 9px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 700;
            }}
            """
        )


class _ContainedClassificationComboBox(QuantumComboBox):
    def showPopup(self):
        popup_view = self.view()
        popup_view.setMinimumWidth(self.width())
        popup_view.setMaximumWidth(self.width())
        popup_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        super().showPopup()


class _MaterialRow(QFrame):
    remove_requested = Signal()
    classification_changed = Signal(str)

    def __init__(
        self,
        *,
        row_data: Dict[str, Any],
        allow_remove: bool,
        show_classification: bool,
        allow_classification_change: bool,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._row_data = row_data
        self._show_classification = show_classification

        self.setObjectName("quantumMaterialListRow")
        self.setStyleSheet(
            """
            QFrame#quantumMaterialListRow {
                background: #FFFFFF;
                border: none;
                border-radius: 8px;
            }
            QFrame#quantumMaterialListRow QLabel {
                background: transparent;
                border: none;
            }
            """
        )

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 7, 10, 7)
        root.setSpacing(10)

        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(3)

        nome_arquivo = str(row_data.get("nome_arquivo") or "-")
        file_label = QLabel(nome_arquivo)
        file_label.setWordWrap(True)
        file_label.setStyleSheet(
            """
            font-family: 'Montserrat', 'Segoe UI', Arial;
            font-size: 12px;
            font-weight: 600;
            color: #1F2C4C;
            """
        )
        info_col.addWidget(file_label)

        secondary_text = str(row_data.get("secondary_text") or "").strip()
        if secondary_text:
            secondary = QLabel(secondary_text)
            secondary.setStyleSheet(
                """
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 500;
                color: #5E6C8E;
                """
            )
            info_col.addWidget(secondary)

        root.addLayout(info_col, 1)

        if self._show_classification:
            classification_value = str(row_data.get("classification_display") or "").strip()
            options = [str(item).strip() for item in list(row_data.get("classification_options") or []) if str(item).strip()]
            if classification_value and classification_value not in options:
                options.insert(0, classification_value)

            self.classification_combo = _ContainedClassificationComboBox(
                items=options,
                parent=self,
                font_size=11,
                padding="4px 10px",
                min_height=30,
                max_height=30,
            )
            self.classification_combo.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
            self.classification_combo.setMinimumWidth(170)
            self.classification_combo.setMaximumWidth(220)
            self.classification_combo.setMaxVisibleItems(6)
            self.classification_combo.setEnabled(bool(allow_classification_change))
            self.classification_combo.setStyleSheet(
                """
                QComboBox {
                    background-color: #EEF3FF;
                    color: #22355B;
                    border: 1px solid #C5D5F5;
                    border-radius: 15px;
                    padding: 4px 24px 4px 11px;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 11px;
                    font-weight: 600;
                }
                QComboBox:hover {
                    background-color: #E6EEFF;
                    border: 1px solid #B5C8ED;
                }
                QComboBox:focus {
                    background-color: #DDE8FB;
                    border: 1px solid #7D9FDB;
                }
                QComboBox::drop-down {
                    border: none;
                    width: 22px;
                    background: transparent;
                }
                QComboBox QAbstractItemView {
                    background-color: white;
                    color: #22355B;
                    border: 1px solid #C5D5F5;
                    border-radius: 10px;
                    padding: 4px;
                    selection-background-color: #2B4C7E;
                    selection-color: white;
                    outline: none;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 11px;
                }
                """
            )
            self.classification_combo.blockSignals(True)
            if classification_value:
                self.classification_combo.setCurrentText(classification_value)
            self.classification_combo.blockSignals(False)
            self.classification_combo.currentTextChanged.connect(self.classification_changed.emit)
            root.addWidget(self.classification_combo, 0, Qt.AlignmentFlag.AlignVCenter)

        status_text = str(row_data.get("status_text") or "").strip()
        if status_text:
            status_color = str(row_data.get("status_color") or "GRAY").upper()
            root.addWidget(_MaterialPill(status_text, color=status_color, parent=self), 0, Qt.AlignmentFlag.AlignVCenter)

        if allow_remove:
            remove_button = QuantumButton.infoSecondary(
                "Remover",
                disable_min_size=True,
                padding="4px 10px",
                font_size="11px",
            )
            remove_button.clicked.connect(self.remove_requested.emit)
            root.addWidget(remove_button, 0, Qt.AlignmentFlag.AlignVCenter)


class QuantumMaterialList(QWidget):
    def __init__(
        self,
        *,
        on_remove: Optional[Callable[[int, Dict[str, Any]], None]] = None,
        on_classification_change: Optional[Callable[[int, str, Dict[str, Any]], None]] = None,
        show_classification: bool = False,
        empty_text: str = "Nenhum arquivo adicionado.",
        min_list_height: int = 120,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._on_remove = on_remove
        self._on_classification_change = on_classification_change
        self._show_classification = bool(show_classification)
        self._empty_text = empty_text
        self._min_list_height = max(80, int(min_list_height or 120))
        self._rows: List[Dict[str, Any]] = []
        self._read_only = False
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.list_widget = QListWidget()
        self.list_widget.setFrameShape(QFrame.Shape.NoFrame)
        self.list_widget.setSpacing(4)
        self.list_widget.setMinimumHeight(self._min_list_height)
        self.list_widget.setStyleSheet(
            """
            QListWidget {
                border: none;
                background: transparent;
                outline: none;
            }
            QListWidget::item {
                border: none;
                background: transparent;
                margin: 0px;
                padding: 0px;
            }
            """
        )
        apply_quantum_scrollbar(self.list_widget)
        root.addWidget(self.list_widget, 1)

        self.empty_label = QLabel(self._empty_text)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet(
            """
            QLabel {
                color: #6A7695;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-style: italic;
                padding: 12px 6px;
                background: transparent;
            }
            """
        )
        root.addWidget(self.empty_label)
        self._refresh_empty_state()

    def set_list_height_limits(self, *, min_height: int, max_height: Optional[int] = None) -> None:
        self._min_list_height = max(80, int(min_height or 120))
        self.list_widget.setMinimumHeight(self._min_list_height)
        self.empty_label.setMinimumHeight(max(42, min(self._min_list_height, 96)))
       

    def set_data(self, rows: List[Dict[str, Any]]) -> None:
        self._rows = [dict(item) for item in (rows or [])]
        self._rebuild_rows()

    def set_read_only(self, read_only: bool) -> None:
        read_only = bool(read_only)
        if self._read_only == read_only:
            return
        self._read_only = read_only
        self._rebuild_rows()

    def _refresh_empty_state(self) -> None:
        has_rows = bool(self._rows)
        self.list_widget.setVisible(has_rows)
        self.empty_label.setVisible(not has_rows)

    def _rebuild_rows(self) -> None:
        self.list_widget.clear()
        self._refresh_empty_state()
        if not self._rows:
            return

        for idx, row in enumerate(self._rows):
            list_item = QListWidgetItem()
            row_widget = _MaterialRow(
                row_data=row,
                allow_remove=(not self._read_only and self._on_remove is not None),
                show_classification=self._show_classification,
                allow_classification_change=(not self._read_only and self._on_classification_change is not None),
                parent=self.list_widget,
            )
            if self._on_remove is not None and not self._read_only:
                row_widget.remove_requested.connect(
                    lambda i=idx, payload=dict(row): self._on_remove(i, payload) # type: ignore
                )
            if self._on_classification_change is not None and not self._read_only:
                row_widget.classification_changed.connect(
                    lambda selected, i=idx, payload=dict(row): self._on_classification_change(i, selected, payload) # type: ignore
                )
            list_item.setSizeHint(row_widget.sizeHint())
            self.list_widget.addItem(list_item)
            self.list_widget.setItemWidget(list_item, row_widget)


__all__ = ["QuantumMaterialList"]
