from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QPushButton

from gui.components.nav import QuantumNav


try:
    from widgets.quantum_button import QuantumButton
except Exception:
    try:
        from widgets.quantum_button import QuantumButton
    except Exception:
        QuantumButton = None


try:
    from config.styles import QUANTUM_BLUE_DARK, TEXT_LIGHT
except Exception:
    try:
        from config.styles import QUANTUM_BLUE_DARK, TEXT_LIGHT
    except Exception:
        QUANTUM_BLUE_DARK = "#14275F"
        TEXT_LIGHT = "#FFFFFF"


class HomeFrame(QuantumNav):
    BUTTON_RECT = QRectF(20, 375, 118, 34)

    FONT_FAMILY = "Montserrat"

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.btn_iniciar = self._create_start_button()
        self._start_button_base_style = self.btn_iniciar.styleSheet()

        self.btn_iniciar.clicked.connect(self._on_start_clicked)

        self.position_page_widgets()

    def _create_start_button(self):
        if QuantumButton is not None:
            button = QuantumButton.infoSecondary(
                "Iniciar",
                self,
                padding="0px",
                font_size="11px",
                disable_min_size=True,
            )
        else:
            button = QPushButton("Iniciar", self)

        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        return button

    def _on_start_clicked(self):
        self.controller.show_frame("InicioFrame")

    def draw_page_content(self, painter):
        self._draw_title(painter)
        self._draw_subtitle(painter)
        self._draw_update_badge(painter)

    def position_page_widgets(self):
        if not hasattr(self, "btn_iniciar"):
            return

        button_rect = self._rect(self.BUTTON_RECT).toRect()
        self.btn_iniciar.setGeometry(button_rect)

        self._apply_start_button_style()

        self.btn_iniciar.raise_()

    def _draw_title(self, painter):
        painter.save()

        font = QFont(self.FONT_FAMILY)
        font.setPixelSize(max(18, round(32 * self._font_scale())))
        font.setBold(True)

        painter.setFont(font)
        painter.setPen(QColor(TEXT_LIGHT))

        painter.drawText(
            self._rect(QRectF(21, 98, 400, 45)),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Motor Ciap",
        )

        painter.restore()

    def _draw_subtitle(self, painter):
        painter.save()

        font = QFont(self.FONT_FAMILY)
        font.setPixelSize(max(12, round(20 * self._font_scale())))
        font.setWeight(QFont.Weight.Light)

        painter.setFont(font)
        painter.setPen(QColor("#DFE6F5"))

        painter.drawText(
            self._rect(QRectF(21, 146, 620, 35)),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Ferramenta para automatizar a geração dos itens de CIAP",
        )

        painter.restore()

    def _draw_update_badge(self, painter):
        painter.save()

        scale = self._font_scale()

        badge_rect = self._rect(QRectF(20, 205, 260, 23))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#D9DEE7"))

        painter.drawRoundedRect(
            badge_rect,
            badge_rect.height() / 2,
            badge_rect.height() / 2,
        )

        self._draw_calendar_icon(painter, badge_rect)

        font = QFont(self.FONT_FAMILY)
        font.setPixelSize(max(8, round(11 * scale)))
        font.setBold(True)

        painter.setFont(font)
        painter.setPen(QColor(QUANTUM_BLUE_DARK))

        text_rect = badge_rect.adjusted(
            40 * self._sx(),
            0,
            -10 * self._sx(),
            0,
        )

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Última atualização em DD/MM/AAAA",
        )

        painter.restore()

    def _draw_calendar_icon(self, painter, badge_rect):
        scale = self._font_scale()

        x = badge_rect.x() + 14 * self._sx()
        y = badge_rect.y() + 5 * self._sy()
        w = 15 * self._sx()
        h = 14 * self._sy()

        icon_rect = QRectF(x, y, w, h)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(QUANTUM_BLUE_DARK))
        painter.drawRoundedRect(icon_rect, 2 * scale, 2 * scale)

        top_rect = QRectF(x, y, w, 4 * self._sy())
        painter.setBrush(QColor("#6378AD"))
        painter.drawRoundedRect(top_rect, 2 * scale, 2 * scale)

        body_rect = QRectF(
            x + 2 * self._sx(),
            y + 6 * self._sy(),
            w - 4 * self._sx(),
            h - 8 * self._sy(),
        )

        painter.setBrush(QColor("#CFD5DF"))
        painter.drawRect(body_rect)

    def _apply_start_button_style(self):
        scale = self._font_scale()

        font_size = max(9, round(11 * scale))
        border_radius = max(7, round(9 * scale))

        self.btn_iniciar.setStyleSheet(
            self._start_button_base_style
            + f"""
            QPushButton {{
                min-width: 0px;
                min-height: 0px;
                padding: 0px;
                border: none;
                border-radius: {border_radius}px;
                background-color: #E8EDF7;
                color: {QUANTUM_BLUE_DARK};
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: {font_size}px;
                font-weight: 700;
            }}

            QPushButton:hover {{
                background-color: #F3F6FD;
                color: {QUANTUM_BLUE_DARK};
            }}

            QPushButton:pressed {{
                background-color: #D9E0ED;
                color: {QUANTUM_BLUE_DARK};
            }}

            QPushButton:disabled {{
                background-color: #C9CED8;
                color: #7C8495;
            }}
            """
        )