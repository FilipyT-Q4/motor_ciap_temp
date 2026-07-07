from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QPushButton, QWidget

from src.config.styles import QUANTUM_BLUE
from src.widgets.quantum_tooltip import QuantumTooltipController

try:
    import qtawesome as qta
except Exception:  # pragma: no cover
    qta = None


class QuantumHelpIconButton(QPushButton):
    def __init__(
        self,
        tooltip_text: str,
        parent: QWidget | None = None,
        *,
        tooltip_title: str | None = None,
        icon_name: str = "fa5s.question",
        icon_color: str = QUANTUM_BLUE,
        icon_size: int = 12,
        button_size: int = 22,
        shape: str = "circle",
        background_color: str = "#ECEFF5",
        hover_background_color: str = "#E3E8F1",
        border_color: str = "#D8E1F2",
        tooltip_background_color: str = "#FFFFFF",
        tooltip_border_color: str = "#D8E1F2",
        tooltip_text_color: str = "#1F2C4C",
        tooltip_max_width: int = 320,
        tooltip_position: str = "bottom",
        trigger: str = "both",
        x_offset: int = 4,
        y_offset: int = 6,
    ):
        super().__init__("", parent)
        self._trigger_mode = str(trigger or "both").strip().lower()
        if self._trigger_mode not in {"hover", "click", "both"}:
            self._trigger_mode = "both"
        self._pinned_open = False
        self._tooltip_controller = QuantumTooltipController(
            self,
            text=tooltip_text,
            title=tooltip_title,
            position=tooltip_position,
            x_offset=x_offset,
            y_offset=y_offset,
            max_width=tooltip_max_width,
            background_color=tooltip_background_color,
            border_color=tooltip_border_color,
            text_color=tooltip_text_color,
        )

        border_radius = button_size // 2
        normalized_shape = str(shape or "circle").strip().lower()
        if normalized_shape == "rounded_square":
            border_radius = max(6, button_size // 4)
        elif normalized_shape == "square":
            border_radius = 0

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(button_size, button_size)
        self.setStyleSheet(
            f"""
            QPushButton {{
                background: {background_color};
                border: 1px solid {border_color};
                border-radius: {border_radius}px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 700;
                color: {icon_color};
                padding: 0px;
            }}
            QPushButton:hover {{
                background: {hover_background_color};
            }}
            """
        )

        if qta is not None:
            try:
                self.setIcon(qta.icon(icon_name, color=icon_color))
                if icon_size > 0:
                    self.setIconSize(QSize(icon_size, icon_size))
            except Exception:
                self.setText("?")
        else:
            self.setText("?")

        self.clicked.connect(self._on_click)

    def set_tooltip_text(self, tooltip_text: str):
        self._tooltip_controller.set_content(tooltip_text, title=self._tooltip_controller.title)

    def set_tooltip_title(self, tooltip_title: str | None):
        self._tooltip_controller.set_content(self._tooltip_controller.text, title=tooltip_title)

    def show_hint(self):
        self._tooltip_controller.show()

    def hide_hint(self):
        self._tooltip_controller.hide()

    def _on_click(self):
        if self._trigger_mode not in {"click", "both"}:
            return
        if self._tooltip_controller.is_visible() and self._pinned_open:
            self._pinned_open = False
            self._tooltip_controller.hide()
            return
        self._pinned_open = True
        self._tooltip_controller.show()

    def enterEvent(self, event):
        super().enterEvent(event)
        if self._trigger_mode in {"hover", "both"}:
            self._tooltip_controller.show()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        if self._trigger_mode not in {"hover", "both"}:
            return
        if self._pinned_open and self._trigger_mode == "both":
            return
        self._tooltip_controller.hide()


QuantumInfoHintButton = QuantumHelpIconButton

__all__ = ["QuantumHelpIconButton", "QuantumInfoHintButton"]
