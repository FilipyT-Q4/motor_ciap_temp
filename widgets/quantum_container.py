import os
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QScrollArea
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QPainter
from src.config.styles import QUANTUM_BLUE
from src.config.paths import BG_PATH, QUANTUM4_LOGO_PATH


class QuantumContainer(QWidget):    
    def __init__(self, title=None, enable_scroll=True, parent=None):
        super().__init__(parent)
        self.title_text = title
        self.enable_scroll = enable_scroll
        self.bg_pixmap = None
        self._load_background()
        self._setup_ui()
    
    def _load_background(self):
        try:            
            if os.path.exists(BG_PATH):
                self.bg_pixmap = QPixmap(BG_PATH)
        except Exception as e:
            print(f"Erro ao carregar BG.png: {e}")
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: transparent;")
        self.header_layout = QHBoxLayout(header_widget)
        self.header_layout.setContentsMargins(51, 20, 51, 15)
        self.header_layout.setSpacing(0)
        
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
        self.header_layout.addWidget(self.title_label)
        
        self.header_layout.addStretch()
        
        self.logo_label = QLabel()
        self._load_logo()
        self.logo_label.setStyleSheet("background-color: transparent;")
        self.header_layout.addWidget(self.logo_label)
        
        main_layout.addWidget(header_widget)
        
        line = QFrame()
        line.setFrameShape(QFrame.HLine) # type: ignore
        line.setFrameShadow(QFrame.Plain) # type: ignore
        line.setFixedHeight(3)
        line.setStyleSheet("""
            QFrame {
                background-color: white;
                border: none;
                margin-left: 51px;
                margin-right: 51px;
            }
        """)
        main_layout.addWidget(line)
        
        if self.enable_scroll:
            self.scroll_area = QScrollArea()
            self.scroll_area.setWidgetResizable(True)
            self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.scroll_area.setStyleSheet("""
                QScrollArea {
                    background-color: transparent;
                    border: none;
                }
                QScrollBar:vertical {
                    background-color: rgba(255, 255, 255, 0.1);
                    width: 10px;
                    border-radius: 5px;
                }
                QScrollBar::handle:vertical {
                    background-color: rgba(255, 255, 255, 0.3);
                    border-radius: 5px;
                    min-height: 20px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: rgba(255, 255, 255, 0.5);
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    height: 0px;
                }
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                    background: none;
                }
            """)
            
            self.content_widget = QWidget()
            self.content_widget.setStyleSheet("background-color: transparent;")
            self.content_layout = QVBoxLayout(self.content_widget)
            self.content_layout.setContentsMargins(51, 30, 51, 30)
            self.content_layout.setSpacing(20)
            
            self.scroll_area.setWidget(self.content_widget)
            main_layout.addWidget(self.scroll_area, 1)
        else:
            self.content_widget = QWidget()
            self.content_widget.setStyleSheet("background-color: transparent;")
            self.content_layout = QVBoxLayout(self.content_widget)
            self.content_layout.setContentsMargins(51, 30, 51, 30)
            self.content_layout.setSpacing(20)
            main_layout.addWidget(self.content_widget, 1)
        
        self.setStyleSheet(f"background-color: {QUANTUM_BLUE};")
    
    def _load_logo(self):
        try:
            if os.path.exists(QUANTUM4_LOGO_PATH):
                pixmap = QPixmap(QUANTUM4_LOGO_PATH)
                scaled_pixmap = pixmap.scaledToHeight(50, Qt.SmoothTransformation) # type: ignore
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
    
    def paintEvent(self, event):
        painter = QPainter(self)
        
        from PySide6.QtGui import QColor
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
                Qt.KeepAspectRatioByExpanding, # type: ignore
                Qt.SmoothTransformation # type: ignore
            )
            painter.drawPixmap(x, y, scaled_pixmap)
            
            painter.setOpacity(1.0)
        
        painter.end()
        super().paintEvent(event)
    
    def set_title(self, title):
        self.title_text = title
        self.title_label.setText(title)
    
    def add_content_widget(self, widget):
        self.content_layout.addWidget(widget)
    
    def add_content_layout(self, layout):
        self.content_layout.addLayout(layout)
    
    def clear_content(self):
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater() # type: ignore
