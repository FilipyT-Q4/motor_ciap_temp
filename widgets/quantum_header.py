import os
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QPainter, QColor
from src.config.styles import QUANTUM_BLUE
from src.config.paths import QUANTUM4_LOGO_PATH


class QuantumHeader(QWidget):
    
    def __init__(self, title: str = "Sistema Quantum", bg_pixmap: QPixmap | None = None, parent=None):
        super().__init__(parent)
        
        self.title_text = title
        self.bg_pixmap = bg_pixmap
        
        self.setFixedHeight(100)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(51, 20, 51, 20)
        layout.setSpacing(0)
        
        self.title_label = QLabel(self.title_text)
        self.title_label.setStyleSheet("""
            QLabel {
                color: white;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 24px;
                font-weight: 700;
                background-color: transparent;
            }
        """)
        layout.addWidget(self.title_label)
        
        layout.addStretch()
        
        self.logo_label = QLabel()
        self._load_logo()
        self.logo_label.setStyleSheet("background-color: transparent;")
        layout.addWidget(self.logo_label)
    
    def _load_logo(self):
        try:
            if os.path.exists(QUANTUM4_LOGO_PATH):
                pixmap = QPixmap(QUANTUM4_LOGO_PATH)
                scaled_pixmap = pixmap.scaledToHeight(50, Qt.TransformationMode.SmoothTransformation)
                self.logo_label.setPixmap(scaled_pixmap)
            else:
                self.logo_label.setText("QUANTUM4")
                self.logo_label.setStyleSheet("""
                    QLabel {
                        color: white;
                        font-family: 'Montserrat', 'Segoe UI', Arial;
                        font-size: 18px;
                        font-weight: 700;
                        background-color: transparent;
                    }
                """)
        except Exception as e:
            print(f"Erro ao carregar logo: {e}")
            self.logo_label.setText("QUANTUM4")
    
    def set_title(self, title: str):
        self.title_text = title
        self.title_label.setText(title)
    
    def get_title(self) -> str:
        return self.title_text
    
    def paintEvent(self, event):
        painter = QPainter(self)
        
        painter.fillRect(self.rect(), QColor(QUANTUM_BLUE))
        
        if self.bg_pixmap and not self.bg_pixmap.isNull():
            painter.setOpacity(0.1)
            
            widget_ratio = self.width() / self.height()
            pixmap_ratio = self.bg_pixmap.width() / self.bg_pixmap.height()
            
            if widget_ratio > pixmap_ratio:
                scaled_width = self.width()
                scaled_height = int(self.width() / pixmap_ratio)
            else:
                scaled_height = self.height()
                scaled_width = int(self.height() * pixmap_ratio)
            
            x = (self.width() - scaled_width) // 2
            y = (self.height() - scaled_height) // 2
            
            scaled_pixmap = self.bg_pixmap.scaled(
                scaled_width,
                scaled_height,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            painter.drawPixmap(x, y, scaled_pixmap)
            
            painter.setOpacity(1.0)
        
        painter.end()
        super().paintEvent(event)
