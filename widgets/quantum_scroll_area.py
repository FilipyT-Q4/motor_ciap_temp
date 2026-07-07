from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractScrollArea, QFrame, QScrollArea, QWidget

from src.config.styles import QUANTUM_BLUE, QUANTUM_BLUE_DARK, QUANTUM_BLUE_HOVER


_QUANTUM_SCROLLBAR_STYLE = f"""
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px 0px 4px 0px;
    border: none;
}}
QScrollBar::handle:vertical {{
    background: {QUANTUM_BLUE};
    min-height: 38px;
    border-radius: 3px;
}}
QScrollBar::handle:vertical:hover {{
    background: {QUANTUM_BLUE_HOVER};
}}
QScrollBar::handle:vertical:pressed {{
    background: {QUANTUM_BLUE_DARK};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0px;
    background: transparent;
    border: none;
}}
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 0px 4px 0px 4px;
    border: none;
}}
QScrollBar::handle:horizontal {{
    background: {QUANTUM_BLUE};
    min-width: 38px;
    border-radius: 3px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {QUANTUM_BLUE_HOVER};
}}
QScrollBar::handle:horizontal:pressed {{
    background: {QUANTUM_BLUE_DARK};
}}
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0px;
    background: transparent;
    border: none;
}}
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {{
    background: transparent;
}}
"""


def apply_quantum_scrollbar(scrollable: QAbstractScrollArea) -> None:
    vertical_bar = scrollable.verticalScrollBar()
    horizontal_bar = scrollable.horizontalScrollBar()
    if vertical_bar is not None:
        vertical_bar.setStyleSheet(_QUANTUM_SCROLLBAR_STYLE)
    if horizontal_bar is not None:
        horizontal_bar.setStyleSheet(_QUANTUM_SCROLLBAR_STYLE)


class QuantumScrollArea(QScrollArea):
    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        horizontal_policy: Qt.ScrollBarPolicy = Qt.ScrollBarPolicy.ScrollBarAlwaysOff,
        vertical_policy: Qt.ScrollBarPolicy = Qt.ScrollBarPolicy.ScrollBarAsNeeded,
        transparent_background: bool = True,
        scrollbar_spacing: int = 12,
    ):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(horizontal_policy)
        self.setVerticalScrollBarPolicy(vertical_policy)
        self.setViewportMargins(0, 0, max(0, int(scrollbar_spacing or 0)), 0)
        if transparent_background:
            self.setStyleSheet(
                """
                QScrollArea {
                    border: none;
                    background: transparent;
                }
                """
            )
        apply_quantum_scrollbar(self)


__all__ = ["QuantumScrollArea", "apply_quantum_scrollbar"]
