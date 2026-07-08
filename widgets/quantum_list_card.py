from PySide6.QtWidgets import QFrame, QVBoxLayout


class QuantumListCard(QFrame):
    def __init__(
        self,
        parent=None,
        *,
        padding: int = 10,
        border_radius: int = 10,
        border_color: str = "#D8E1F2",
        background_color: str = "#F9FBFF",
    ):
        super().__init__(parent)
        self.setObjectName("QuantumListCard")
        self.setStyleSheet(
            f"""
            QFrame#QuantumListCard {{
                border: 1px solid {border_color};
                border-radius: {border_radius}px;
                background: {background_color};
            }}
            QFrame#QuantumListCard QLabel {{
                border: none;
                background: transparent;
                color: rgba(0, 0, 0, 0.85);
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            """
        )
        self._content_layout = QVBoxLayout(self)
        self._content_layout.setContentsMargins(padding, padding, padding, padding)
        self._content_layout.setSpacing(8)

    @property
    def content_layout(self) -> QVBoxLayout:
        return self._content_layout


__all__ = ["QuantumListCard"]
