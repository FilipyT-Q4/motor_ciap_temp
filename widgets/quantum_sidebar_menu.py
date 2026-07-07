import os
from typing import Optional
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPainter, QColor, QPixmap
from src.config.styles import QUANTUM_MENU
from src.config.paths import QUANTUM4_LOGO_PATH, BG_PATH
from src.widgets.quantum_sidebar_item import QuantumSidebarItem
from src.widgets.quantum_button import QuantumButton


class QuantumSidebarMenu(QWidget):
    item_clicked = Signal(str)  # item_id
    subitem_clicked = Signal(str, str)  # (parent_id, subitem_id)
    collapsed_changed = Signal(bool)

    EXPANDED_WIDTH = 250
    COLLAPSED_WIDTH = 60
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.menu_items = {}
        self.active_item_id = None
        self.active_subitem_id = None
        self._is_collapsed = False
        
        self.setFixedWidth(self.EXPANDED_WIDTH)
        self.setAutoFillBackground(False)
        self._load_background()
        self._setup_ui()
    
    def _load_background(self):
        self.bg_pixmap = None
        try:
            if os.path.exists(BG_PATH):
                self.bg_pixmap = QPixmap(str(BG_PATH))
        except Exception as e:
            print(f"Erro ao carregar imagem de fundo: {e}")
    
    def _setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        self.logo_container = QWidget()
        self.logo_container.setStyleSheet("background-color: transparent;")
        logo_layout = QVBoxLayout(self.logo_container)
        logo_layout.setContentsMargins(10, 20, 10, 20)
        logo_layout.setSpacing(0)
        
        self.logo_label = QLabel()
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._load_logo()
        logo_layout.addWidget(self.logo_label)
        
        self.main_layout.addWidget(self.logo_container)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                width: 0px;
                background: transparent;
            }
            QScrollBar::handle:vertical {
                background: transparent;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background-color: transparent;")
        self.menu_layout = QVBoxLayout(scroll_content)
        self.menu_layout.setContentsMargins(10, 0, 10, 20)
        self.menu_layout.setSpacing(8)
        self.menu_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.scroll_area.setWidget(scroll_content)
        self.main_layout.addWidget(self.scroll_area, 1)

        self.bottom_action_container = QWidget()
        self.bottom_action_container.setStyleSheet("background: transparent;")
        bottom_layout = QHBoxLayout(self.bottom_action_container)
        bottom_layout.setContentsMargins(10, 0, 10, 14)
        bottom_layout.setSpacing(0)

        self.btn_toggle_expanded = QuantumButton.infoSecondary(
            "Recolher menu",
            self.bottom_action_container,
            padding="8px 10px",
            font_size="12px",
            disable_min_size=True,
        )
        self.btn_toggle_expanded.setFixedHeight(36)
        self.btn_toggle_expanded.set_qtawesome_icon(
            "fa5s.angle-double-left",
            color="#1F2C4C",
            icon_size=13,
        )
        self.btn_toggle_expanded.clicked.connect(self.toggle_sidebar)
        self.btn_toggle_expanded.set_custom_tooltip("Recolher sidebar", position="top")
        bottom_layout.addWidget(self.btn_toggle_expanded)

        self.btn_toggle_collapsed = QuantumButton.icon_only_info(
            self.bottom_action_container,
            icon_name="fa5s.angle-double-right",
            icon_color="#FFFFFF",
            icon_size=14,
            button_size=36,
            shape="rounded_square",
        )
        self.btn_toggle_collapsed.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 8px;
                padding: 0px;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.14);
            }
            QPushButton:pressed {
                background: rgba(255, 255, 255, 0.22);
            }
            """
        )
        self.btn_toggle_collapsed.clicked.connect(self.toggle_sidebar)
        self.btn_toggle_collapsed.set_custom_tooltip("Expandir sidebar", position="right")
        self.btn_toggle_collapsed.setVisible(False)
        bottom_layout.addWidget(self.btn_toggle_collapsed, 0, Qt.AlignmentFlag.AlignHCenter)

        self.main_layout.addWidget(self.bottom_action_container, 0, Qt.AlignmentFlag.AlignBottom)
    
    def add_item(self, item_id: str, text: str, icon_path: str | None = None, 
                 subitens: Optional[list[tuple[str, str]]] = None, is_active: bool = False):
        item = QuantumSidebarItem(item_id, text, icon_path, subitens, is_active)
        item.clicked.connect(self._on_item_clicked)
        item.subitem_clicked.connect(self._on_subitem_clicked)
        
        self.menu_layout.addWidget(item)
        self.menu_items[item_id] = item
        
        if is_active:
            self.set_active_item(item_id)
    
    def _on_item_clicked(self, item_id: str):
        self.set_active_item(item_id)
        self.item_clicked.emit(item_id)
    
    def _on_subitem_clicked(self, parent_id: str, subitem_id: str):
        self.set_active_subitem(parent_id, subitem_id)
        self.subitem_clicked.emit(parent_id, subitem_id)
    
    def set_active_item(self, item_id: str):
        previous_expanded_state = {}
        for id_, item in self.menu_items.items():
            previous_expanded_state[id_] = item._is_expanded
            item.set_active(False)
            item.clear_active_subitems()
        
        if item_id in self.menu_items:
            self.menu_items[item_id].set_active(True)
            if item_id in previous_expanded_state and previous_expanded_state[item_id]:
                self.menu_items[item_id].set_expanded(True)
            self.active_item_id = item_id
            self.active_subitem_id = None
    
    def set_active_subitem(self, parent_id: str, subitem_id: str):
        from PySide6.QtCore import QTimer
        
        changing_parent = self.active_item_id != parent_id
        
        if changing_parent:
            for id_, item in self.menu_items.items():
                if id_ != parent_id and item._is_expanded:
                    item.set_active(False)
                    item.clear_active_subitems()
                    item.set_expanded(False)
            
            def expand_new_item():
                if parent_id in self.menu_items:
                    self.menu_items[parent_id].set_active_subitem(subitem_id)
                    if not self.menu_items[parent_id]._is_expanded:
                        self.menu_items[parent_id].set_expanded(True)
                    self.active_item_id = parent_id
                    self.active_subitem_id = subitem_id
            
            QTimer.singleShot(2000, expand_new_item)
        else:
            if parent_id in self.menu_items:
                self.menu_items[parent_id].set_active_subitem(subitem_id)
                if not self.menu_items[parent_id]._is_expanded:
                    self.menu_items[parent_id].set_expanded(True)
                self.active_item_id = parent_id
                self.active_subitem_id = subitem_id
    
    def get_active_item(self) -> tuple[str | None, str | None]:
        return (self.active_item_id, self.active_subitem_id)
    
    def _load_logo(self):
        try:
            if os.path.exists(QUANTUM4_LOGO_PATH):
                pixmap = QPixmap(QUANTUM4_LOGO_PATH)
                scaled_pixmap = pixmap.scaledToWidth(180, Qt.TransformationMode.SmoothTransformation)
                self.logo_label.setPixmap(scaled_pixmap)
            else:
                self.logo_label.setText("Quantum4")
                self.logo_label.setStyleSheet("""
                    QLabel {
                        color: white;
                        font-family: 'Montserrat', 'Segoe UI', Arial;
                        font-size: 18px;
                        font-weight: 700;
                    }
                """)
        except Exception as e:
            print(f"Erro ao carregar logo: {e}")
            self.logo_label.setText("Quantum4")
    
    def clear_items(self):
        for item_id in list(self.menu_items.keys()):
            item = self.menu_items[item_id]
            self.menu_layout.removeWidget(item)
            item.deleteLater()
            del self.menu_items[item_id]
        
        self.active_item_id = None
        self.active_subitem_id = None

    def toggle_sidebar(self):
        self.set_collapsed(not self._is_collapsed)

    def set_collapsed(self, collapsed: bool):
        collapsed = bool(collapsed)
        if self._is_collapsed == collapsed:
            return

        self._is_collapsed = collapsed
        target_width = self.COLLAPSED_WIDTH if collapsed else self.EXPANDED_WIDTH
        self.setFixedWidth(target_width)

        self.logo_container.setVisible(not collapsed)
        self.scroll_area.setVisible(not collapsed)
        self.btn_toggle_expanded.setVisible(not collapsed)
        self.btn_toggle_collapsed.setVisible(collapsed)
        self.collapsed_changed.emit(collapsed)

    def is_collapsed(self) -> bool:
        return self._is_collapsed
    
    def set_navigation_locked(self, locked: bool):
        for item in self.menu_items.values():
            item.set_navigation_disabled(locked)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        
        painter.fillRect(self.rect(), QColor(QUANTUM_MENU))
        
        if self.bg_pixmap:
            painter.setOpacity(0.1)
            scaled_bg = self.bg_pixmap.scaledToHeight(
                self.height(),
                Qt.TransformationMode.SmoothTransformation
            )
            x_offset = (self.width() - scaled_bg.width()) // 2
            painter.drawPixmap(x_offset, 0, scaled_bg)
        
        painter.end()
        super().paintEvent(event)
