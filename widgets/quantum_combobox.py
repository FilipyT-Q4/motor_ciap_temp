from PySide6.QtWidgets import QComboBox, QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Signal
from PySide6.QtGui import QPixmap, QTransform
from src.config.paths import ICONS_PATH
import tempfile
import os


class QuantumComboBox(QComboBox):    
    def __init__(self, items=None, parent=None, font_size: int = 14, padding: str = "8px 12px", min_height: int = 35, max_height: int = None, is_transparent: bool = False, use_min_height: bool = True, enable_scroll: bool = True): # type: ignore
        super().__init__(parent)
        
        self.font_size = font_size
        self.padding = padding
        self.min_height = min_height
        self.max_height = max_height
        self.is_transparent = is_transparent
        self.use_min_height = use_min_height
        self.enable_scroll = enable_scroll
        self._is_popup_open = False
        
        self.arrow_icon_path = ICONS_PATH / "right-arrow-black.png"
        self.arrow_right_path = None
        self.arrow_down_path = None
        self._setup_arrow_icons()
        
        if items:
            self.addItems(items)
        
        self._setup_style() # type: ignore

    def wheelEvent(self, e):
        if self.enable_scroll:
            super().wheelEvent(e)
        else:
            e.ignore()
    
    def _setup_arrow_icons(self):
        if not self.arrow_icon_path.exists():
            return
        
        original_pixmap = QPixmap(str(self.arrow_icon_path))
        
        transform = QTransform()
        transform.rotate(90)
        rotated_pixmap = original_pixmap.transformed(transform)
        
        temp_dir = tempfile.gettempdir()
        self.arrow_right_path = os.path.join(temp_dir, "quantum_arrow_right.png")
        self.arrow_down_path = os.path.join(temp_dir, "quantum_arrow_down.png")
        
        original_pixmap.save(self.arrow_right_path)
        rotated_pixmap.save(self.arrow_down_path)
    
    def showPopup(self):
        self._is_popup_open = True
        self._update_arrow_icon()
        super().showPopup()
    
    def hidePopup(self):
        self._is_popup_open = False
        self._update_arrow_icon()
        super().hidePopup()
    
    def _update_arrow_icon(self):
        if not self.arrow_right_path or not self.arrow_down_path:
            return
        
        icon_path = self.arrow_down_path if self._is_popup_open else self.arrow_right_path
        
        self._apply_style_with_arrow(icon_path)
    
    def _apply_style_with_arrow(self, icon_path: str):
        arrow_style = f"""
        QComboBox::down-arrow {{
            image: url({icon_path.replace(chr(92), '/')});
            width: 12px;
            height: 12px;
        }}
        """
        
        bg_color = "transparent" if self.is_transparent else "#E0E0E0"
        focus_bg_color = "transparent" if self.is_transparent else "white"
        border_style = "1px solid #888"
        focus_border = "2px solid #2B4C7E"
        
        min_height_style = f"min-height: {self.min_height}px;" if self.use_min_height else ""
        max_height_style = f"max-height: {self.max_height}px;" if self.max_height is not None else ""
        
        style = f"""
            QComboBox {{
                background-color: {bg_color};
                color: black;
                border: {border_style};
                border-radius: 5px;
                padding: {self.padding};
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: {self.font_size}px;
                {min_height_style}
                {max_height_style}
            }}
            QComboBox:focus {{
                border: {focus_border};
                background-color: {focus_bg_color};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 30px;
                background: transparent;
            }}
            {arrow_style}
            QComboBox QAbstractItemView {{
                background-color: white;
                color: black;
                selection-background-color: #2B4C7E;
                selection-color: white;
                border: 1px solid #888;
                outline: none;
            }}
        """
        self.setStyleSheet(style)
    
    def _setup_style(self):
        if self.arrow_right_path:
            self._apply_style_with_arrow(self.arrow_right_path)
        else:
            arrow_style = """
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #2B4C7E;
                margin-right: 8px;
            }
            """
            
            bg_color = "transparent" if self.is_transparent else "#E0E0E0"
            focus_bg_color = "transparent" if self.is_transparent else "white"
            border_style = "1px solid #888"
            focus_border = "2px solid #2B4C7E"
            
            min_height_style = f"min-height: {self.min_height}px;" if self.use_min_height else ""
            max_height_style = f"max-height: {self.max_height}px;" if self.max_height is not None else ""
            
            style = f"""
                QComboBox {{
                    background-color: {bg_color};
                    color: black;
                    border: {border_style};
                    border-radius: 5px;
                    padding: {self.padding};
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: {self.font_size}px;
                    {min_height_style}
                    {max_height_style}
                }}
                QComboBox:focus {{
                    border: {focus_border};
                    background-color: {focus_bg_color};
                }}
                QComboBox::drop-down {{
                    border: none;
                    width: 30px;
                    background: transparent;
                }}
                {arrow_style}
                QComboBox QAbstractItemView {{
                    background-color: white;
                    color: black;
                    selection-background-color: #2B4C7E;
                    selection-color: white;
                    border: 1px solid #888;
                    outline: none;
                }}
            """
            self.setStyleSheet(style)
    
    def set_error(self, has_error=True):
        if has_error:
            self.setStyleSheet(f"""
                QComboBox {{
                    background-color: #ffe6e6;
                    color: black;
                    border: 2px solid #dc3545;
                    border-radius: 5px;
                    padding: {self.padding};
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: {self.font_size}px;
                    min-height: {self.min_height}px;
                }}
            """)
        else:
            self._setup_style()


class QuantumComboBoxWithLabel(QWidget):    
    currentTextChanged = Signal(str)
    
    def __init__(self, label="", items=None, parent=None, required=False, is_white=False, 
                 font_size: int = 14, padding: str = "8px 12px", min_height: int = 35, max_height: int = None, is_transparent: bool = False, use_min_height: bool = True): # type: ignore
        super().__init__(parent)
        self.required = required
        self.is_white = is_white
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        label_text = label
        if required:
            label_text += " *"
        
        label_color = "white" if is_white else "#333"
        self.label = QLabel(label_text)
        self.label.setStyleSheet(f"""
            QLabel {{
                color: {label_color};
                background: transparent;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 13px;
                font-weight: 600;
            }}
        """)
        layout.addWidget(self.label)
        
        self.combo = QuantumComboBox(items, parent=parent, font_size=font_size, 
                                      padding=padding, min_height=min_height, max_height=max_height, is_transparent=is_transparent, use_min_height=use_min_height)
        self.combo.currentTextChanged.connect(self.currentTextChanged.emit)
        layout.addWidget(self.combo)
        
        self.error_label = QLabel()
        self.error_label.setStyleSheet("""
            QLabel {
                color: #dc3545;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
            }
        """)
        self.error_label.hide()
        layout.addWidget(self.error_label)
        
        self.setLayout(layout)
    
    def currentText(self):
        return self.combo.currentText()
    
    def setCurrentText(self, text):
        self.combo.setCurrentText(text)
    
    def set_error(self, message=""):
        self.combo.set_error(True)
        if message:
            self.error_label.setText(message)
            self.error_label.show()
    
    def clear_error(self):
        self.combo.set_error(False)
        self.error_label.hide()
    
    def validate(self):
        if self.required and (not self.currentText().strip() or 
                             self.currentText() == "Selecione o cargo"):
            self.set_error("Este campo é obrigatório")
            return False
        
        self.clear_error()
        return True
