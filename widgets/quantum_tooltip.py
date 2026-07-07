from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class QuantumTooltipBubble(QFrame):
    def __init__(
        self,
        text: str,
        parent: QWidget | None = None,
        *,
        title: str | None = None,
        max_width: int = 320,
        background_color: str = "#FFFFFF",
        border_color: str = "#D8E1F2",
        text_color: str = "#1F2C4C",
    ):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setObjectName("QuantumTooltipBubble")
        self.setStyleSheet(
            f"""
            QFrame#QuantumTooltipBubble {{
                background: {background_color};
                border: 1px solid {border_color};
                border-radius: 8px;
            }}
            QLabel#tooltipTitle {{
                color: {text_color};
                background: transparent;
                border: none;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 700;
            }}
            QLabel#tooltipText {{
                color: {text_color};
                background: transparent;
                border: none;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 500;
            }}
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        self.title_label = QLabel(title or "")
        self.title_label.setObjectName("tooltipTitle")
        self.title_label.setVisible(bool(title))
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label)

        self.text_label = QLabel(text)
        self.text_label.setObjectName("tooltipText")
        self.text_label.setWordWrap(True)
        self.text_label.setMaximumWidth(max_width)
        layout.addWidget(self.text_label)
        self.adjustSize()

    def set_content(self, text: str, *, title: str | None = None):
        self.text_label.setText(text)
        self.title_label.setText(title or "")
        self.title_label.setVisible(bool(title))
        self.adjustSize()


class QuantumTooltipController:
    def __init__(
        self,
        host: QWidget,
        *,
        text: str,
        title: str | None = None,
        position: str = "bottom",
        x_offset: int = 4,
        y_offset: int = 6,
        max_width: int = 320,
        background_color: str = "#FFFFFF",
        border_color: str = "#D8E1F2",
        text_color: str = "#1F2C4C",
    ):
        self.host = host
        self.text = text
        self.title = title
        self.position = str(position or "bottom").strip().lower()
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.max_width = max_width
        self.background_color = background_color
        self.border_color = border_color
        self.text_color = text_color
        self._bubble: QuantumTooltipBubble | None = None

    def set_content(self, text: str, *, title: str | None = None):
        self.text = text
        self.title = title
        if self._bubble is not None:
            self._bubble.set_content(self.text, title=self.title)

    def is_visible(self) -> bool:
        return bool(self._bubble and self._bubble.isVisible())

    def show(self):
        if self._bubble is None:
            self._bubble = QuantumTooltipBubble(
                self.text,
                self.host.window(),
                title=self.title,
                max_width=self.max_width,
                background_color=self.background_color,
                border_color=self.border_color,
                text_color=self.text_color,
            )
        self._bubble.set_content(self.text, title=self.title)

        pos = self.host.mapToGlobal(self.host.rect().bottomLeft())
        x, y = pos.x(), pos.y()
        if self.position == "right":
            anchor = self.host.mapToGlobal(self.host.rect().topRight())
            x = anchor.x() + self.x_offset
            y = anchor.y() + self.y_offset
        elif self.position == "left":
            anchor = self.host.mapToGlobal(self.host.rect().topLeft())
            x = anchor.x() - self._bubble.width() - self.x_offset
            y = anchor.y() + self.y_offset
        elif self.position == "top":
            anchor = self.host.mapToGlobal(self.host.rect().topLeft())
            x = anchor.x() + self.x_offset
            y = anchor.y() - self._bubble.height() - self.y_offset
        else:
            x = x + self.x_offset
            y = y + self.y_offset

        self._bubble.move(x, y)
        self._bubble.show()
        self._bubble.raise_()

    def hide(self):
        if self._bubble is not None:
            self._bubble.hide()

    def toggle(self):
        if self.is_visible():
            self.hide()
        else:
            self.show()

