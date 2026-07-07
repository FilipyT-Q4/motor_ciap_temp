from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel
from PySide6.QtCore import Signal, Qt

from src.widgets.quantum_button import QuantumButton


class QuantumPageHeader(QWidget):
    
    voltar_clicked = Signal()
    
    def __init__(
        self, 
        titulo: str, 
        mostrar_voltar: bool = True,
        widget_actions: QWidget | None = None,
        parent=None
    ):
        super().__init__(parent)
        self._botoes_acao: list[QuantumButton] = []
        self._widget_actions = widget_actions
        self._setup_ui(titulo, mostrar_voltar)
    
    def _setup_ui(self, titulo: str, mostrar_voltar: bool):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        left_layout = QVBoxLayout()
        left_layout.setSpacing(5)
        
        if mostrar_voltar:
            self.btn_voltar = QuantumButton.link("← Voltar")
            self.btn_voltar.clicked.connect(self.voltar_clicked.emit)
            left_layout.addWidget(self.btn_voltar, alignment=Qt.AlignmentFlag.AlignLeft)
        
        self.titulo_label = QLabel(titulo)
        self.titulo_label.setStyleSheet("""
            QLabel {
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 20px;
                font-weight: bold;
                color: black;
            }
        """)
        left_layout.addWidget(self.titulo_label)
        
        layout.addLayout(left_layout)
        layout.addStretch()
        
        if self._widget_actions:
            layout.addWidget(self._widget_actions, 0, Qt.AlignmentFlag.AlignRight)
        else:
            self.botoes_layout = QHBoxLayout()
            self.botoes_layout.setSpacing(10)
            layout.addLayout(self.botoes_layout)
    
    def adicionar_botao(self, texto: str, button_type: str = "info") -> QuantumButton:
        if self._widget_actions:
            raise ValueError("Não é possível adicionar botões quando um widget customizado foi fornecido")
        btn = QuantumButton(texto, button_type=button_type, disable_min_size=True)
        self.botoes_layout.addWidget(btn)
        self._botoes_acao.append(btn)
        return btn
    
    def set_titulo(self, titulo: str):
        self.titulo_label.setText(titulo)
    
    def set_loading(self, loading: bool):
        if hasattr(self, 'btn_voltar'):
            self.btn_voltar.setEnabled(not loading)
        for btn in self._botoes_acao:
            btn.setEnabled(not loading)
