from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QPointF, QSizeF
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QPen
from PySide6.QtWidgets import QWidget, QPushButton

from globals import ASSETS, BASE_WINDOW_SIZE


class HomeFrame(QWidget):
    DESIGN_SIZE = QSizeF(*BASE_WINDOW_SIZE)

    BACKGROUND_SCALE_MODE = "cover"
    LOGO_SCALE_MODE = "contain"

    LOGO_RECT = QRectF(580, 18, 150, 38)

    BUTTON_RECT = QRectF(20, 375, 118, 34)

    def __init__(self, parent, controller):
        super().__init__(parent)

        self.controller = controller

        self.bg_pixmap = self._load_pixmap("background.png")
        self.logo_pixmap = self._load_pixmap("logo.png")

        self.btn_iniciar = QPushButton("Iniciar", self)
        self.btn_iniciar.setCursor(Qt.CursorShape.PointingHandCursor)

        self.btn_iniciar.clicked.connect(
            lambda: self.controller.show_frame("InicioFrame")
        )

        self.btn_iniciar.setStyleSheet("""
            QPushButton {
                background-color: #e8edf7;
                color: #14275f;
                border: none;
                border-radius: 9px;
                font-weight: 700;
            }

            QPushButton:hover {
                background-color: #f3f6fd;
            }

            QPushButton:pressed {
                background-color: #d9e0ed;
            }
        """)

        self._position_widgets()

    def _load_pixmap(self, filename):
        path = ASSETS / filename
        pixmap = QPixmap(str(path))

        if pixmap.isNull():
            raise FileNotFoundError(f"Could not load image: {path}")

        return pixmap

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        full_rect = QRectF(self.rect())

        self._draw_pixmap(
            painter,
            self.bg_pixmap,
            full_rect,
            self.BACKGROUND_SCALE_MODE
        )

        self._draw_top_line(painter)
        self._draw_pixmap(
            painter,
            self.logo_pixmap,
            self._rect(self.LOGO_RECT),
            self.LOGO_SCALE_MODE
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

        pen = QPen(QColor("#ffffff"))
        pen.setWidth(max(2, round(3 * scale)))
        painter.setPen(pen)

        painter.drawLine(
            self._point(18, 66),
            self._point(728, 66)
        )

        painter.restore()

    def _draw_title(self, painter):
        painter.save()

        font = QFont("Arial")
        font.setPixelSize(max(18, round(32 * self._font_scale())))
        font.setBold(True)

        painter.setFont(font)
        painter.setPen(QColor("#ffffff"))

        painter.drawText(
            self._rect(QRectF(21, 98, 400, 45)),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Motor Ciap"
        )

        painter.restore()

    def _draw_subtitle(self, painter):
        painter.save()

        font = QFont("Arial")
        font.setPixelSize(max(12, round(20 * self._font_scale())))

        painter.setFont(font)
        painter.setPen(QColor("#dfe6f5"))

        painter.drawText(
            self._rect(QRectF(21, 146, 620, 35)),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Ferramenta para automatizar a geração dos itens de CIAP"
        )

        painter.restore()

    def _draw_update_badge(self, painter):
        painter.save()

        scale = self._font_scale()

        badge_rect = self._rect(QRectF(20, 205, 260, 23))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#d9dee7"))
        painter.drawRoundedRect(
            badge_rect,
            badge_rect.height() / 2,
            badge_rect.height() / 2
        )

        self._draw_calendar_icon(painter, badge_rect)

        font = QFont("Arial")
        font.setPixelSize(max(8, round(11 * scale)))
        font.setBold(True)

        painter.setFont(font)
        painter.setPen(QColor("#203b7a"))

        text_rect = badge_rect.adjusted(
            40 * self._sx(),
            0,
            -10 * self._sx(),
            0
        )

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Ultima atualização em DD/MM/AAAA"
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
        painter.setBrush(QColor("#203b7a"))
        painter.drawRoundedRect(icon_rect, 2 * scale, 2 * scale)

        top_rect = QRectF(x, y, w, 4 * self._sy())
        painter.setBrush(QColor("#6378ad"))
        painter.drawRoundedRect(top_rect, 2 * scale, 2 * scale)

        body_rect = QRectF(
            x + 2 * self._sx(),
            y + 6 * self._sy(),
            w - 4 * self._sx(),
            h - 8 * self._sy()
        )

        painter.setBrush(QColor("#cfd5df"))
        painter.drawRect(body_rect)

    def _position_widgets(self):
        button_rect = self._rect(self.BUTTON_RECT).toRect()
        self.btn_iniciar.setGeometry(button_rect)

        font = self.btn_iniciar.font()
        font.setPixelSize(max(9, round(11 * self._font_scale())))
        font.setBold(True)
        self.btn_iniciar.setFont(font)

        self.btn_iniciar.raise_()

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
        return QRectF(
            rect.x() * self._sx(),
            rect.y() * self._sy(),
            rect.width() * self._sx(),
            rect.height() * self._sy()
        )

    def _point(self, x, y):
        return QPointF(
            x * self._sx(),
            y * self._sy()
        )

    def _sx(self):
        return max(1, self.width()) / self.DESIGN_SIZE.width()

    def _sy(self):
        return max(1, self.height()) / self.DESIGN_SIZE.height()

    def _font_scale(self):
        return min(self._sx(), self._sy())