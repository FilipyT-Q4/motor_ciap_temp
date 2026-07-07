from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPalette, QColor
from src.widgets.quantum_combobox import QuantumComboBox
from src.widgets.quantum_button import QuantumButton
from src.config.styles import QUANTUM_BLUE
from src.utils.selection_manager import SelectionManager


class ClickableAvatarLabel(QLabel):
    clicked = Signal()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class QuantumSelectionBar(QFrame):
    client_changed = Signal(str, str)  # (cliente_id, cliente_nome)
    product_changed = Signal(str, str, int)  # (produto_id, produto_nome, produto_ano)
    selection_complete = Signal(dict)  # {cliente_id, cliente_nome, produto_id, produto_nome, produto_ano}
    selection_cleared = Signal()  
    profile_clicked = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._is_locked = False
        self._lock_reason = ""
        self._lock_widget = None
        
        self._clientes = []
        self._produtos = []
        self._cliente_id = None
        self._cliente_nome = None
        self._produto_id = None
        self._produto_nome = None
        self._produto_ano = None
        
        self._pending_cliente_id = None
        self._pending_cliente_nome = None
        self._pending_produto_id = None
        self._pending_produto_nome = None
        self._pending_produto_ano = None
        
        self._controller = None
        
        self._selection_manager = SelectionManager.get_instance()
        
        selection = self._selection_manager.get_selection()
        if selection['cliente_id']:
            self._cliente_id = selection['cliente_id']
            self._cliente_nome = selection['cliente_nome']
            self._produto_id = selection['produto_id']
            self._produto_nome = selection['produto_nome']
            self._produto_ano = selection['produto_ano']
        
        self._setup_ui()
        self.load_clients()
    
    def _get_controller(self):
        if self._controller is None:
            from src.home.Controller.home_controller import HomeController
            self._controller = HomeController()
        return self._controller
    
    def _setup_ui(self):
        self.setFixedHeight(120)
        self.setFrameShape(QFrame.Shape.NoFrame)
        
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(255, 255, 255))
        self.setPalette(palette)
        self.setAutoFillBackground(True)
        
        self.setStyleSheet("""
            QuantumSelectionBar {
                background-color: #ffffff;
                border: none;
                border-bottom: 1px solid #e0e0e0;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(21, 5, 21, 5)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        
        dropdowns_container = QVBoxLayout()
        dropdowns_container.setSpacing(4)
        
        label_selecao = QLabel("Selecione o cliente e produto:")
        label_selecao.setStyleSheet("""
            QLabel {
                color: #333333;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 600;
                background-color: transparent;
                border: none;
            }
        """)
        dropdowns_container.addWidget(label_selecao)
        
        combos_layout = QHBoxLayout()
        combos_layout.setSpacing(10)
        
        self.combo_cliente = QuantumComboBox()
        self.combo_cliente.setMinimumWidth(200)
        self.combo_cliente.setFixedHeight(30)
        self.combo_cliente.currentIndexChanged.connect(self._on_client_changed)
        combos_layout.addWidget(self.combo_cliente)
        
        self.combo_produto = QuantumComboBox()
        self.combo_produto.setMinimumWidth(220)
        self.combo_produto.setFixedHeight(30)
        self.combo_produto.setEnabled(False)
        self.combo_produto.currentIndexChanged.connect(self._on_product_changed)
        combos_layout.addWidget(self.combo_produto)
        
        dropdowns_container.addLayout(combos_layout)
        layout.addLayout(dropdowns_container)
        
        btn_container = QVBoxLayout()
        btn_container.setSpacing(4)
        
        btn_spacer = QLabel("")
        btn_spacer.setFixedHeight(16)
        btn_container.addWidget(btn_spacer)
        
        self.btn_confirmar = QuantumButton.info("Confirmar")
        self.btn_confirmar.setFixedHeight(30)
        self.btn_confirmar.setMinimumWidth(100)
        self.btn_confirmar.setEnabled(False)
        self.btn_confirmar.clicked.connect(self._on_confirm_clicked)
        btn_container.addWidget(self.btn_confirmar)
        
        layout.addLayout(btn_container)
        
        layout.addStretch()
        
        self.lock_widget_container = QWidget()
        self.lock_widget_container.setStyleSheet("background-color: transparent; border: none;")
        self.lock_widget_layout = QHBoxLayout(self.lock_widget_container)
        self.lock_widget_layout.setContentsMargins(0, 0, 0, 0)
        self.lock_widget_layout.setSpacing(0)
        self.lock_widget_container.setVisible(False)
        layout.addWidget(self.lock_widget_container)
        
        from src.utils.session_validator import get_user_initial

        self.icon_label = ClickableAvatarLabel(get_user_initial())
        self.icon_label.setFixedSize(42, 42)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.icon_label.clicked.connect(self.profile_clicked.emit)
        self.icon_label.setStyleSheet(f"""
            QLabel {{
                background-color: {QUANTUM_BLUE};
                color: white;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 15px;
                font-weight: 700;
                border-radius: 21px;
                padding: 4px;
                border: none;
            }}
        """)
        layout.addWidget(self.icon_label)
        
        self._init_combos()
    
    def _init_combos(self):
        self.combo_cliente.clear()
        self.combo_cliente.addItem("Selecione um cliente", None)
        
        self.combo_produto.clear()
        self.combo_produto.addItem("Selecione um cliente primeiro", None)
    
    def load_clients(self):
        from src.utils.session_validator import get_user_from_session
        
        current_cliente_id = self._cliente_id
        current_produto_id = self._produto_id
        
        self.combo_cliente.clear()
        self.combo_cliente.addItem("Selecione um cliente", None)
        
        sucesso, user_id = get_user_from_session()
        if not sucesso:
            return
        
        controller = self._get_controller()
        sucesso, resultado = controller.obter_clientes_usuario(user_id)
        if not sucesso:
            return
        
        self._clientes = resultado
        for cliente in self._clientes:
            self.combo_cliente.addItem(cliente["nome"], cliente["id_cliente"])
        
        if current_cliente_id:
            for i in range(self.combo_cliente.count()):
                if self.combo_cliente.itemData(i) == current_cliente_id:
                    self.combo_cliente.blockSignals(True)
                    self.combo_cliente.setCurrentIndex(i)
                    self.combo_cliente.blockSignals(False)
                    
                    self._pending_cliente_id = current_cliente_id
                    self._pending_cliente_nome = self.combo_cliente.itemText(i)
                    
                    if current_produto_id:
                        self._load_products(current_cliente_id)
                        
                        for j in range(self.combo_produto.count()):
                            if self.combo_produto.itemData(j) == current_produto_id:
                                self.combo_produto.blockSignals(True)
                                self.combo_produto.setCurrentIndex(j)
                                self.combo_produto.blockSignals(False)
                                
                                for produto in self._produtos:
                                    if produto["id_produto"] == current_produto_id:
                                        self._pending_produto_id = current_produto_id
                                        self._pending_produto_nome = produto["nome_produto"]
                                        self._pending_produto_ano = produto["ano_base"]
                                        break
                                break
                    else:
                        self._load_products(current_cliente_id)
                    
                    break
    
    def _on_client_changed(self, index: int):
        if self._is_locked:
            return
        
        if index <= 0:
            self._pending_cliente_id = None
            self._pending_cliente_nome = None
            self._clear_products()
            self._update_confirm_button()
            return
        
        self._pending_cliente_id = self.combo_cliente.itemData(index)
        self._pending_cliente_nome = self.combo_cliente.itemText(index)
        
        self._load_products(self._pending_cliente_id)
        
        self._pending_produto_id = None
        self._pending_produto_nome = None
        self._pending_produto_ano = None
        
        self._update_confirm_button()
    
    def _clear_products(self):
        self.combo_produto.clear()
        self.combo_produto.addItem("Selecione um cliente primeiro", None)
        self.combo_produto.setEnabled(False)
        self._produtos = []
        self._pending_produto_id = None
        self._pending_produto_nome = None
        self._pending_produto_ano = None
    
    def _load_products(self, cliente_id: str):
        self.combo_produto.clear()
        self.combo_produto.addItem("Carregando...", None)
        self.combo_produto.setEnabled(False)
        
        controller = self._get_controller()
        sucesso, resultado = controller.obter_produtos_cliente(cliente_id)
        
        self.combo_produto.clear()
        
        if not sucesso:
            self.combo_produto.addItem("Nenhum produto disponível", None)
            return
        
        self._produtos = resultado
        self.combo_produto.addItem("Selecione um produto", None)
        
        for produto in self._produtos:
            display = f"{produto['nome_produto']} ({produto['ano_base']})"
            self.combo_produto.addItem(display, produto["id_produto"])
        
        self.combo_produto.setEnabled(True)
    
    def _on_product_changed(self, index: int):
        if self._is_locked:
            return
        
        if index <= 0:
            self._pending_produto_id = None
            self._pending_produto_nome = None
            self._pending_produto_ano = None
            self._update_confirm_button()
            return
        
        self._pending_produto_id = self.combo_produto.itemData(index)
        
        for produto in self._produtos:
            if produto["id_produto"] == self._pending_produto_id:
                self._pending_produto_nome = produto["nome_produto"]
                self._pending_produto_ano = produto["ano_base"]
                break
        
        self._update_confirm_button()
    
    def _update_confirm_button(self):
        self.btn_confirmar.setEnabled(self._is_pending_selection_valid())
    
    def _on_confirm_clicked(self):
        if not self._pending_cliente_id or not self._pending_produto_id:
            return
        
        self._cliente_id = self._pending_cliente_id
        self._cliente_nome = self._pending_cliente_nome
        self._produto_id = self._pending_produto_id
        self._produto_nome = self._pending_produto_nome
        self._produto_ano = self._pending_produto_ano
        
        self._selection_manager.set_selection(
            cliente_id=self._cliente_id,
            cliente_nome=self._cliente_nome,
            produto_id=self._produto_id,
            produto_nome=self._produto_nome,
            produto_ano=self._produto_ano
        )
        
        self.client_changed.emit(self._cliente_id, self._cliente_nome)
        self.product_changed.emit(self._produto_id, self._produto_nome, self._produto_ano)
        self.selection_complete.emit(self.get_selection())
        
        self.btn_confirmar.setEnabled(False)
    
    
    def set_locked(self, locked: bool, reason: str = "", widget: Optional[QWidget] = None):
        self._is_locked = locked
        self._lock_reason = reason
        
        self.combo_cliente.setEnabled(not locked)
        self.combo_produto.setEnabled(not locked and self._pending_cliente_id is not None)
        self.btn_confirmar.setEnabled(not locked and self._is_pending_selection_valid())
        
        if locked:
            tooltip = reason if reason else "Seletor bloqueado"
            self.setToolTip(tooltip)
        else:
            self.setToolTip("")
        
        if widget:
            self.set_lock_widget(widget)
        else:
            self.clear_lock_widget()
    
    def _is_pending_selection_valid(self) -> bool:
        has_pending = self._pending_cliente_id is not None and self._pending_produto_id is not None
        is_different = (
            self._pending_cliente_id != self._cliente_id or
            self._pending_produto_id != self._produto_id
        )
        return has_pending and is_different
    
    def set_lock_widget(self, widget: QWidget):
        self.clear_lock_widget()
        self._lock_widget = widget
        self.lock_widget_layout.addWidget(widget)
        self.lock_widget_container.setVisible(True)
    
    def clear_lock_widget(self):
        if self._lock_widget:
            self.lock_widget_layout.removeWidget(self._lock_widget)
            self._lock_widget.deleteLater()
            self._lock_widget = None
        self.lock_widget_container.setVisible(False)
    
    def is_locked(self) -> bool:
        return self._is_locked
    
    def get_selection(self) -> dict:
        return {
            "cliente_id": self._cliente_id,
            "cliente_nome": self._cliente_nome,
            "produto_id": self._produto_id,
            "produto_nome": self._produto_nome,
            "produto_ano": self._produto_ano
        }
    
    def is_selection_complete(self) -> bool:
        return self._cliente_id is not None and self._produto_id is not None
    
    def set_selection(self, cliente_id: str | None = None, produto_id: str | None = None):
        if cliente_id:
            for i in range(self.combo_cliente.count()):
                if self.combo_cliente.itemData(i) == cliente_id:
                    self.combo_cliente.setCurrentIndex(i)
                    break
        
        if produto_id and self._cliente_id:
            for i in range(self.combo_produto.count()):
                if self.combo_produto.itemData(i) == produto_id:
                    self.combo_produto.setCurrentIndex(i)
                    break
    
    def reload_clients(self):
        current_cliente = self._cliente_id
        current_produto = self._produto_id
        self.load_clients()
        
        if current_cliente:
            self.set_selection(current_cliente, current_produto)
    
    def reload_products(self):
        if self._cliente_id:
            current_produto = self._produto_id
            self._load_products(self._cliente_id)
            
            if current_produto:
                for i in range(self.combo_produto.count()):
                    if self.combo_produto.itemData(i) == current_produto:
                        self.combo_produto.setCurrentIndex(i)
                        break
    
    def set_icon_text(self, text: str):
        self.icon_label.setText(text)
