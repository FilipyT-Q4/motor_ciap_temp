from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QPointF, QSizeF
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QWidget, QPushButton


ASSETS = Path(__file__).parent.parent / "assets"


class HomeFrame(QWidget):
    """
    PySide6 version of the Tkinter HomeFrame.

    The background image behaves like PIL ImageOps.fit:
    it fills the whole widget, keeps aspect ratio, and crops excess parts.
    """

    DESIGN_SIZE = QSizeF(800, 600)

    # Same position as your Tkinter canvas.create_window(120, 420, ...)
    BUTTON_CENTER_DESIGN = QPointF(120, 420)

    def __init__(self, parent, controller):
        super().__init__(parent)

        self.controller = controller

        self.bg_original = QPixmap(str(ASSETS / "background.png"))

        if self.bg_original.isNull():
            raise FileNotFoundError(f"Could not load background image: {ASSETS / 'home.png'}")

        self.btn_iniciar = QPushButton("Iniciar", self)
        self.btn_iniciar.setFixedSize(118, 34)
        self.btn_iniciar.setCursor(Qt.PointingHandCursor)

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

        self.btn_iniciar.raise_()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        target_rect = QRectF(self.rect())
        source_rect = self._source_rect_for_cover()

        painter.drawPixmap(target_rect, self.bg_original, source_rect)

    def resizeEvent(self, event):
        self._position_button()
        super().resizeEvent(event)

    def _source_rect_for_cover(self):
        """
        Returns the part of the image that should be drawn so the image fills
        the widget while preserving aspect ratio.

        This is equivalent to ImageOps.fit(...).
        """

        widget_width = max(1, self.width())
        widget_height = max(1, self.height())

        image_width = self.bg_original.width()
        image_height = self.bg_original.height()

        widget_ratio = widget_width / widget_height
        image_ratio = image_width / image_height

        if image_ratio > widget_ratio:
            # Image is wider than the widget, so crop left and right.
            source_height = image_height
            source_width = image_height * widget_ratio
            source_x = (image_width - source_width) / 2
            source_y = 0
        else:
            # Image is taller than the widget, so crop top and bottom.
            source_width = image_width
            source_height = image_width / widget_ratio
            source_x = 0
            source_y = (image_height - source_height) / 2

        return QRectF(source_x, source_y, source_width, source_height)

    def _position_button(self):
        """
        Keeps the button positioned relative to the background design.

        In the original Tkinter code, the button was centered at x=120, y=420
        on an 800x600 design.
        """

        center = self._design_point_to_widget(self.BUTTON_CENTER_DESIGN)

        x = round(center.x() - self.btn_iniciar.width() / 2)
        y = round(center.y() - self.btn_iniciar.height() / 2)

        self.btn_iniciar.move(x, y)

    def _design_point_to_widget(self, point):
        """
        Converts a point from the original 800x600 design coordinate system
        into the current widget coordinate system, including background crop.
        """

        image_point = QPointF(
            point.x() * self.bg_original.width() / self.DESIGN_SIZE.width(),
            point.y() * self.bg_original.height() / self.DESIGN_SIZE.height(),
        )

        source_rect = self._source_rect_for_cover()

        x = (
            (image_point.x() - source_rect.x())
            * self.width()
            / source_rect.width()
        )

        y = (
            (image_point.y() - source_rect.y())
            * self.height()
            / source_rect.height()
        )

        return QPointF(x, y)