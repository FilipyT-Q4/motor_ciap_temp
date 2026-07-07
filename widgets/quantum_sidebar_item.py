from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPixmap, QTransform
from src.config.styles import QUANTUM_BLUE_DARK
from src.config.paths import ICONS_PATH
from typing import Optional


class QuantumSidebarSubItem(QWidget):
    clicked = Signal(str, str)  
    def __init__(self, parent_id: str, item_id: str, text: str, parent=None):
        super().__init__(parent)
        
        self.parent_id = parent_id
        self.item_id = item_id
        self.text = text
        self._is_active = False
        self._navigation_locked = False
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(40)
        
        self._setup_ui()
        self._update_style()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(40, 0, 15, 0)
        layout.setSpacing(8)
        
        self.text_label = QLabel(self.text)
        layout.addWidget(self.text_label)
        layout.addStretch()
    
    def _update_style(self):
        if self._is_active:
            self.setStyleSheet(f"""
                QuantumSidebarSubItem {{
                    background-color: {QUANTUM_BLUE_DARK};
                    border-radius: 6px;
                }}
            """)
            self.text_label.setStyleSheet("""
                QLabel {
                    color: white;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 13px;
                    font-weight: 600;
                    background-color: transparent;
                    border: none;
                }
            """)
        else:
            self.setStyleSheet("""
                QuantumSidebarSubItem {
                    background-color: transparent;
                    border-radius: 6px;
                }
                QuantumSidebarSubItem:hover {
                    background-color: rgba(255, 255, 255, 0.08);
                }
            """)
            self.text_label.setStyleSheet("""
                QLabel {
                    color: rgba(255, 255, 255, 0.8);
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 13px;
                    font-weight: 500;
                    background-color: transparent;
                    border: none;
                }
            """)
    
    def set_active(self, active: bool):
        self._is_active = active
        self._update_style()
    
    def set_navigation_disabled(self, disabled: bool):
        self._navigation_locked = disabled
    
    def mousePressEvent(self, event):
        if self._navigation_locked:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.parent_id, self.item_id)
        super().mousePressEvent(event)


class QuantumSidebarItem(QWidget):
    clicked = Signal(str)  # item_id
    subitem_clicked = Signal(str, str)  # (parent_id, subitem_id)
    
    def __init__(self, item_id: str, text: str, icon_path: str | None = None, 
                 subitens: Optional[list[tuple[str, str]]] = None, is_active: bool = False, parent=None):
        super().__init__(parent)
        
        self.item_id = item_id
        self.text = text
        self.icon_path = icon_path
        self.subitens = subitens or []
        self._is_active = is_active
        self._is_expanded = False
        self._collapsed_height = 0
        self._expanded_height = 0
        self._navigation_locked = False
        
        self.subitem_widgets = {}
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self._setup_ui()
        self._update_style()
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(4)
        
        self.main_item = QWidget()
        self.main_item.setFixedHeight(50)
        self.main_item.setCursor(Qt.CursorShape.PointingHandCursor)
        
        main_item_layout = QHBoxLayout(self.main_item)
        main_item_layout.setContentsMargins(15, 0, 15, 0)
        main_item_layout.setSpacing(12)
        
        if self.icon_path:
            self.icon_label = QLabel()
            self.icon_label.setFixedSize(24, 24)
            self.icon_label.setScaledContents(True)
            
            try:
                pixmap = QPixmap(self.icon_path)
                self.icon_label.setPixmap(pixmap)
            except Exception as e:
                print(f"Erro ao carregar ícone: {e}")
                self.icon_label.setText("●")
                self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            main_item_layout.addWidget(self.icon_label)
        
        self.text_label = QLabel(self.text)
        self.text_label.setStyleSheet("""
            QLabel {
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 14px;
                font-weight: 700;
                background-color: transparent;
                border: none;
            }
        """)
        main_item_layout.addWidget(self.text_label)
        
        main_item_layout.addStretch()
        
        if self.subitens:
            self.expand_icon = QLabel()
            self.expand_icon.setFixedSize(16, 16)
            self.expand_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.expand_icon.setStyleSheet("background-color: transparent;")
            self._set_expand_icon(expanded=False)
            main_item_layout.addWidget(self.expand_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        
        main_layout.addWidget(self.main_item)
        
        self.subitems_container = QWidget()
        subitems_layout = QVBoxLayout(self.subitems_container)
        subitems_layout.setContentsMargins(0, 0, 0, 0)
        subitems_layout.setSpacing(8)
        
        for subitem_id, subitem_text in self.subitens:
            subitem = QuantumSidebarSubItem(self.item_id, subitem_id, subitem_text)
            subitem.clicked.connect(self._on_subitem_clicked)
            subitems_layout.addWidget(subitem)
            self.subitem_widgets[subitem_id] = subitem
        
        self._collapsed_height = 0
        self._expanded_height = len(self.subitens) * 42 if self.subitens else 0
        
        self.subitems_container.setMaximumHeight(self._collapsed_height)
        self.subitems_container.setVisible(False)
        main_layout.addWidget(self.subitems_container)
        
        self.animation = QPropertyAnimation(self.subitems_container, b"maximumHeight")
        self.animation.setDuration(500)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        
        self.main_item.mousePressEvent = self._on_main_item_clicked
    
    def _on_subitem_clicked(self, parent_id: str, subitem_id: str):
        self.subitem_clicked.emit(parent_id, subitem_id)
    
    def toggle_expand(self):
        self._is_expanded = not self._is_expanded
        self.set_expanded(self._is_expanded)
    
    def set_expanded(self, expanded: bool):
        self._is_expanded = expanded
        
        if not self.subitens:
            return
        
        if self.animation.state() == QPropertyAnimation.State.Running:
            self.animation.stop()
        
        if expanded:
            self.subitems_container.setVisible(True)
            self.animation.setStartValue(self.subitems_container.maximumHeight())
            self.animation.setEndValue(self._expanded_height)
            self.animation.start()
            
            if hasattr(self, 'expand_icon'):
                self._set_expand_icon(expanded=True)
        else:
            self.animation.setStartValue(self.subitems_container.maximumHeight())
            self.animation.setEndValue(self._collapsed_height)
            self.animation.finished.connect(self._on_collapse_finished)
            self.animation.start()
            
            if hasattr(self, 'expand_icon'):
                self._set_expand_icon(expanded=False)
    
    def _on_collapse_finished(self):
        if not self._is_expanded:
            self.subitems_container.setVisible(False)
        self.animation.finished.disconnect(self._on_collapse_finished)
    
    def _set_expand_icon(self, expanded: bool):
        try:
            icon_path = ICONS_PATH / "down-arrow.png"
            
            if icon_path.exists():
                pixmap = QPixmap(str(icon_path))
                pixmap = pixmap.scaled(12, 12, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                
                if not expanded:
                    transform = QTransform().rotate(-90)
                    pixmap = pixmap.transformed(transform, Qt.TransformationMode.SmoothTransformation)
                
                self.expand_icon.setPixmap(pixmap)
            else:
                self.expand_icon.setText("▼" if expanded else "▶")
                self.expand_icon.setStyleSheet("""
                    QLabel {
                        color: rgba(255, 255, 255, 0.7);
                        font-size: 12px;
                        background-color: transparent;
                    }
                """)
        except Exception as e:
            print(f"Erro ao carregar ícone de expansão: {e}")
            self.expand_icon.setText("▼" if expanded else "▶")
    
    def set_active(self, active: bool):
        self._is_active = active
        self._update_style()
    
    def set_active_subitem(self, subitem_id: str):
        if subitem_id in self.subitem_widgets:
            self.clear_active_subitems()
            self.subitem_widgets[subitem_id].set_active(True)
            if not self._is_expanded:
                self.set_expanded(True)
    
    def clear_active_subitems(self):
        for subitem in self.subitem_widgets.values():
            subitem.set_active(False)
    
    def _update_style(self):
        if self._is_active:
            self.main_item.setStyleSheet(f"""
                QWidget {{
                    background-color: {QUANTUM_BLUE_DARK};
                    border-radius: 8px;
                }}
                QWidget:hover {{
                    background-color: #253558;
                }}
            """)
            self.text_label.setStyleSheet("""
                QLabel {
                    color: white;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 14px;
                    font-weight: 700;
                    background-color: transparent;
                    border: none;
                }
            """)
        else:
            self.main_item.setStyleSheet("""
                QWidget {
                    background-color: transparent;
                    border-radius: 8px;
                }
                QWidget:hover {
                    background-color: rgba(255, 255, 255, 0.1);
                }
            """)
            self.text_label.setStyleSheet("""
                QLabel {
                    color: rgba(255, 255, 255, 0.9);
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 14px;
                    font-weight: 500;
                    background-color: transparent;
                    border: none;
                }
            """)
    
    def set_enabled(self, enabled: bool):
        self._is_disabled = not enabled
        
        if enabled:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip("")
            self.main_item.setEnabled(True)
            self._update_style()
            
            for subitem in self.subitem_widgets.values():
                subitem.setEnabled(True)
                subitem.setCursor(Qt.CursorShape.PointingHandCursor)
                subitem.setToolTip("")
        else:
            self.setCursor(Qt.CursorShape.ForbiddenCursor)
            self.setToolTip("Selecione um cliente e produto")
            self.main_item.setEnabled(False)
            
            self.main_item.setStyleSheet("""
                QWidget {
                    background-color: transparent;
                    border-radius: 8px;
                }
            """)
            self.text_label.setStyleSheet("""
                QLabel {
                    color: rgba(255, 255, 255, 0.35);
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 14px;
                    font-weight: 500;
                    background-color: transparent;
                    border: none;
                }
            """)
            
            if hasattr(self, 'icon_label'):
                self.icon_label.setStyleSheet("QLabel { opacity: 0.35; }")
            
            for subitem in self.subitem_widgets.values():
                subitem.setEnabled(False)
                subitem.setCursor(Qt.CursorShape.ForbiddenCursor)
                subitem.setToolTip("Selecione um cliente e produto")
    
    def set_navigation_disabled(self, disabled: bool):
        """Bloqueia/desbloqueia cliques durante navegação (sem alterar estilo)"""
        self._navigation_locked = disabled
        for subitem in self.subitem_widgets.values():
            subitem.set_navigation_disabled(disabled)
    
    def _on_main_item_clicked(self, event):
        if self._navigation_locked:
            return
        if hasattr(self, '_is_disabled') and self._is_disabled:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            if self.subitens:
                self.toggle_expand()
            else:
                self.clicked.emit(self.item_id)
