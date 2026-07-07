from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QLabel, QApplication
from PySide6.QtCore import Qt, Signal, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QPen
from src.widgets.quantum_sidebar_menu import QuantumSidebarMenu
from src.widgets.quantum_selection_bar import QuantumSelectionBar
from src.config.menu_config import get_sidebar_menu_items, is_menu_item_available
from src.utils.session_validator import get_user_atuacao
from src.config.styles import QUANTUM_BLUE


class ContentSpinnerWidget(QWidget):    
    def __init__(self, parent=None, size: int = 40, line_width: int = 4):
        super().__init__(parent)
        self._angle = 0
        self._size = size
        self._line_width = line_width
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    
    def set_angle(self, angle: int):
        self._angle = angle
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        margin = self._line_width / 2
        rect = QRectF(margin, margin, self._size - self._line_width, self._size - self._line_width)
        
        pen_bg = QPen(QColor("#e0e0e0"), self._line_width)
        pen_bg.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_bg)
        painter.drawEllipse(rect)
        
        pen_fg = QPen(QColor(QUANTUM_BLUE), self._line_width)
        pen_fg.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen_fg)
        
        start_angle = (90 - self._angle) * 16
        span_angle = 90 * 16
        painter.drawArc(rect, start_angle, span_angle)


class QuantumMenuContainer(QWidget):
    
    menu_item_changed = Signal(str)
    menu_subitem_changed = Signal(str, str)  # (parent_id, subitem_id)
    
    client_changed = Signal(str, str)  # (cliente_id, cliente_nome)
    product_changed = Signal(str, str, int)  # (produto_id, produto_nome, produto_ano)
    selection_complete = Signal(dict)  # Seleção completa
    selection_cleared = Signal()  # Seleção limpa
    
    page_ready = Signal()  # Emitido quando a página terminou de carregar
    
    def __init__(self, title="Sistema Quantum", active_menu_item="home", enable_scroll=True, parent=None):
        super().__init__(parent)
        
        self.title_text = title
        self.active_menu_item = active_menu_item
        self.enable_scroll = enable_scroll
        self.submenu_widget = None
        
        self._loading_start_time = None
        self._min_loading_duration = 200  # ms - delay mínimo para evitar flash
        self._is_content_loading = False
        self._loading_spinner_angle = 0
        
        self._setup_ui()
        
        self._setup_content_loading_overlay()
        
        if self.menu:
            self.menu.set_active_item(active_menu_item)
        
        self.selection_complete.connect(self._on_selection_state_changed)
        self.selection_cleared.connect(self._on_selection_state_changed)
        
        QTimer.singleShot(100, self._update_sidebar_state)
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        content_h_layout = QHBoxLayout()
        content_h_layout.setContentsMargins(0, 0, 0, 0)
        content_h_layout.setSpacing(0)
        
        self.menu = QuantumSidebarMenu()
        self.menu.item_clicked.connect(self._on_menu_item_clicked)
        self.menu.subitem_clicked.connect(self._on_menu_subitem_clicked)
        
        atuacao = get_user_atuacao()
        menu_items = get_sidebar_menu_items(atuacao)
        for item_config in menu_items:
            self.menu.add_item(
                item_id=item_config["id"],
                text=item_config["text"],
                icon_path=item_config["icon"],
                subitens=item_config["subitems"],
                is_active=(item_config["id"] == self.active_menu_item)
            )
        
        content_h_layout.addWidget(self.menu)
        
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        
        self.selection_bar = QuantumSelectionBar()
        self.selection_bar.client_changed.connect(self.client_changed.emit)
        self.selection_bar.product_changed.connect(self.product_changed.emit)
        self.selection_bar.selection_complete.connect(self.selection_complete.emit)
        self.selection_bar.selection_cleared.connect(self.selection_cleared.emit)
        self.selection_bar.profile_clicked.connect(self._on_profile_clicked)
        right_layout.addWidget(self.selection_bar)
        
        self.submenu_container = QWidget()
        self.submenu_container_layout = QVBoxLayout(self.submenu_container)
        self.submenu_container_layout.setContentsMargins(0, 0, 0, 0)
        self.submenu_container_layout.setSpacing(0)
        self.submenu_container.setVisible(False) 
        right_layout.addWidget(self.submenu_container)
                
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
            right_layout.addWidget(self.scroll_area, 1)
        else:
            self.content_widget = QWidget()
            self.content_widget.setStyleSheet("background-color: white;")
            self.content_layout = QVBoxLayout(self.content_widget)
            self.content_layout.setContentsMargins(30, 30, 30, 30)
            self.content_layout.setSpacing(20)
            right_layout.addWidget(self.content_widget, 1)
        
        content_h_layout.addWidget(right_container, 1)
        
        main_layout.addLayout(content_h_layout, 1)
    
    def _on_menu_item_clicked(self, item_id: str):
        self.active_menu_item = item_id
        if self.selection_bar:
            self.selection_bar.load_clients()
        self.menu_item_changed.emit(item_id)
    
    def _on_menu_subitem_clicked(self, parent_id: str, subitem_id: str):
        self.active_menu_item = parent_id
        if self.selection_bar:
            self.selection_bar.load_clients()
        self.menu_subitem_changed.emit(parent_id, subitem_id)
    
    def set_title(self, title: str):
        self.title_text = title
    
    def set_active_menu_item(self, item_id: str, subitem_id: str | None = None):
        self.active_menu_item = item_id
        if self.menu:
            if subitem_id:
                self.menu.set_active_subitem(item_id, subitem_id)
            else:
                self.menu.set_active_item(item_id)
    
    def get_active_menu_item(self) -> str:
        return self.active_menu_item
    
    def add_content_widget(self, widget):
        self.content_layout.addWidget(widget)
    
    def add_content_layout(self, layout):
        self.content_layout.addLayout(layout)
    
    def clear_content(self, delete_widgets=True):
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                widget = item.widget()
                if widget:
                    widget.setParent(None)  # Remove do layout
                    if delete_widgets:
                        widget.deleteLater()
    
    def set_content_widget(self, widget, delete_old=True):
        self.clear_content(delete_widgets=delete_old)
        self.add_content_widget(widget)
    
    def add_submenu_widget(self, submenu_widget):
        if self.submenu_widget:
            self.submenu_container_layout.removeWidget(self.submenu_widget)
            self.submenu_widget.deleteLater()
        
        self.submenu_widget = submenu_widget
        self.submenu_container_layout.addWidget(submenu_widget)
        self.submenu_container.setVisible(True)
    
    def remove_submenu(self):
        if self.submenu_widget:
            self.submenu_container_layout.removeWidget(self.submenu_widget)
            self.submenu_widget.deleteLater()
            self.submenu_widget = None
            self.submenu_container.setVisible(False)
        
    def get_selection_bar(self):
        return self.selection_bar
    
    def get_client_selector(self):
        return self.selection_bar
    
    def get_selection(self) -> dict:
        if self.selection_bar:
            return self.selection_bar.get_selection()
        return {}
    
    def is_selection_complete(self) -> bool:
        if self.selection_bar:
            return self.selection_bar.is_selection_complete()
        return False
    
    def set_selector_locked(self, locked: bool, reason: str = "", widget=None):
        if self.selection_bar:
            self.selection_bar.set_locked(locked, reason, widget)
    
    def load_clients(self):
        if self.selection_bar:
            self.selection_bar.load_clients()
    
    def set_menu_items_enabled(self, enabled: bool, exclude_items: list = None):  # type: ignore
        exclude_items = exclude_items or []
        for item_id, item in self.menu.menu_items.items():
            if item_id not in exclude_items:
                item.set_enabled(enabled)
    
    
    def _setup_content_loading_overlay(self):
        parent_widget = self.scroll_area if self.enable_scroll else self.content_widget
        
        self._content_loading_overlay = QWidget(parent_widget)
        self._content_loading_overlay.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.95);
            }
        """)
        
        overlay_layout = QVBoxLayout(self._content_loading_overlay)
        overlay_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        content = QWidget()
        content.setStyleSheet("background-color: transparent;")
        content_layout = QVBoxLayout(content)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.setSpacing(15)
        
        self._loading_spinner = ContentSpinnerWidget(size=40, line_width=4)
        content_layout.addWidget(self._loading_spinner, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self._loading_text_label = QLabel("Carregando...")
        self._loading_text_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 16px;
                font-weight: bold;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background-color: transparent;
            }
        """)
        self._loading_text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.addWidget(self._loading_text_label)
        
        overlay_layout.addWidget(content)
        
        self._loading_spinner_timer = QTimer(self)
        self._loading_spinner_timer.timeout.connect(self._rotate_loading_spinner)
        
        self._content_loading_overlay.hide()
    
    def _rotate_loading_spinner(self):
        self._loading_spinner_angle = (self._loading_spinner_angle + 15) % 360
        if hasattr(self, '_loading_spinner') and self._loading_spinner:
            self._loading_spinner.set_angle(self._loading_spinner_angle)
            self._loading_spinner.repaint()
            QApplication.processEvents()
    
    def show_content_loading(self, text: str = "Carregando..."):
        import time
        
        if not hasattr(self, '_content_loading_overlay') or self._content_loading_overlay is None:
            self._setup_content_loading_overlay()
        
        self._loading_start_time = time.time() * 1000  # Converter para ms
        self._is_content_loading = True
        
        if hasattr(self, '_loading_text_label') and self._loading_text_label:
            self._loading_text_label.setText(text)
        
        parent_widget = self.scroll_area if self.enable_scroll else self.content_widget
        self._content_loading_overlay.setGeometry(parent_widget.rect())
        self._content_loading_overlay.raise_()
        self._content_loading_overlay.show()
        
        if hasattr(self, '_loading_spinner_timer') and self._loading_spinner_timer:
            if not self._loading_spinner_timer.isActive():
                self._loading_spinner_angle = 0
                self._loading_spinner_timer.start(16)  # ~60fps
        
        QApplication.processEvents()
        self._content_loading_overlay.repaint()
        if hasattr(self, '_loading_spinner') and self._loading_spinner:
            self._loading_spinner.repaint()
        QApplication.processEvents()
    
    def hide_content_loading(self):
        import time
        
        if not hasattr(self, '_content_loading_overlay'):
            return
        
        if self._loading_start_time is None:
            self._do_hide_content_loading()
            return
        
        elapsed = (time.time() * 1000) - self._loading_start_time
        
        if elapsed >= self._min_loading_duration:
            self._do_hide_content_loading()
        else:
            remaining = int(self._min_loading_duration - elapsed)
            QTimer.singleShot(remaining, self._do_hide_content_loading)
    
    def _do_hide_content_loading(self):
        self._is_content_loading = False
        
        if hasattr(self, '_loading_spinner_timer') and self._loading_spinner_timer:
            self._loading_spinner_timer.stop()
        
        if hasattr(self, '_content_loading_overlay') and self._content_loading_overlay:
            self._content_loading_overlay.hide()
        
        self._loading_start_time = None
    
    def set_content_widget_with_loading(self, widget, delete_old=True):
        self.show_content_loading()
        QTimer.singleShot(50, lambda: self._do_set_content_widget(widget, delete_old))
    
    def _do_set_content_widget(self, widget, delete_old):
        self.set_content_widget(widget, delete_old)
        self.hide_content_loading()
    
    def is_content_loading(self) -> bool:
        return self._is_content_loading
    
    def _on_selection_state_changed(self, *args):
        self._update_sidebar_state()
    
    def _update_sidebar_state(self):
        has_selection = self.is_selection_complete()
        atuacao = get_user_atuacao()
        
        always_enabled_items = ['home', 'admin']
        
        for item_id, item in self.menu.menu_items.items():
            if not is_menu_item_available(item_id, atuacao):
                item.set_enabled(False)
                continue
            
            if item_id in always_enabled_items:
                item.set_enabled(True)
            else:
                item.set_enabled(has_selection)

    def _on_profile_clicked(self):
        try:
            from src.microsoft.View.microsoft_integrations_modal import (
                MicrosoftIntegrationsModal,
            )

            modal = MicrosoftIntegrationsModal(self)
            modal.exec()
        except Exception as e:
            from src.widgets.quantum_message_box import QuantumMessageBox

            QuantumMessageBox.error(
                self,
                "Configurações",
                f"Nao foi possivel abrir o modal de configuracoes: {str(e)}",
            )
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, '_content_loading_overlay') and self._is_content_loading:
            parent_widget = self.scroll_area if self.enable_scroll else self.content_widget
            self._content_loading_overlay.setGeometry(parent_widget.rect())
    
    def emit_page_ready(self):
        if self.menu:
            self.menu.set_navigation_locked(False)
        self.page_ready.emit()

