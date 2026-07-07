from PySide6.QtWidgets import QLineEdit, QWidget, QVBoxLayout, QLabel, QToolButton
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QResizeEvent

from src.widgets.quantum_text_edit import QuantumTextContextMenuMixin

try:
    import qtawesome as qta
except Exception:  # pragma: no cover
    qta = None


class QuantumInput(QuantumTextContextMenuMixin, QLineEdit):
    def __init__(self, placeholder="", parent=None, input_type="text"):
        super().__init__(parent)
        self.input_type = input_type
        self._password_visible = False
        self._toggle_button: QToolButton | None = None

        self.setPlaceholderText(placeholder)
        self._setup_style()

        if input_type == "password":
            self.setEchoMode(QLineEdit.EchoMode.Password)
            self._setup_password_toggle()
        elif input_type == "email":
            self.setInputMethodHints(Qt.InputMethodHint.ImhEmailCharactersOnly)

    def _get_padding_right(self):
        return 44 if self.input_type == "password" else 12

    def _base_style(self, background_color, border, text_color="black"):
        padding_right = self._get_padding_right()
        return f"""
            QLineEdit {{
                background-color: {background_color};
                color: {text_color};
                border: {border};
                border-radius: 5px;
                padding: 8px {padding_right}px 8px 12px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 14px;
                min-height: 35px;
            }}
            QLineEdit:disabled {{
                background-color: #f5f5f5;
                color: #999;
            }}
        """

    def _setup_style(self):
        self.setStyleSheet(
            self._base_style("#E0E0E0", "1px solid #888") +
            """
            QLineEdit:focus {
                border: 2px solid #2B4C7E;
                background-color: white;
            }
            """
        )

    def _setup_password_toggle(self):
        self._toggle_button = QToolButton(self)
        self._toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self._toggle_button.setStyleSheet("""
            QToolButton {
                border: none;
                background: transparent;
                padding: 0px;
                margin: 0px;
            }
        """)
        self._toggle_button.clicked.connect(self._toggle_password_visibility)
        self._update_password_icon()
        self._update_toggle_button_position()

    def _update_password_icon(self):
        if self._toggle_button is None:
            return

        icon_name = "fa5s.eye" if self._password_visible else "fa5s.eye-slash"

        if qta is not None:
            try:
                self._toggle_button.setIcon(qta.icon(icon_name, color="#5A657F"))
                self._toggle_button.setIconSize(self._toggle_button.size() * 0.42)
                return
            except Exception:
                pass

        self._toggle_button.setIcon(
            self.style().standardIcon(self.style().StandardPixmap.SP_DialogYesButton)
        )

    def _update_toggle_button_position(self):
        if self._toggle_button is None:
            return

        button_size = max(28, self.height() - 6)
        right_margin = 8

        x = self.width() - button_size - right_margin
        y = (self.height() - button_size) // 2

        self._toggle_button.setFixedSize(button_size, button_size)
        self._toggle_button.move(x, y)
        self._toggle_button.setIconSize(self._toggle_button.size() * 0.42)

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)
        self._update_toggle_button_position()

    def _toggle_password_visibility(self):
        self._password_visible = not self._password_visible
        self.setEchoMode(
            QLineEdit.EchoMode.Normal
            if self._password_visible
            else QLineEdit.EchoMode.Password
        )
        self._update_password_icon()

    def set_error(self, has_error=True):
        if has_error:
            self.setStyleSheet(
                self._base_style("#ffe6e6", "2px solid #dc3545")
            )
        else:
            self._setup_style()

    def set_success(self):
        self.setStyleSheet(
            self._base_style("#e6ffe6", "2px solid #28a745")
        )


class QuantumInputWithLabel(QWidget):
    textChanged = Signal(str)

    def __init__(self, label="", placeholder="", parent=None, input_type="text", required=False, is_white=False):
        super().__init__(parent)
        self.required = required
        self.is_white = is_white

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        label_text = label
        if required:
            label_text += " *"

        label_color = "white" if is_white else "#333"
        self.label = QLabel(label_text)
        self.label.setStyleSheet(f"""
            QLabel {{
                color: {label_color};
                background: transparent;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 13px;
                font-weight: 600;
            }}
        """)
        layout.addWidget(self.label)

        self.input = QuantumInput(placeholder, input_type=input_type)
        self.input.textChanged.connect(self.textChanged.emit)
        layout.addWidget(self.input)

        self.error_label = QLabel()
        self.error_label.setStyleSheet("""
            QLabel {
                color: #dc3545;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
            }
        """)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        self.setLayout(layout)

    def text(self):
        return self.input.text()

    def setText(self, text):
        self.input.setText(text)

    def setEnabled(self, enabled: bool):
        self.input.setEnabled(enabled)

    def clear(self):
        self.input.clear()
        self.clear_error()

    def set_error(self, message=""):
        self.input.set_error(True)
        if message:
            self.error_label.setText(message)
            self.error_label.show()

    def clear_error(self):
        self.input.set_error(False)
        self.error_label.hide()

    def validate(self):
        if self.required and not self.text().strip():
            self.set_error("Este campo é obrigatório")
            return False

        if self.input.input_type == "email" and self.text().strip():
            if "@" not in self.text() or "." not in self.text():
                self.set_error("E-mail inválido")
                return False

        self.clear_error()
        return True