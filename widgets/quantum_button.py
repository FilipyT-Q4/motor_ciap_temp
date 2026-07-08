from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QApplication, QPushButton
from src.widgets.quantum_tooltip import QuantumTooltipController

from src.config.styles import (
    BUTTON_DANGER_BG,
    BUTTON_DANGER_HOVER,
    BUTTON_DANGER_PRESSED,
    BUTTON_DANGER_TEXT,
    BUTTON_PRIMARY_BG,
    BUTTON_PRIMARY_DISABLED_BG,
    BUTTON_PRIMARY_DISABLED_TEXT,
    BUTTON_PRIMARY_HOVER,
    BUTTON_PRIMARY_PRESSED,
    BUTTON_PRIMARY_TEXT,
    BUTTON_SECONDARY_BG,
    BUTTON_SECONDARY_BORDER,
    BUTTON_SECONDARY_DISABLED_BORDER,
    BUTTON_SECONDARY_DISABLED_TEXT,
    BUTTON_SECONDARY_HOVER_BG,
    BUTTON_SECONDARY_PRESSED_BG,
    BUTTON_SECONDARY_TEXT,
    BUTTON_SUCCESS_BG,
    BUTTON_SUCCESS_HOVER,
    BUTTON_SUCCESS_PRESSED,
    BUTTON_SUCCESS_TEXT,
    QUANTUM_BLUE,
    QUANTUM_BLUE_DARK,
    QUANTUM_BLUE_HOVER,
    TEXT_DARK,
    TEXT_LIGHT,
)

try:
    import qtawesome as qta
except Exception:  # pragma: no cover
    qta = None


STYLES = {
    "primary": {
        "base": """
            QPushButton {{
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-weight: bold;
                background-color: {BUTTON_PRIMARY_BG};
                color: {BUTTON_PRIMARY_TEXT};
            }}
            QPushButton:hover {{
                background-color: {BUTTON_PRIMARY_HOVER};
            }}
            QPushButton:pressed {{
                background-color: {BUTTON_PRIMARY_PRESSED};
            }}
            QPushButton:disabled {{
                background-color: {BUTTON_PRIMARY_DISABLED_BG};
                color: {BUTTON_PRIMARY_DISABLED_TEXT};
            }}
        """,
        "vars": {
            "BUTTON_PRIMARY_BG": BUTTON_PRIMARY_BG,
            "BUTTON_PRIMARY_TEXT": BUTTON_PRIMARY_TEXT,
            "BUTTON_PRIMARY_HOVER": BUTTON_PRIMARY_HOVER,
            "BUTTON_PRIMARY_PRESSED": BUTTON_PRIMARY_PRESSED,
            "BUTTON_PRIMARY_DISABLED_BG": BUTTON_PRIMARY_DISABLED_BG,
            "BUTTON_PRIMARY_DISABLED_TEXT": BUTTON_PRIMARY_DISABLED_TEXT,
        },
    },
    "secondary": {
        "base": """
            QPushButton {{
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background-color: {BUTTON_SECONDARY_BG};
                color: {BUTTON_SECONDARY_TEXT};
                border: 1px solid {BUTTON_SECONDARY_BORDER};
            }}
            QPushButton:hover {{
                background-color: {BUTTON_SECONDARY_HOVER_BG};
            }}
            QPushButton:pressed {{
                background-color: {BUTTON_SECONDARY_PRESSED_BG};
            }}
            QPushButton:disabled {{
                color: {BUTTON_SECONDARY_DISABLED_TEXT};
                border-color: {BUTTON_SECONDARY_DISABLED_BORDER};
            }}
        """,
        "vars": {
            "BUTTON_SECONDARY_BG": BUTTON_SECONDARY_BG,
            "BUTTON_SECONDARY_TEXT": BUTTON_SECONDARY_TEXT,
            "BUTTON_SECONDARY_BORDER": BUTTON_SECONDARY_BORDER,
            "BUTTON_SECONDARY_HOVER_BG": BUTTON_SECONDARY_HOVER_BG,
            "BUTTON_SECONDARY_PRESSED_BG": BUTTON_SECONDARY_PRESSED_BG,
            "BUTTON_SECONDARY_DISABLED_TEXT": BUTTON_SECONDARY_DISABLED_TEXT,
            "BUTTON_SECONDARY_DISABLED_BORDER": BUTTON_SECONDARY_DISABLED_BORDER,
        },
    },
    "tertiary": {
        "base": """
            QPushButton {{
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background-color: {BUTTON_SECONDARY_BG};
                color: {TEXT_DARK};
                border: 1px solid {TEXT_DARK};
            }}
            QPushButton:hover {{
                background-color: {QUANTUM_BLUE_HOVER};
            }}
            QPushButton:pressed {{
                background-color: {QUANTUM_BLUE_HOVER};
            }}
            QPushButton:disabled {{
                color: {BUTTON_PRIMARY_DISABLED_TEXT};
                border-color: {BUTTON_PRIMARY_DISABLED_TEXT};
            }}
        """,
        "vars": {
            "BUTTON_SECONDARY_BG": BUTTON_SECONDARY_BG,
            "TEXT_DARK": TEXT_DARK,
            "QUANTUM_BLUE_HOVER": QUANTUM_BLUE_HOVER,
            "BUTTON_PRIMARY_DISABLED_TEXT": BUTTON_PRIMARY_DISABLED_TEXT,
        },
    },
    "danger": {
        "base": """
            QPushButton {{
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background-color: {BUTTON_DANGER_BG};
                color: {BUTTON_DANGER_TEXT};
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {BUTTON_DANGER_HOVER};
            }}
            QPushButton:pressed {{
                background-color: {BUTTON_DANGER_PRESSED};
            }}
        """,
        "vars": {
            "BUTTON_DANGER_BG": BUTTON_DANGER_BG,
            "BUTTON_DANGER_TEXT": BUTTON_DANGER_TEXT,
            "BUTTON_DANGER_HOVER": BUTTON_DANGER_HOVER,
            "BUTTON_DANGER_PRESSED": BUTTON_DANGER_PRESSED,
        },
        "has_min_size": True,
    },
    "success": {
        "base": """
            QPushButton {{
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background-color: {BUTTON_SUCCESS_BG};
                color: {BUTTON_SUCCESS_TEXT};
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {BUTTON_SUCCESS_HOVER};
            }}
            QPushButton:pressed {{
                background-color: {BUTTON_SUCCESS_PRESSED};
            }}
        """,
        "vars": {
            "BUTTON_SUCCESS_BG": BUTTON_SUCCESS_BG,
            "BUTTON_SUCCESS_TEXT": BUTTON_SUCCESS_TEXT,
            "BUTTON_SUCCESS_HOVER": BUTTON_SUCCESS_HOVER,
            "BUTTON_SUCCESS_PRESSED": BUTTON_SUCCESS_PRESSED,
        },
        "has_min_size": True,
    },
    "info": {
        "base": """
            QPushButton {{
                background-color: {QUANTUM_BLUE};
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            QPushButton:hover {{
                background-color: {QUANTUM_BLUE_DARK};
            }}
            QPushButton:pressed {{
                background-color: #1a2545;
            }}
            QPushButton:disabled {{
                background-color: #cccccc;
                color: #666666;
            }}
        """,
        "vars": {
            "QUANTUM_BLUE": QUANTUM_BLUE,
            "QUANTUM_BLUE_DARK": QUANTUM_BLUE_DARK,
        },
        "has_min_size": True,
    },
    "infoSecondary": {
        "base": """
            QPushButton {{
                background-color: white;
                color: {QUANTUM_BLUE_DARK};
                border: 1px solid {QUANTUM_BLUE_DARK};
                border-radius: 8px;
                font-weight: bold;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            QPushButton:hover {{
                background-color: {QUANTUM_BLUE_DARK};
                color: {TEXT_LIGHT};
                border: 1px solid {TEXT_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: #1a2545;
                color: {TEXT_LIGHT};
                border: 1px solid {TEXT_LIGHT};
            }}
            QPushButton:disabled {{
                background-color: #cccccc;
                color: #666666;
            }}
        """,
        "vars": {
            "QUANTUM_BLUE_DARK": QUANTUM_BLUE_DARK,
            "TEXT_LIGHT": TEXT_LIGHT,
        },
        "has_min_size": True,
    },
    "link": {
        "base": """
            QPushButton {{
                background-color: transparent;
                color: {QUANTUM_BLUE};
                border: none;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-weight: 600;
                text-align: left;
            }}
            QPushButton:hover {{
                color: {QUANTUM_BLUE_DARK};
                text-decoration: underline;
            }}
            QPushButton:pressed {{
                color: #1a2545;
            }}
            QPushButton:disabled {{
                color: #999999;
            }}
        """,
        "vars": {
            "QUANTUM_BLUE": QUANTUM_BLUE,
            "QUANTUM_BLUE_DARK": QUANTUM_BLUE_DARK,
        },
        "skip_base_style": True,
    },
    "icon": {
        "base": """
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: 12px;
                padding: 4px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: #f0f0f0;
            }}
        """,
        "vars": {},
        "skip_base_style": True,
    },
    "icon-danger": {
        "base": """
            QPushButton {{
                background-color: #f8d7da;
                color: #721c24;
                border: none;
                border-radius: 12px;
                font-size: 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #f5c6cb;
            }}
        """,
        "vars": {},
        "skip_base_style": True,
    },
    "icon-info": {
        "base": """
            QPushButton {{
                background-color: {QUANTUM_BLUE};
                color: {TEXT_LIGHT};
                border: none;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-weight: 700;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: {QUANTUM_BLUE_DARK};
            }}
            QPushButton:pressed {{
                background-color: #1a2545;
            }}
            QPushButton:disabled {{
                background-color: #cccccc;
                color: #666666;
            }}
        """,
        "vars": {
            "QUANTUM_BLUE": QUANTUM_BLUE,
            "QUANTUM_BLUE_DARK": QUANTUM_BLUE_DARK,
            "TEXT_LIGHT": TEXT_LIGHT,
        },
        "skip_base_style": True,
    },
}


class QuantumButton(QPushButton):
    _native_tooltip_style_applied = False

    def __init__(
        self,
        text: str = "",
        parent=None,
        button_type: str = "primary",
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ):
        super().__init__(text, parent)
        self.button_type = button_type
        self.custom_padding = padding
        self.custom_font_size = font_size
        self.disable_min_size = disable_min_size
        self._custom_tooltip_controller: QuantumTooltipController | None = None
        self._setup_style()

    def _setup_style(self):
        style_config = STYLES.get(self.button_type, STYLES["primary"])
        skip_base = style_config.get("skip_base_style", False)

        if not skip_base:
            base_style = f"""
                QPushButton {{
                    border: none;
                    border-radius: 9px;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: {self.custom_font_size};
                    font-weight: 600;
                    padding: {self.custom_padding};
                }}
            """
        else:
            base_style = ""

        min_size_style = ""
        if style_config.get("has_min_size", False) and not self.disable_min_size:
            min_size_style = """
                QPushButton {
                    min-height: 40px;
                    min-width: 150px;
                }
            """

        type_style = style_config["base"].format(**style_config["vars"])
        self.setStyleSheet(base_style + min_size_style + type_style)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_loading(self, loading: bool = True):
        if loading:
            self.setEnabled(False)
            self._original_text = self.text()
            self.setText("Carregando...")
        else:
            self.setEnabled(True)
            if hasattr(self, "_original_text"):
                self.setText(self._original_text)

    def set_custom_tooltip(
        self,
        text: str,
        *,
        title: str | None = None,
        position: str = "top",
        x_offset: int = 4,
        y_offset: int = 6,
    ):
        if self._custom_tooltip_controller is not None:
            self._custom_tooltip_controller.hide()
            self._custom_tooltip_controller = None

        tooltip_text = str(text or "").strip()
        self.setToolTip(tooltip_text)
        self.setStatusTip(tooltip_text)
        if tooltip_text:
            self._ensure_native_tooltip_style()

    @classmethod
    def _ensure_native_tooltip_style(cls) -> None:
        app = QApplication.instance()
        if app is None:
            return
        tooltip_style = """
    QToolTip {
        background-color: #FFFFFF;
        color: #000000;
        border: 1px solid #C7D3EC;
        border-radius: 6px;
        padding: 6px 8px;
        font-family: 'Montserrat', 'Segoe UI', Arial;
        font-size: 12px;
    }
"""
        current_style = app.styleSheet() or "" # type: ignore
        if ("QToolTip {" in current_style) and ("border: 1px solid #C7D3EC;" in current_style):
            cls._native_tooltip_style_applied = True
            return
        app.setStyleSheet(f"{current_style}\n{tooltip_style}") # type: ignore
        cls._native_tooltip_style_applied = True

    def enterEvent(self, event):
        super().enterEvent(event)
        if self._custom_tooltip_controller is not None:
            self._custom_tooltip_controller.show()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        if self._custom_tooltip_controller is not None:
            self._custom_tooltip_controller.hide()

    def set_qtawesome_icon(
        self,
        icon_name: str,
        *,
        color: str = TEXT_LIGHT,
        icon_size: int = 16,
        fallback_text: str = "",
    ):
        if qta is None:
            if fallback_text:
                self.setText(fallback_text)
            return

        try:
            self.setIcon(qta.icon(icon_name, color=color))
            self.setIconSize(QSize(icon_size, icon_size))
            if fallback_text:
                self.setText("")
        except Exception:
            if fallback_text:
                self.setText(fallback_text)

    @classmethod
    def primary(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="primary", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def secondary(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="secondary", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def tertiary(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="tertiary", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def danger(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="danger", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def success(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="success", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def info(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="info", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def infoSecondary(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="infoSecondary", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def link(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "8px 16px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="link", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def icon(
        cls,
        text: str = "",
        parent=None,
        *,
        padding: str = "4px",
        font_size: str = "14px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        return cls(text, parent, button_type="icon", padding=padding, font_size=font_size, disable_min_size=disable_min_size)

    @classmethod
    def icon_danger(
        cls,
        text: str = "",
        parent=None,
        *,
        icon_name: str = "fa5s.times",
        icon_color: str = "#721c24",
        icon_size: int = 14,
        padding: str = "4px",
        font_size: str = "16px",
        disable_min_size: bool = False,
    ) -> "QuantumButton":
        btn = cls(text, parent, button_type="icon-danger", padding=padding, font_size=font_size, disable_min_size=disable_min_size)
        btn.set_qtawesome_icon(icon_name, color=icon_color, icon_size=icon_size, fallback_text=text or "x")
        return btn

    @classmethod
    def icon_only_info(
        cls,
        parent=None,
        *,
        icon_name: str = "fa5s.history",
        icon_color: str = TEXT_LIGHT,
        icon_size: int = 16,
        button_size: int = 36,
        shape: str = "rounded_square",
        disable_min_size: bool = True,
    ) -> "QuantumButton":
        btn = cls(
            "",
            parent,
            button_type="icon-info",
            padding="0px",
            font_size="14px",
            disable_min_size=disable_min_size,
        )
        normalized_shape = str(shape or "rounded_square").strip().lower()
        border_radius = 8
        if normalized_shape == "circle":
            border_radius = button_size // 2
        elif normalized_shape == "square":
            border_radius = 0

        btn.setFixedSize(button_size, button_size)
        btn.setStyleSheet(
            btn.styleSheet()
            + f"""
            QPushButton {{
                border-radius: {border_radius}px;
            }}
            """
        )
        btn.set_qtawesome_icon(icon_name, color=icon_color, icon_size=icon_size, fallback_text="i")
        return btn

    @classmethod
    def icon_only_action(
        cls,
        parent=None,
        *,
        icon_name: str = "fa5s.pen",
        icon_color: str = TEXT_LIGHT,
        icon_size: int = 14,
        button_size: int = 30,
        shape: str = "rounded_square",
        tooltip_text: str | None = None,
    ) -> "QuantumButton":
        btn = cls.icon_only_info(
            parent,
            icon_name=icon_name,
            icon_color=icon_color,
            icon_size=icon_size,
            button_size=button_size,
            shape=shape,
            disable_min_size=True,
        )
        if tooltip_text:
            btn.setToolTip(tooltip_text)
            btn.setStatusTip(tooltip_text)
            btn.set_custom_tooltip(tooltip_text, position="top")
        return btn

    @classmethod
    def criar_novo(cls, parent=None) -> "QuantumButton":
        return cls.primary("+ Criar Novo", parent)

    @classmethod
    def salvar(cls, parent=None) -> "QuantumButton":
        return cls.success("Salvar", parent)

    @classmethod
    def cancelar(cls, parent=None) -> "QuantumButton":
        return cls.secondary("Cancelar", parent)

    @classmethod
    def excluir(cls, parent=None) -> "QuantumButton":
        return cls.danger("Excluir", parent)

    @classmethod
    def editar(cls, parent=None) -> "QuantumButton":
        return cls.info("Editar", parent)

    @classmethod
    def adicionar(cls, text: str = "+ Adicionar", parent=None) -> "QuantumButton":
        return cls.link(text, parent)

    @classmethod
    def remover_icon(cls, parent=None) -> "QuantumButton":
        btn = cls.icon_danger("", parent, icon_name="fa5s.times", icon_color="#721c24", icon_size=12)
        btn.setFixedSize(24, 24)
        return btn
