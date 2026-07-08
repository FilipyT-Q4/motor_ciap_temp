from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QTimer, Qt, Signal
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

from src.config.styles import QUANTUM_CARD
from src.widgets.quantum_button import QuantumButton
from src.widgets.quantum_scroll_area import apply_quantum_scrollbar


class QuantumHistoryVersionRow(QFrame):
    def __init__(self, parent=None, *, label_text: str, open_callback: Callable):
        super().__init__(parent)
        self.setObjectName("quantumHistoryVersionRow")
        self.setStyleSheet(
            """
            QFrame#quantumHistoryVersionRow {
                background: #FFFFFF;
                border: 1px solid #D0DBF1;
                border-radius: 8px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
            """
        )

        row = QHBoxLayout(self)
        row.setContentsMargins(8, 6, 8, 6)
        row.setSpacing(8)
        row.setAlignment(Qt.AlignmentFlag.AlignTop)

        lbl = QLabel(label_text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(
            """
            font-size: 12px;
            color: #1F2C4C;
            background: transparent;
            border: none;
            """
        )
        row.addWidget(lbl, 1)

        btn_open = QuantumButton.infoSecondary(
            "Abrir",
            disable_min_size=True,
            padding="5px 10px",
            font_size="12px",
        )
        btn_open.setToolTip("Abrir esta versao")
        btn_open.clicked.connect(open_callback)
        row.addWidget(btn_open)


class QuantumHistoryPanel(QFrame):
    close_requested = Signal()
    expand_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str = "Historico de versoes",
        min_width: int = 360,
        min_height: int = 220,
        show_close_button: bool = False,
        show_expand_button: bool = False,
    ):
        super().__init__(parent)
        self._is_focus_mode = False
        self.setObjectName("quantumHistoryPanel")
        self.setMinimumWidth(min_width)
        self.setMinimumHeight(max(0, int(min_height or 0)))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setStyleSheet(
            f"""
            QFrame#quantumHistoryPanel {{
                background-color: {QUANTUM_CARD};
                border: 1px solid #D8E1F2;
                border-radius: 10px;
            }}
            QLabel#quantumHistoryPanelTitle {{
                color: #1F2C4C;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 13px;
                font-weight: 700;
                background: transparent;
                border: none;
            }}
            QListWidget#quantumHistoryPanelList {{
                border: none;
                background: transparent;
                outline: none;
            }}
            QListWidget#quantumHistoryPanelList::item {{
                border: none;
                background: transparent;
                margin: 0px;
                padding: 0px;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(8)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("quantumHistoryPanelTitle")
        header_row.addWidget(self.title_label, 1)

        self.btn_expand = None
        if show_expand_button:
            self.btn_expand = QuantumButton.icon_only_action(
                self,
                icon_name="fa5s.expand",
                icon_color="#2F457F",
                button_size=30,
                icon_size=13,
                tooltip_text="Expandir painel",
                shape="circle",
            )
            self._style_header_icon_button(self.btn_expand)
            self.btn_expand.clicked.connect(self.expand_requested.emit)
            header_row.addWidget(self.btn_expand, 0, Qt.AlignmentFlag.AlignRight)

        self.btn_close = None
        if show_close_button:
            self.btn_close = QuantumButton.icon_only_action(
                self,
                icon_name="fa5s.times",
                icon_color="#2F457F",
                button_size=30,
                icon_size=13,
                tooltip_text="Fechar painel",
                shape="circle",
            )
            self._style_header_icon_button(self.btn_close)
            self.btn_close.clicked.connect(self.close_requested.emit)
            header_row.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignRight)

        layout.addLayout(header_row)

        self.versions_list = QListWidget()
        self.versions_list.setObjectName("quantumHistoryPanelList")
        self.versions_list.setSpacing(6)
        self.versions_list.setFrameShape(QFrame.Shape.NoFrame)
        self.versions_list.viewport().setStyleSheet("background: transparent;")
        apply_quantum_scrollbar(self.versions_list)
        layout.addWidget(self.versions_list, 1)
        self.set_focus_mode(False)

    @staticmethod
    def _style_header_icon_button(button: QuantumButton) -> None:
        border_radius = max(8, button.width() // 2 if button.width() else 14)
        button.setStyleSheet(
            f"""
            QPushButton {{
                background-color: #FFFFFF;
                border: 1px solid #D3DEF0;
                border-radius: {border_radius}px;
                padding: 0px;
                margin: 0px;
            }}
            QPushButton:hover {{
                background-color: #EEF3FC;
            }}
            QPushButton:pressed {{
                background-color: #DCE6F6;
            }}
            QPushButton:disabled {{
                background-color: #F3F4F7;
                border: 1px solid #DADFE9;
            }}
            """
        )

    def set_focus_mode(self, expanded: bool) -> None:
        self._is_focus_mode = bool(expanded)
        if self.btn_expand is None:
            return

        if self._is_focus_mode:
            self.btn_expand.set_qtawesome_icon(
                "fa5s.compress",
                color="#2F457F",
                icon_size=13,
                fallback_text="<>",
            )
            tooltip = "Sair do modo foco"
        else:
            self.btn_expand.set_qtawesome_icon(
                "fa5s.expand",
                color="#2F457F",
                icon_size=13,
                fallback_text="+",
            )
            tooltip = "Expandir painel"

        self.btn_expand.setToolTip(tooltip)
        self.btn_expand.setStatusTip(tooltip)
        self.btn_expand.set_custom_tooltip(tooltip, position="top")

    def clear_versions(self):
        self.versions_list.clear()
        self._refresh_row_sizes()

    def add_version_row(self, *, label_text: str, open_callback: Callable):
        item = QListWidgetItem()
        row = QuantumHistoryVersionRow(self.versions_list, label_text=label_text, open_callback=open_callback)
        item.setSizeHint(row.sizeHint())
        self.versions_list.addItem(item)
        self.versions_list.setItemWidget(item, row)
        QTimer.singleShot(0, self._refresh_row_sizes)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._refresh_row_sizes()

    def _refresh_row_sizes(self) -> None:
        total_items = self.versions_list.count()
        if total_items <= 0:
            return

        for index in range(total_items):
            item = self.versions_list.item(index)
            row = self.versions_list.itemWidget(item)
            if item is None or row is None:
                continue
            row.setMinimumHeight(36)
            row.setMaximumHeight(60)
            row.updateGeometry()
            item.setSizeHint(row.sizeHint())


__all__ = ["QuantumHistoryPanel", "QuantumHistoryVersionRow"]
