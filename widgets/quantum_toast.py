from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QLabel, QWidget


class QuantumToast(QWidget):
    def __init__(
        self,
        parent: QWidget,
        message: str,
        *,
        toast_type: str = "success",
        duration_ms: int = 2600,
    ):
        super().__init__(parent)
        self._duration_ms = max(1200, int(duration_ms))

        self.setWindowFlags(Qt.WindowType.Widget | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._label = QLabel(message, self)
        self._label.setWordWrap(True)
        self._label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        bg_color = "#1E7E34" if toast_type == "success" else "#C0392B"
        self.setStyleSheet(
            f"""
            QWidget {{
                background-color: rgba(0, 0, 0, 0);
            }}
            QLabel {{
                background-color: {bg_color};
                color: white;
                border-radius: 8px;
                padding: 10px 14px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 13px;
                font-weight: 600;
            }}
            """
        )

        self._label.adjustSize()
        width = min(max(self._label.sizeHint().width(), 260), 480)
        height = max(self._label.sizeHint().height(), 48)
        self.resize(width, height)
        self._label.setGeometry(0, 0, width, height)

    def showEvent(self, event):
        super().showEvent(event)
        self._reposition()
        QTimer.singleShot(self._duration_ms, self._close_toast)

    def _reposition(self):
        parent = self.parentWidget()
        if parent is None:
            return
        x = max(16, parent.width() - self.width() - 24)
        y = max(16, parent.height() - self.height() - 24)
        self.move(x, y)
        self.raise_()

    def _close_toast(self):
        self.hide()
        self.deleteLater()

    @classmethod
    def show_message(
        cls,
        parent: QWidget,
        message: str,
        *,
        toast_type: str = "success",
        duration_ms: int = 2600,
    ) -> "QuantumToast":
        toast = cls(parent, message, toast_type=toast_type, duration_ms=duration_ms)
        toast.show()
        return toast
