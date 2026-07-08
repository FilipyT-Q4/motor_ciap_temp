from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QStyle
from PySide6.QtCore import Qt
from typing import Optional
from src.config.styles import QUANTUM_BLUE


class QuantumMessageBox(QDialog):
    QUESTION = "question"
    INFORMATION = "information"
    WARNING = "warning"
    ERROR = "error"
    
    YES = 1
    NO = 0
    OK = 1
    CANCEL = 0
    
    def __init__(self, parent=None, title: str = "", message: str = "", 
                 message_type: str = INFORMATION, buttons: Optional[list] = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(400)
        
        self.result_value = self.CANCEL
        
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {QUANTUM_BLUE};
                border-radius: 10px;
            }}
            QLabel {{
                color: white;
                font-size: 14px;
                font-family: 'Segoe UI', Arial;
                background: transparent;
            }}
            QLabel#iconLabel {{
                background: transparent;
                padding: 5px;
            }}
            QPushButton {{
                background-color: rgba(255, 255, 255, 0.2);
                color: white;
                border: 2px solid white;
                border-radius: 5px;
                padding: 8px 20px;
                font-weight: bold;
                font-size: 13px;
                min-width: 80px;
            }}
            QPushButton:hover {{
                background-color: rgba(255, 255, 255, 0.3);
            }}
            QPushButton:pressed {{
                background-color: rgba(255, 255, 255, 0.4);
            }}
            QPushButton#primaryButton {{
                background-color: #4CAF50;
                border: 2px solid #4CAF50;
            }}
            QPushButton#primaryButton:hover {{
                background-color: #45a049;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        content_layout = QHBoxLayout()
        content_layout.setSpacing(15)
        
        icon_pixmap = self._get_standard_icon(message_type)
        if icon_pixmap:
            lbl_icon = QLabel()
            lbl_icon.setObjectName("iconLabel")
            lbl_icon.setPixmap(icon_pixmap)
            lbl_icon.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
            content_layout.addWidget(lbl_icon)
        
        lbl_message = QLabel(message)
        lbl_message.setWordWrap(True)
        lbl_message.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        lbl_message.setStyleSheet("font-size: 14px; background: transparent;")
        content_layout.addWidget(lbl_message, 1)
        
        layout.addLayout(content_layout)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        if buttons is None:
            if message_type == self.QUESTION:
                buttons = ["Sim", "Não"]
            else:
                buttons = ["OK"]
        
        for i, btn_text in enumerate(buttons):
            btn = QPushButton(btn_text)
            
            if len(buttons) > 1 and i == 0:
                btn.setObjectName("primaryButton")
                btn.clicked.connect(lambda checked=False, val=self.YES: self._on_button_click(val))
            else:
                btn.clicked.connect(lambda checked=False, val=self.YES if i == 0 else self.NO: self._on_button_click(val))
            
            buttons_layout.addWidget(btn)
        
        layout.addLayout(buttons_layout)
    
    def _get_standard_icon(self, message_type: str):
        style = self.style()
        icon_map = {
            self.ERROR: QStyle.StandardPixmap.SP_MessageBoxCritical,
            self.WARNING: QStyle.StandardPixmap.SP_MessageBoxWarning,
            self.INFORMATION: QStyle.StandardPixmap.SP_MessageBoxInformation,
            self.QUESTION: QStyle.StandardPixmap.SP_MessageBoxQuestion
        }
        
        standard_pixmap = icon_map.get(message_type)
        if standard_pixmap:
            icon = style.standardIcon(standard_pixmap)
            return icon.pixmap(48, 48)
        return None
    
    def _on_button_click(self, value: int):
        self.result_value = value
        self.accept()
    
    @staticmethod
    def question(parent, title: str, message: str) -> int:
        dialog = QuantumMessageBox(
            parent=parent,
            title=title,
            message=message,
            message_type=QuantumMessageBox.QUESTION,
            buttons=["Sim", "Não"]
        )
        dialog.exec()
        return dialog.result_value
    
    @staticmethod
    def information(parent, title: str, message: str) -> int:
        dialog = QuantumMessageBox(
            parent=parent,
            title=title,
            message=message,
            message_type=QuantumMessageBox.INFORMATION,
            buttons=["OK"]
        )
        dialog.exec()
        return dialog.result_value
    
    @staticmethod
    def warning(parent, title: str, message: str) -> int:
        dialog = QuantumMessageBox(
            parent=parent,
            title=title,
            message=message,
            message_type=QuantumMessageBox.WARNING,
            buttons=["OK"]
        )
        dialog.exec()
        return dialog.result_value
    
    @staticmethod
    def error(parent, title: str, message: str) -> int:
        dialog = QuantumMessageBox(
            parent=parent,
            title=title,
            message=message,
            message_type=QuantumMessageBox.ERROR,
            buttons=["OK"]
        )
        dialog.exec()
        return dialog.result_value
