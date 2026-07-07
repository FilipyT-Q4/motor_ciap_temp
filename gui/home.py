from PySide6.QtCore import Qt, QRectF, QPointF, QSizeF
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QPen
from PySide6.QtWidgets import QWidget, QPushButton

from globals import ASSETS, BASE_WINDOW_SIZE


try:
    from widgets.quantum_button import QuantumButton
except Exception:
    QuantumButton = None


try:
    from config.styles import (
        QUANTUM_BLUE_DARK,
        QUANTUM_BLUE_HOVER,
        TEXT_LIGHT,
    )
except Exception:
    QUANTUM_BLUE_DARK = "#14275F"
    QUANTUM_BLUE_HOVER = "#E8EDF7"
    TEXT_LIGHT = "#FFFFFF"


class HomeFrame(QWidget):
    DESIGN_SIZE = QSizeF(*BASE_WINDOW_SIZE)

    BACKGROUND_SCALE_MODE = "cover"
    LOGO_SCALE_MODE = "contain"

    # O layout foi desenhado para uma base 800x600.
    LOGO_RECT = QRectF(580, 18, 207, 50)
    BUTTON_RECT = QRectF(20, 375, 118, 34)

    # Evita que o design inteiro fique gigante no fullscreen.
    MAX_UI_SCALE = 1.25

    # Move o conteúdo um pouco para dentro quando sobra espaço.
    CONTENT_SHIFT_X = 0.06
    CONTENT_SHIFT_Y = 0.04

    FONT_FAMILY = "Montserrat"

    def __init__(self, parent, controller):
        super().__init__(parent)

        self.controller = controller

        self.bg_pixmap = self._load_pixmap("background.png")
        self.logo_pixmap = self._load_pixmap("logo.png")

        self.btn_iniciar = self._create_start_button()
        self._start_button_base_style = self.btn_iniciar.styleSheet()

        self.btn_iniciar.clicked.connect(self._on_start_clicked)

        self._position_widgets()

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

    def _load_pixmap(self, filename):
        path = ASSETS / filename
        pixmap = QPixmap(str(path))

        if pixmap.isNull():
            raise FileNotFoundError(f"Could not load image: {path}")

        return pixmap

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        full_rect = QRectF(self.rect())

        self._draw_pixmap(
            painter,
            self.bg_pixmap,
            full_rect,
            self.BACKGROUND_SCALE_MODE,
        )

        self._draw_top_line(painter)

        self._draw_pixmap(
            painter,
            self.logo_pixmap,
            self._right_anchored_rect(self.LOGO_RECT),
            self.LOGO_SCALE_MODE,
        )

        self._draw_title(painter)
        self._draw_subtitle(painter)
        self._draw_update_badge(painter)

    def resizeEvent(self, event):
        self._position_widgets()
        self.update()
        super().resizeEvent(event)

    def _draw_top_line(self, painter):
        painter.save()

        scale = self._font_scale()

        pen = QPen(QColor(TEXT_LIGHT))
        pen.setWidth(max(2, round(3 * scale)))
        painter.setPen(pen)

        y = self._y(80)

        painter.drawLine(
            QPointF(self._x(18), y),
            QPointF(self._right_x(728), y),
        )

        painter.restore()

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

    def _position_widgets(self):
        button_rect = self._rect(self.BUTTON_RECT).toRect()
        self.btn_iniciar.setGeometry(button_rect)

        self._apply_start_button_style()

        self.btn_iniciar.raise_()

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

    def _draw_pixmap(self, painter, pixmap, target_rect, mode):
        source_rect = QRectF(pixmap.rect())

        if mode == "stretch":
            painter.drawPixmap(target_rect, pixmap, source_rect)
            return

        if mode == "cover":
            cover_source = self._cover_source_rect(pixmap, target_rect)
            painter.drawPixmap(target_rect, pixmap, cover_source)
            return

        if mode == "contain":
            contain_target = self._contain_target_rect(pixmap, target_rect)
            painter.drawPixmap(contain_target, pixmap, source_rect)
            return

        if mode == "tile":
            painter.drawTiledPixmap(target_rect.toRect(), pixmap)
            return

        raise ValueError(f"Invalid pixmap scale mode: {mode}")

    def _cover_source_rect(self, pixmap, target_rect):
        target_width = max(1, target_rect.width())
        target_height = max(1, target_rect.height())

        image_width = pixmap.width()
        image_height = pixmap.height()

        target_ratio = target_width / target_height
        image_ratio = image_width / image_height

        if image_ratio > target_ratio:
            source_height = image_height
            source_width = image_height * target_ratio
            source_x = (image_width - source_width) / 2
            source_y = 0
        else:
            source_width = image_width
            source_height = image_width / target_ratio
            source_x = 0
            source_y = (image_height - source_height) / 2

        return QRectF(source_x, source_y, source_width, source_height)

    def _contain_target_rect(self, pixmap, target_rect):
        target_width = max(1, target_rect.width())
        target_height = max(1, target_rect.height())

        image_width = pixmap.width()
        image_height = pixmap.height()

        target_ratio = target_width / target_height
        image_ratio = image_width / image_height

        if image_ratio > target_ratio:
            width = target_width
            height = width / image_ratio
            x = target_rect.x()
            y = target_rect.y() + (target_height - height) / 2
        else:
            height = target_height
            width = height * image_ratio
            x = target_rect.x() + (target_width - width) / 2
            y = target_rect.y()

        return QRectF(x, y, width, height)

    def _rect(self, rect):
        scale = self._ui_scale()

        return QRectF(
            self._x(rect.x()),
            self._y(rect.y()),
            rect.width() * scale,
            rect.height() * scale,
        )

    def _right_anchored_rect(self, rect):
        scale = self._ui_scale()

        design_right_margin = self.DESIGN_SIZE.width() - (
            rect.x() + rect.width()
        )

        width = rect.width() * scale
        height = rect.height() * scale

        x = self.width() - design_right_margin * scale - width
        y = self._y(rect.y())

        return QRectF(x, y, width, height)

    def _point(self, x, y):
        return QPointF(
            self._x(x),
            self._y(y),
        )

    def _x(self, x):
        return self._extra_x() + x * self._ui_scale()

    def _y(self, y):
        return self._extra_y() + y * self._ui_scale()

    def _right_x(self, design_x):
        scale = self._ui_scale()
        design_right_margin = self.DESIGN_SIZE.width() - design_x

        return self.width() - design_right_margin * scale

    def _extra_x(self):
        scale = self._ui_scale()
        remaining_space = self.width() - self.DESIGN_SIZE.width() * scale

        return max(0, remaining_space * self.CONTENT_SHIFT_X)

    def _extra_y(self):
        scale = self._ui_scale()
        remaining_space = self.height() - self.DESIGN_SIZE.height() * scale

        return max(0, remaining_space * self.CONTENT_SHIFT_Y)

    def _sx(self):
        return self._ui_scale()

    def _sy(self):
        return self._ui_scale()

    def _font_scale(self):
        return self._ui_scale()

    def _ui_scale(self):
        width_scale = max(1, self.width()) / self.DESIGN_SIZE.width()
        height_scale = max(1, self.height()) / self.DESIGN_SIZE.height()

        natural_scale = min(width_scale, height_scale)

        return max(0.1, min(natural_scale, self.MAX_UI_SCALE))