from __future__ import annotations

from PySide6.QtCore import QTimer, Qt, QRectF
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class _SpinnerWidget(QWidget):
    def __init__(self, parent: QWidget | None = None, size: int = 30, line_width: int = 3):
        super().__init__(parent)
        self._angle = 0
        self._size = int(size)
        self._line_width = int(line_width)
        self.setFixedSize(self._size, self._size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_angle(self, angle: int) -> None:
        self._angle = int(angle)
        self.update()

    def paintEvent(self, event):  # type: ignore[override]
        _ = event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        margin = self._line_width / 2
        rect = QRectF(margin, margin, self._size - self._line_width, self._size - self._line_width)

        pen_bg = QPen(QColor("#E2E8F5"), self._line_width)
        pen_bg.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_bg)
        painter.drawEllipse(rect)

        pen_fg = QPen(QColor("#2B4C7E"), self._line_width)
        pen_fg.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_fg)
        start_angle = (90 - self._angle) * 16
        span_angle = 95 * 16
        painter.drawArc(rect, start_angle, span_angle)


class QuantumBlockingUploadToast(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._allow_close = False
        self._total = 0
        self._spinner_angle = 0
        self._default_message = "Preparando envio..."
        self._show_counter = True

        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint | Qt.WindowType.CustomizeWindowHint)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setModal(True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setObjectName("quantumBlockingUploadToast")
        self.setStyleSheet(
            """
            QDialog#quantumBlockingUploadToast {
                background: transparent;
            }
            QFrame#quantumBlockingUploadToastCard {
                background: rgba(255, 255, 255, 242);
                border: 1px solid rgba(28, 54, 102, 0.14);
                border-radius: 12px;
            }
            QLabel {
                background: transparent;
                border: none;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }
            QLabel#uploadToastTitle {
                color: #1F2C4C;
                font-size: 14px;
                font-weight: 700;
            }
            QLabel#uploadToastMessage {
                color: #3D4E74;
                font-size: 12px;
                font-weight: 500;
            }
            QLabel#uploadToastCounter {
                color: #5B6B90;
                font-size: 11px;
                font-weight: 600;
            }
            """
        )
        self._build_ui()

        self._spinner_timer = QTimer(self)
        self._spinner_timer.timeout.connect(self._rotate_spinner)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        card = QFrame(self)
        card.setObjectName("quantumBlockingUploadToastCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(8)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(8)
        self.spinner = _SpinnerWidget(card, size=28, line_width=3)
        title_row.addWidget(self.spinner, 0, Qt.AlignmentFlag.AlignTop)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(4)
        self.title_label = QLabel("Enviando documentos")
        self.title_label.setObjectName("uploadToastTitle")
        title_col.addWidget(self.title_label)
        self.message_label = QLabel("Preparando envio...")
        self.message_label.setObjectName("uploadToastMessage")
        self.message_label.setWordWrap(True)
        title_col.addWidget(self.message_label)
        title_row.addLayout(title_col, 1)

        card_layout.addLayout(title_row)

        self.counter_label = QLabel("0 enviado(s) | 0 restante(s)")
        self.counter_label.setObjectName("uploadToastCounter")
        card_layout.addWidget(self.counter_label)

        root.addWidget(card)
        self.setFixedSize(500, 132)

    def start(
        self,
        *,
        total: int,
        title: str,
        message: str = "Preparando envio...",
        show_counter: bool = True,
    ) -> None:
        self._allow_close = False
        self._total = max(0, int(total))
        self._show_counter = bool(show_counter)
        self._default_message = str(message or "Carregando...")
        self.title_label.setText(str(title or "Enviando documentos"))
        self.counter_label.setVisible(self._show_counter)
        self.update_progress(current=0, total=self._total, file_name=None, failed=False)
        self._spinner_angle = 0
        self._spinner_timer.start(50)
        self._reposition()
        self.show()
        self.raise_()

    def update_progress(
        self,
        *,
        current: int,
        total: int | None = None,
        file_name: str | None,
        failed: bool = False,
    ) -> None:
        if total is not None:
            self._total = max(0, int(total))
        current = max(0, int(current))
        pending = max(self._total - current, 0)

        if file_name:
            prefix = "Falha no envio" if failed else "Enviado"
            self.message_label.setText(f"{prefix}: {file_name}")
        else:
            self.message_label.setText(self._default_message)

        if self._show_counter:
            self.counter_label.setText(f"{current} enviado(s) | {pending} restante(s)")
        self._reposition()

    def finish(self) -> None:
        self._spinner_timer.stop()
        self._allow_close = True
        self.hide()

    def _rotate_spinner(self) -> None:
        self._spinner_angle = (self._spinner_angle + 14) % 360
        self.spinner.set_angle(self._spinner_angle)

    def _reposition(self) -> None:
        parent = self.parentWidget()
        if parent:
            top = parent.window()
            center = top.frameGeometry().center()
            self.move(center.x() - (self.width() // 2), center.y() - (self.height() // 2))
            return

        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        rect = screen.availableGeometry()
        self.move(rect.center().x() - (self.width() // 2), rect.center().y() - (self.height() // 2))

    def closeEvent(self, event):  # type: ignore[override]
        if self._allow_close:
            super().closeEvent(event)
            return
        event.ignore()

    def reject(self) -> None:  # type: ignore[override]
        if self._allow_close:
            super().reject()

    def keyPressEvent(self, event):  # type: ignore[override]
        if not self._allow_close and event.key() == Qt.Key.Key_Escape:
            event.ignore()
            return
        super().keyPressEvent(event)


__all__ = ["QuantumBlockingUploadToast"]
