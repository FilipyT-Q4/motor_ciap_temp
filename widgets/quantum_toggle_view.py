from PySide6.QtWidgets import QWidget, QHBoxLayout, QSizePolicy
from PySide6.QtCore import Signal

from src.widgets.quantum_button import QuantumButton


class QuantumToggleView(QWidget):    
    view_changed = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._botoes: dict[str, QuantumButton] = {}
        self._view_atual: str = ""
        self._setup_ui()
    
    def _setup_ui(self):
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(10)
        
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    
    def adicionar_opcao(self, id: str, texto: str, selecionado: bool = False):
        if selecionado:
            btn = QuantumButton.info(texto, disable_min_size=True)
        else:
            btn = QuantumButton.infoSecondary(texto, disable_min_size=True)
        
        btn.setCheckable(True)
        btn.setChecked(selecionado)
        btn.clicked.connect(lambda: self._on_toggle_clicked(id))
        
        self._layout.addWidget(btn)
        self._botoes[id] = btn
        
        if selecionado:
            self._view_atual = id
        
        return btn
    
    def _on_toggle_clicked(self, id: str):
        if id == self._view_atual:
            self._botoes[id].setChecked(True)
            return
        
        self._view_atual = id
        
        for btn_id, btn in self._botoes.items():
            is_selected = btn_id == id
            btn.setChecked(is_selected)
            self._atualizar_estilo_botao(btn_id, is_selected)
        
        self.view_changed.emit(id)
    
    def _atualizar_estilo_botao(self, btn_id: str, ativo: bool):
        btn = self._botoes[btn_id]
        texto = btn.text()
        
        self._layout.removeWidget(btn)
        btn.deleteLater()
        
        if ativo:
            novo_btn = QuantumButton.info(texto, disable_min_size=True)
        else:
            novo_btn = QuantumButton.infoSecondary(texto, disable_min_size=True)
        
        novo_btn.setCheckable(True)
        novo_btn.setChecked(ativo)
        novo_btn.clicked.connect(lambda: self._on_toggle_clicked(btn_id))
        
        posicao = list(self._botoes.keys()).index(btn_id)
        self._layout.insertWidget(posicao, novo_btn)
        self._botoes[btn_id] = novo_btn
    
    def set_view(self, id: str):
        if id in self._botoes:
            self._on_toggle_clicked(id)
    
    def set_modo(self, modo: str):
        if not self._botoes:
            self.adicionar_opcao("validos", "Ver Válidos", modo == "validos")
            self.adicionar_opcao("invalidos", "Ver Com Erros", modo == "invalidos")
        else:
            self.set_view(modo)
    
    def get_view_atual(self) -> str:
        return self._view_atual
    
    def set_enabled(self, enabled: bool):
        for btn in self._botoes.values():
            btn.setEnabled(enabled)


__all__ = ['QuantumToggleView']
