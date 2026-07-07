from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QEnterEvent, QFont
from src.config.styles import QUANTUM_CARD, QUANTUM_BLUE, TEXT_LIGHT


class QuantumCard(QWidget):
    def __init__(
        self,
        titulo: str,
        subtitulo: str,
        valor_kpi: str,
        parent=None,
        height: int = 180,
        border_radius: int = 8
    ):
        super().__init__(parent)
        
        self.border_radius = border_radius
        self.setFixedHeight(height)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("Card")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(21, 21, 21, 21)
        layout.setSpacing(13)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        
        title_container = QWidget()
        title_container.setObjectName("cardTitleContainer")
        title_container.setStyleSheet("background-color: transparent;")
        title_layout = QVBoxLayout(title_container)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(5)

        self.label_titulo = QLabel(titulo)
        self.label_titulo.setObjectName("cardTitle")
        self.label_titulo.setFont(QFont("Montserrat", 12, QFont.Weight.Bold))
        self.label_titulo.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label_titulo.setWordWrap(True)
        title_layout.addWidget(self.label_titulo)

        self.label_subtitulo = QLabel(subtitulo)
        self.label_subtitulo.setObjectName("cardSubtitle")
        self.label_subtitulo.setFont(QFont("Montserrat", 10, QFont.Weight.Medium))
        self.label_subtitulo.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label_subtitulo.setWordWrap(True)
        title_layout.addWidget(self.label_subtitulo)

        layout.addWidget(title_container)
        
        self.label_kpi = QLabel(valor_kpi)
        self.label_kpi.setObjectName("cardKpi")
        self.label_kpi.setFont(QFont("Montserrat", 44, QFont.Weight.Bold))
        self.label_kpi.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.label_kpi)
        
        self._apply_style(False)
    
    def _apply_style(self, is_hovered: bool):
        if is_hovered:
            self.setStyleSheet(f"""
                QWidget#Card {{
                    background-color: {QUANTUM_BLUE};
                    border-radius: {self.border_radius}px;
                }}
                QWidget#Card QLabel {{
                    color: {TEXT_LIGHT};
                    background-color: transparent;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QWidget#Card {{
                    background-color: {QUANTUM_CARD};
                    border-radius: {self.border_radius}px;
                }}
                QWidget#Card QLabel#cardTitle {{
                    color: rgba(0, 0, 0, 0.8);
                    background-color: transparent;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                }}
                QWidget#Card QLabel#cardSubtitle {{
                    color: rgba(0, 0, 0, 0.6);
                    background-color: transparent;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                }}
                QWidget#Card QLabel#cardKpi {{
                    color: {QUANTUM_BLUE};
                    background-color: transparent;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                }}
            """)
    
    def enterEvent(self, event: QEnterEvent):
        super().enterEvent(event)
        self._apply_style(True)
    
    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._apply_style(False)
    
    def set_valor(self, valor: str | int):
        self.label_kpi.setText(str(valor))
    
    def set_titulo(self, titulo: str):
        self.label_titulo.setText(titulo)
    
    def set_subtitulo(self, subtitulo: str):
        self.label_subtitulo.setText(subtitulo)


__all__ = ["QuantumCard"]
