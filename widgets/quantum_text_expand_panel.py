from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.widgets.quantum_button import QuantumButton
from src.widgets.quantum_text_edit import QuantumPlainTextEdit


class QuantumTextExpandPanel(QFrame):
    value_confirmed = Signal(str, str)  # (section_key, novo_valor)
    close_requested = Signal()
    expand_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._section_key = ""
        self._blocking_sync = False
        self._is_focus_mode = False

        self.setObjectName("quantumTextExpandPanel")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(
            """
            QFrame#quantumTextExpandPanel {
                background-color: #FAFBFF;
                border: none;
            }
            QLabel {
                background: transparent;
                border: none;
                color: #22345C;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Header
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        self._title_label = QLabel("Expandir texto")
        self._title_label.setStyleSheet(
            "font-size: 13px; font-weight: 700; color: #1F2C4C;"
        )
        header.addWidget(self._title_label, 1)

        self.btn_expand = QuantumButton.icon_only_action(
            self,
            icon_name="fa5s.expand",
            icon_color="#2F457F",
            tooltip_text="Expandir painel",
            button_size=30,
            icon_size=13,
            shape="circle",
        )
        self._style_header_icon_button(self.btn_expand)
        self.btn_expand.clicked.connect(self.expand_requested.emit)
        header.addWidget(self.btn_expand, 0, Qt.AlignmentFlag.AlignRight)

        self.btn_close = QuantumButton.icon_only_action(
            self,
            icon_name="fa5s.times",
            icon_color="#2F457F",
            tooltip_text="Fechar painel",
            button_size=30,
            icon_size=13,
            shape="circle",
        )
        self._style_header_icon_button(self.btn_close)
        self.btn_close.clicked.connect(self.close_requested.emit)
        header.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignRight)
        root.addLayout(header)

        self._editor = QuantumPlainTextEdit(self)
        self._editor.setPlaceholderText("Edite o conteúdo aqui…")
        self._editor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._editor.setStyleSheet(
            """
            QPlainTextEdit {
                background-color: #FFFFFF;
                color: #22355B;
                border: 1px solid #C5D5F5;
                border-radius: 12px;
                padding: 10px 12px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 13px;
                font-weight: 600;
                selection-background-color: #2B4C7E;
                selection-color: white;
            }
            QPlainTextEdit:focus {
                border: 2px solid #7D9FDB;
            }
            """
        )
        root.addWidget(self._editor, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.addStretch(1)
        self._btn_apply = QuantumButton.info("Aplicar", self, disable_min_size=True, padding="6px 16px")
        self._btn_apply.setToolTip("Confirmar texto no campo")
        self._btn_apply.clicked.connect(self._on_apply)
        footer.addWidget(self._btn_apply, 0)
        root.addLayout(footer)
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

    def set_focus_mode(self, enabled: bool) -> None:
        self._is_focus_mode = bool(enabled)
        if self._is_focus_mode:
            icon_name = "fa5s.compress"
            tooltip = "Sair do modo foco"
            fallback = "<>"
        else:
            icon_name = "fa5s.expand"
            tooltip = "Expandir painel"
            fallback = "+"
        self.btn_expand.set_qtawesome_icon(
            icon_name,
            color="#2F457F",
            icon_size=13,
            fallback_text=fallback,
        )
        self.btn_expand.setToolTip(tooltip)
        self.btn_expand.setStatusTip(tooltip)
        self.btn_expand.set_custom_tooltip(tooltip, position="top")

    def load_section(
        self,
        section_key: str,
        title: str,
        field_type: str,
        current_value: str,
    ) -> None:
        self._section_key = str(section_key or "").strip()
        self._title_label.setText(str(title or "Expandir texto").strip() or "Expandir texto")
        self._blocking_sync = True
        self._editor.setPlainText(str(current_value or ""))
        self._blocking_sync = False
        self._editor.setFocus()

    def sync_value(self, value: str) -> None:
        if self._blocking_sync:
            return
        self._blocking_sync = True
        cursor_pos = self._editor.textCursor().position()
        self._editor.setPlainText(str(value or ""))
        cursor = self._editor.textCursor()
        cursor.setPosition(min(cursor_pos, len(self._editor.toPlainText())))
        self._editor.setTextCursor(cursor)
        self._blocking_sync = False

    def get_current_value(self) -> str:
        return self._editor.toPlainText()

    def _on_apply(self) -> None:
        self.value_confirmed.emit(self._section_key, self._editor.toPlainText())
        self.close_requested.emit()


__all__ = ["QuantumTextExpandPanel"]
