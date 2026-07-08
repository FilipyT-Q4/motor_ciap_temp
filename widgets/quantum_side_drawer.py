from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import QEvent, QSize, QTimer
from PySide6.QtWidgets import QFrame, QSizePolicy, QStackedLayout, QWidget

from src.config.styles import QUANTUM_CARD
from src.widgets.quantum_button import QuantumButton


class QuantumSideDrawer(QFrame):
    def __init__(self, parent: QWidget | None = None, *, min_width: int = 360):
        super().__init__(parent)
        self._min_width = max(0, int(min_width or 0))
        self._viewport_height_source: QWidget | None = None
        self._viewport_height_offset = 0
        self._viewport_min_height = 0
        self._bound_fixed_height = 0
        self.setObjectName("quantumSideDrawer")
        self.setMinimumWidth(self._min_width)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setStyleSheet(
            f"""
            QFrame#quantumSideDrawer {{
                background-color: {QUANTUM_CARD};
                border: 1px solid #D8E1F2;
                border-radius: 10px;
            }}
            """
        )

        self._panels: Dict[str, QWidget] = {}
        self._stack = QStackedLayout(self)
        self._stack.setContentsMargins(0, 0, 0, 0)
        self.setVisible(False)

    def register_panel(self, key: str, panel: QWidget) -> None:
        key_norm = str(key or "").strip()
        if not key_norm:
            raise ValueError("Drawer panel key obrigatoria.")
        if key_norm in self._panels:
            raise ValueError(f"Drawer panel ja registrada: {key_norm}")
        self._panels[key_norm] = panel
        self._stack.addWidget(panel)
        self.updateGeometry()

    def bind_to_viewport_height(
        self,
        source: QWidget | None,
        *,
        offset: int = 0,
        min_height: int = 0,
    ) -> None:
        offset_value = max(0, int(offset or 0))
        min_height_value = max(0, int(min_height or 0))
        if (
            self._viewport_height_source is source
            and self._viewport_height_offset == offset_value
            and self._viewport_min_height == min_height_value
        ):
            self._update_bound_height()
            return

        if self._viewport_height_source is not None:
            self._viewport_height_source.removeEventFilter(self)

        self._viewport_height_source = source
        self._viewport_height_offset = offset_value
        self._viewport_min_height = min_height_value
        if self._viewport_height_source is not None:
            self._viewport_height_source.installEventFilter(self)

        self._update_bound_height()

    def open_panel(self, key: str) -> bool:
        key_norm = str(key or "").strip()
        panel = self._panels.get(key_norm)
        if panel is None:
            return False
        self._stack.setCurrentWidget(panel)
        self.setVisible(True)
        self._refresh_geometry()
        return True

    def toggle_panel(self, key: str) -> bool:
        key_norm = str(key or "").strip()
        if self.is_panel_open(key_norm):
            self.close_drawer()
            return False
        return self.open_panel(key_norm)

    def close_drawer(self) -> None:
        self.setVisible(False)
        self.updateGeometry()

    def is_panel_open(self, key: str) -> bool:
        key_norm = str(key or "").strip()
        panel = self._panels.get(key_norm)
        return bool(panel and self.isVisible() and self._stack.currentWidget() is panel)

    def current_panel_key(self) -> Optional[str]:
        if not self.isVisible():
            return None
        current = self._stack.currentWidget()
        for key, panel in self._panels.items():
            if panel is current:
                return key
        return None

    def eventFilter(self, watched, event):
        if watched is self._viewport_height_source and event.type() in {
            QEvent.Type.Resize,
            QEvent.Type.Show,
            QEvent.Type.LayoutRequest,
        }:
            QTimer.singleShot(0, self._update_bound_height)
        return super().eventFilter(watched, event)

    def sizeHint(self) -> QSize:
        return self._current_panel_size_hint(use_minimum=False)

    def minimumSizeHint(self) -> QSize:
        return self._current_panel_size_hint(use_minimum=True)

    def _current_panel_size_hint(self, *, use_minimum: bool) -> QSize:
        panel = self._stack.currentWidget()
        if panel is None and self._panels:
            panel = next(iter(self._panels.values()))

        width = self._min_width
        height = self._bound_fixed_height if self._bound_fixed_height > 0 else 0
        if panel is not None:
            hint = panel.minimumSizeHint() if use_minimum else panel.sizeHint()
            width = max(width, hint.width())
            if self._bound_fixed_height <= 0:
                height = max(height, hint.height())

        return QSize(width, height)

    def _refresh_geometry(self) -> None:
        current = self._stack.currentWidget()
        if current is not None:
            current.updateGeometry()
        self._update_bound_height()
        self.updateGeometry()

    def _update_bound_height(self) -> None:
        target_height = self._target_viewport_height()
        if target_height <= 0:
            if self._bound_fixed_height > 0:
                self._bound_fixed_height = 0
                self.setMinimumHeight(0)
                self.setMaximumHeight(16777215)
                self.updateGeometry()
            return

        if self._bound_fixed_height == target_height:
            return

        self._bound_fixed_height = target_height
        self.setMinimumHeight(target_height)
        self.setMaximumHeight(target_height)
        self.updateGeometry()

    def _target_viewport_height(self) -> int:
        if self._viewport_height_source is None:
            return 0
        target = max(0, int(self._viewport_height_source.height() - self._viewport_height_offset))
        return max(target, self._viewport_min_height)


def apply_side_drawer_toggle_button_state(
    button: QuantumButton,
    *,
    is_open: bool,
    closed_icon_name: str,
    closed_tooltip: str,
    closed_icon_size: int = 16,
) -> None:
    border_radius = max(2, button.width() // 4)
    if is_open:
        button.setStyleSheet(
            f"""
            QPushButton {{
                background-color: #C73A3A;
                color: #FFFFFF;
                border: none;
                border-radius: {border_radius}px;
            }}
            QPushButton:hover {{
                background-color: #B52E2E;
            }}
            QPushButton:pressed {{
                background-color: #9E2525;
            }}
            QPushButton:disabled {{
                background-color: #CCCCCC;
                color: #666666;
            }}
            """
        )
        button.set_qtawesome_icon("fa5s.times", color="#FFFFFF", icon_size=14, fallback_text="x")
        button.setToolTip("Fechar painel")
        return

    button.setStyleSheet(
        f"""
        QPushButton {{
            background-color: #2F457F;
            color: #FFFFFF;
            border: none;
            border-radius: {border_radius}px;
        }}
        QPushButton:hover {{
            background-color: #1a2a4d;
        }}
        QPushButton:pressed {{
            background-color: #16223D;
        }}
        QPushButton:disabled {{
            background-color: #CCCCCC;
            color: #666666;
        }}
        """
    )
    button.set_qtawesome_icon(closed_icon_name, color="#FFFFFF", icon_size=closed_icon_size, fallback_text="i")
    button.setToolTip(closed_tooltip)


__all__ = ["QuantumSideDrawer", "apply_side_drawer_toggle_button_state"]
