from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt
from src.config.styles import QUANTUM_BLUE


class QuantumProgressDialog(QDialog):    
    def __init__(
        self, 
        parent=None, 
        titulo: str = "Processando...", 
        mensagem: str = "Aguarde...",
        total: int = 100
    ):
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.setModal(True)
        self.setMinimumWidth(450)
        self.setMinimumHeight(150)
        
        self.setWindowFlags(
            Qt.WindowType.Dialog | 
            Qt.WindowType.CustomizeWindowHint | 
            Qt.WindowType.WindowTitleHint
        )
        
        self._total = total
        self._current = 0
        
        self._setup_ui(mensagem)
    
    def _setup_ui(self, mensagem: str):
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {QUANTUM_BLUE};
                border-radius: 10px;
            }}
            QLabel {{
                color: white;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background: transparent;
            }}
            QLabel#titleLabel {{
                font-size: 16px;
                font-weight: bold;
            }}
            QLabel#messageLabel {{
                font-size: 14px;
            }}
            QLabel#infoLabel {{
                font-size: 12px;
                color: rgba(255, 255, 255, 0.8);
            }}
            QProgressBar {{
                border: 2px solid rgba(255, 255, 255, 0.3);
                border-radius: 8px;
                background-color: rgba(255, 255, 255, 0.1);
                text-align: center;
                font-family: 'Montserrat';
                font-size: 12px;
                font-weight: bold;
                color: white;
                height: 30px;
            }}
            QProgressBar::chunk {{
                background-color: #4CAF50;
                border-radius: 6px;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(25, 25, 25, 25)
        
        self.message_label = QLabel(mensagem)
        self.message_label.setObjectName("messageLabel")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(self._total)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%v de %m (%p%)")
        layout.addWidget(self.progress_bar)
        
        self.info_label = QLabel("Esta operação não pode ser cancelada.")
        self.info_label.setObjectName("infoLabel")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)
    
    def update_progress(self, current: int, total: int | None = None):
        if total is not None and total != self._total:
            self._total = total
            self.progress_bar.setMaximum(total)
        
        self._current = current
        self.progress_bar.setValue(current)
    
    def set_message(self, mensagem: str):
        self.message_label.setText(mensagem)
    
    def set_info(self, info: str):
        self.info_label.setText(info)
    
    def finish(self):
        self.progress_bar.setValue(self._total)
        self.accept()


__all__ = ['QuantumProgressDialog']
