from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont

from gui.inicio.styles import (
    FONT_FAMILY,
    COLOR_PRIMARY,
    COLOR_MUTED,
    COLOR_SUCCESS,
    COLOR_SUCCESS_BORDER,
    COLOR_SUCCESS_BG,
)


class ProgressBadge:
    def __init__(self, total=5):
        self.total = total

    def draw(self, painter, rect, selected, scale):
        painter.save()

        remaining = self.total - selected

        painter.setPen(QColor("#A9B8D6"))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)

        circle_size = 35 * scale
        circle = QRectF(
            rect.x() + 8 * scale,
            rect.y() + (rect.height() - circle_size) / 2,
            circle_size,
            circle_size,
        )

        painter.setPen(QColor(COLOR_SUCCESS_BORDER))
        painter.setBrush(QColor(COLOR_SUCCESS_BG))
        painter.drawEllipse(circle)

        circle_font = QFont(FONT_FAMILY)
        circle_font.setPixelSize(max(10, round(12 * scale)))
        circle_font.setBold(True)

        painter.setFont(circle_font)
        painter.setPen(QColor(COLOR_SUCCESS))
        painter.drawText(circle, Qt.AlignmentFlag.AlignCenter, f"{selected}/5")

        main_font = QFont(FONT_FAMILY)
        main_font.setPixelSize(max(9, round(11 * scale)))
        main_font.setBold(True)

        painter.setFont(main_font)
        painter.setPen(QColor(COLOR_PRIMARY))

        painter.drawText(
            rect.adjusted(50 * scale, 7 * scale, -8 * scale, -24 * scale),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"Selecionados {selected} de {self.total}",
        )

        sub_font = QFont(FONT_FAMILY)
        sub_font.setPixelSize(max(8, round(9 * scale)))

        painter.setFont(sub_font)
        painter.setPen(QColor(COLOR_MUTED))

        painter.drawText(
            rect.adjusted(50 * scale, 25 * scale, -8 * scale, -6 * scale),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"Faltam {remaining} itens para continuar.",
        )

        painter.restore()