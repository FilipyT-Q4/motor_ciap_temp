import os
from PySide6.QtWidgets import QWidget, QVBoxLayout, QFrame, QScrollArea
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from src.config.paths import BG_PATH
from src.widgets.quantum_header import QuantumHeader


class QuantumAppContainer(QWidget):
    
    def __init__(self, title="Sistema Quantum", enable_scroll=True, parent=None):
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
        
        self.header_container = QuantumHeader(
            title=self.title_text,
            bg_pixmap=self.bg_pixmap,
            parent=self
        )
        main_layout.addWidget(self.header_container)
        
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Plain)
        line.setFixedHeight(3)
        line.setStyleSheet("""
            QFrame {
                background-color: white;
                border: none;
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
                    background-color: white;
                    border: none;
                }
                QScrollBar:vertical {
                    background-color: #f0f0f0;
                    width: 10px;
                    border-radius: 5px;
                }
                QScrollBar::handle:vertical {
                    background-color: #cccccc;
                    border-radius: 5px;
                    min-height: 20px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: #999999;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    height: 0px;
                }
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                    background: none;
                }
            """)
            
            self.content_widget = QWidget()
            self.content_widget.setStyleSheet("background-color: white;")
            self.content_layout = QVBoxLayout(self.content_widget)
            self.content_layout.setContentsMargins(30, 30, 30, 30)
            self.content_layout.setSpacing(20)
            
            self.scroll_area.setWidget(self.content_widget)
            main_layout.addWidget(self.scroll_area, 1)
        else:
            self.content_widget = QWidget()
            self.content_widget.setStyleSheet("background-color: white;")
            self.content_layout = QVBoxLayout(self.content_widget)
            self.content_layout.setContentsMargins(30, 30, 30, 30)
            self.content_layout.setSpacing(20)
            main_layout.addWidget(self.content_widget, 1)
    
    def set_title(self, title):
        self.title_text = title
        self.header_container.set_title(title)
    
    def add_content_widget(self, widget):
        self.content_layout.addWidget(widget)
    
    def add_content_layout(self, layout):
        self.content_layout.addLayout(layout)
    
    def clear_content(self):
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                widget = item.widget()
                if widget:
                    widget.deleteLater()
