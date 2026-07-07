from PySide6.QtCore import Qt, QRectF, QPointF, QSizeF
from PySide6.QtGui import QPainter, QPixmap, QColor, QPen
from PySide6.QtWidgets import QWidget

from globals import ASSETS, BASE_WINDOW_SIZE


try:
    from config.styles import TEXT_LIGHT
except Exception:
    TEXT_LIGHT = "#FFFFFF"


class QuantumNav(QWidget):
    """
    Base reusable screen.

    Draws the shared:
        - background image
        - logo
        - top horizontal line

    Child screens only need to implement:
        - draw_page_content()
        - position_page_widgets()
    """

    DESIGN_SIZE = QSizeF(*BASE_WINDOW_SIZE)

    BACKGROUND_IMAGE = "background.png"
    LOGO_IMAGE = "logo.png"

    BACKGROUND_SCALE_MODE = "cover"
    LOGO_SCALE_MODE = "contain"

    # Design base: 800x600
    # X is no longer used for final logo positioning.
    # Width and height are still used.
    LOGO_RECT = QRectF(580, 18, 207, 50)

    HEADER_LINE_Y = 80
    HEADER_LINE_WIDTH = 3

    # Line stretches across most of the real window width.
    HEADER_LINE_LEFT_MARGIN = 18
    HEADER_LINE_RIGHT_MARGIN = 18

    # Distance between the logo's right edge and the line's right edge.
    # Use 0 if the logo should end exactly with the line.
    LOGO_RIGHT_OFFSET = 0

    MAX_UI_SCALE = 1.25

    # Used by page content only.
    CONTENT_SHIFT_X = 0.06
    CONTENT_SHIFT_Y = 0.04

    def __init__(self, parent=None, controller=None):
        super().__init__(parent)

        self.controller = controller

        self.bg_pixmap = self._load_pixmap(self.BACKGROUND_IMAGE)
        self.logo_pixmap = self._load_pixmap(self.LOGO_IMAGE)

        self.setAutoFillBackground(False)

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

        self._draw_shared_background(painter)
        self.draw_page_content(painter)

    def resizeEvent(self, event):
        self.position_page_widgets()
        self.update()
        super().resizeEvent(event)

    def _draw_shared_background(self, painter):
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
            self._logo_rect(),
            self.LOGO_SCALE_MODE,
        )

    def _draw_top_line(self, painter):
        painter.save()

        scale = self._font_scale()

        pen = QPen(QColor(TEXT_LIGHT))
        pen.setWidth(max(2, round(self.HEADER_LINE_WIDTH * scale)))
        painter.setPen(pen)

        y = self._header_y(self.HEADER_LINE_Y)

        painter.drawLine(
            QPointF(self._header_line_start_x(), y),
            QPointF(self._header_line_end_x(), y),
        )

        painter.restore()

    def _header_line_start_x(self):
        return self.HEADER_LINE_LEFT_MARGIN * self._ui_scale()

    def _header_line_end_x(self):
        return self.width() - self.HEADER_LINE_RIGHT_MARGIN * self._ui_scale()

    def draw_page_content(self, painter):
        pass

    def position_page_widgets(self):
        pass

    # -------------------------------------------------------------------------
    # Image drawing
    # -------------------------------------------------------------------------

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

    # -------------------------------------------------------------------------
    # Shared header geometry
    # -------------------------------------------------------------------------

    def _logo_rect(self):
        """
        Positions the logo so its right edge follows the right end of the line.
        """

        scale = self._ui_scale()

        width = self.LOGO_RECT.width() * scale
        height = self.LOGO_RECT.height() * scale

        right_x = self._header_line_end_x() - self.LOGO_RIGHT_OFFSET * scale

        x = right_x - width
        y = self._header_y(self.LOGO_RECT.y())

        return QRectF(x, y, width, height)

    def _header_y(self, design_y):
        return self._extra_y() + design_y * self._ui_scale()

    # -------------------------------------------------------------------------
    # Page content geometry
    # -------------------------------------------------------------------------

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

        design_right_margin = self.DESIGN_SIZE.width() - rect.right()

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

    def _x(self, design_x):
        return self._extra_x() + design_x * self._ui_scale()

    def _y(self, design_y):
        return self._extra_y() + design_y * self._ui_scale()

    def _right_x(self, design_x):
        scale = self._ui_scale()
        design_right_margin = self.DESIGN_SIZE.width() - design_x

        return self.width() - design_right_margin * scale

    # -------------------------------------------------------------------------
    # Responsive scale
    # -------------------------------------------------------------------------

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