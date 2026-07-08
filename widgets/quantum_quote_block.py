from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class QuantumQuoteBlock(QFrame):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        text: str = "",
        title: Optional[str] = None,
        text_limit: int = 0,
    ):
        super().__init__(parent)
        self.setStyleSheet(
            """
            QFrame {
                background-color: #F6F8FC;
                border: 1px solid #DDE5F2;
                border-radius: 10px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        if title:
            title_label = QLabel(title)
            title_label.setStyleSheet("font-size: 10px; font-weight: 700; color: #4A5E80;")
            layout.addWidget(title_label)

        self._text_limit = text_limit
        display_text = self._apply_limit(text)

        self._text_label = QLabel(display_text)
        self._text_label.setWordWrap(True)
        self._text_label.setStyleSheet("font-size: 11px; color: #465A7B;")
        layout.addWidget(self._text_label)

    def set_text(self, text: str) -> None:
        self._text_label.setText(self._apply_limit(text))

    def _apply_limit(self, text: str) -> str:
        if self._text_limit and len(text) > self._text_limit:
            return text[: self._text_limit].rstrip() + "…"
        return text


__all__ = ["QuantumQuoteBlock"]
