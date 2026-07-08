import os
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QScrollArea, QFrame, QLabel, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QColor, QFont, QCursor, QPixmap, QTransform
from src.config.styles import QUANTUM_BLUE, QUANTUM_BLUE_DARK
from src.config.paths import ICONS_PATH

# Caminho do diretório de ícones para componentes expansíveis
ICONS_PATH_EXPANDABLE = ICONS_PATH

class QuantumExpandableTable(QWidget):    
    def __init__(
        self, 
        parent=None,
        columns: Optional[List[Dict[str, Any]]] = None,
        min_height: int = 150,
        max_height: int = 300,
        is_expandable: bool = False
    ):
        super().__init__(parent)
        self.columns = columns or []
        self.data_rows = []
        self.min_height = min_height
        self.max_height = max_height
        self.is_expandable = is_expandable
        self._setup_ui()
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setShowGrid(False)
        self.table.setWordWrap(True)
        self.table.setSizeAdjustPolicy(QTableWidget.SizeAdjustPolicy.AdjustToContents)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: transparent;
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                gridline-color: #f0f0f0;
            }}
            QTableWidget::item {{
                color: #333333;
                padding: 6px;
                border: none;
                background-color: transparent;
            }}
            QTableWidget::item:hover {{
                background-color: rgba(43, 76, 126, 0.08);
            }}
            QTableWidget::item:selected {{
                background-color: transparent;
                color: #000000;
            }}
            QHeaderView::section {{
                background-color: #f8f9fa;
                padding: 8px;
                border: none;
                border-bottom: 1px solid #e0e0e0;
                font-weight: bold;
                color: #000000;
            }}
            QScrollBar:horizontal {{
                border: none;
                background: #f0f0f0;
                height: 8px;
                border-radius: 4px;
                margin: 0px;
            }}
            QScrollBar::handle:horizontal {{
                background: {QUANTUM_BLUE};
                border-radius: 4px;
                min-width: 20px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background: {QUANTUM_BLUE_DARK};
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                border: none;
                background: none;
                width: 0px;
            }}
        """)
        
        self.table.setColumnCount(len(self.columns))
        
        headers = [col.get('label', col.get('key', '')) for col in self.columns]
        self.table.setHorizontalHeaderLabels(headers)
        
        for idx, col_config in enumerate(self.columns):
            min_width = col_config.get('min_width')
            if min_width:
                self.table.setColumnWidth(idx, min_width)
                if col_config.get('stretch', False):
                    self.table.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.Stretch)
                else:
                    self.table.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.Interactive)
            else:
                self.table.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)
        
        if self.columns and not any(col.get('stretch', False) for col in self.columns):
            last_idx = len(self.columns) - 1
            self.table.horizontalHeader().setSectionResizeMode(last_idx, QHeaderView.ResizeMode.Stretch)
        
        main_layout.addWidget(self.table)
    
    def set_data(self, data: List[Dict[str, Any]]):
        self.data_rows = data
        self.table.setRowCount(len(data))
        
        for row_idx, row_data in enumerate(data):
            for col_idx, col_config in enumerate(self.columns):
                key = col_config.get('key', '')
                value = row_data.get(key, '')
                
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                
                if col_config.get('rich_text', False):
                    item.setTextFormat(Qt.TextFormat.RichText) # type: ignore
                
                align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                if col_config.get('align') == 'center':
                    align = Qt.AlignmentFlag.AlignCenter
                elif col_config.get('align') == 'right':
                    align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                
                item.setTextAlignment(align)
                
                self.table.setItem(row_idx, col_idx, item)
        
        self.table.resizeRowsToContents()
        
        header_height = self.table.horizontalHeader().height()
        rows_height = sum(self.table.rowHeight(i) for i in range(self.table.rowCount()))
        total_height = header_height + rows_height + 4
        self.table.setFixedHeight(total_height)
        
        self.setFixedHeight(total_height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    
    def clear(self):
        self.table.setRowCount(0)
        self.data_rows = []


class QuantumExpandableRow(QWidget):    
    expanded_changed = Signal(object)
    
    def __init__(
        self, 
        row_data: Dict[str, Any],
        header_builder: Callable[[Dict[str, Any]], QWidget],
        details_builder: Callable[[Dict[str, Any]], QWidget],
        parent=None
    ):
        super().__init__(parent)
        self.row_data = row_data
        self.header_builder = header_builder
        self.details_builder = details_builder
        self.expanded = False
        self.details_loaded = False
        
        self.setStyleSheet("""
            QuantumExpandableRow {
                background-color: transparent;
                border: 1px solid #e0e0e0;
                border-radius: 6px;
            }
            QuantumExpandableRow:hover {
                border-color: #2B4C7E;
            }
        """)
        
        self._setup_ui()
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        header_container = QWidget()
        header_container.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        header_container.setStyleSheet("""
            QWidget {
                background-color: transparent;
                border-radius: 6px;
            }
            QWidget:hover {
                background-color: rgba(232, 240, 254, 0.5);
            }
        """)
        header_container.mousePressEvent = lambda e: self.toggle_expand()
        
        header_layout = QHBoxLayout(header_container)
        header_layout.setContentsMargins(15, 12, 15, 12)
        header_layout.setSpacing(15)
        
        self.expand_icon = self._create_expand_icon()
        header_layout.addWidget(self.expand_icon)
        
        header_content = self.header_builder(self.row_data)
        header_content.setStyleSheet("background-color: transparent;")
        header_layout.addWidget(header_content, 1)
        
        main_layout.addWidget(header_container)
        self.details_container = QWidget()
        self.details_container.setVisible(False)
        self.details_container.setStyleSheet("background-color: transparent;")
        self.details_layout = QVBoxLayout(self.details_container)
        self.details_layout.setContentsMargins(15, 10, 15, 15)
        self.details_layout.setSpacing(0)
        self.details_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        main_layout.addWidget(self.details_container)
    
    def _create_expand_icon(self) -> QLabel:
        expand_icon = QLabel()
        expand_icon.setFixedSize(20, 20)
        expand_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        icon_path = ICONS_PATH_EXPANDABLE / "right-arrow.png"
        icon_loaded = False
        
        if icon_path.exists():
            try:
                pixmap = QPixmap(str(icon_path))
                if not pixmap.isNull():
                    pixmap = pixmap.scaled(16, 16, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    expand_icon.setPixmap(pixmap)
                    icon_loaded = True
            except Exception as e:
                print(f"Erro ao carregar ícone: {e}")
        
        if not icon_loaded:
            expand_icon.setText("▶")
            expand_icon.setFont(QFont('Segoe UI', 10))
            expand_icon.setStyleSheet(f"color: {QUANTUM_BLUE}; background-color: transparent;")
        else:
            expand_icon.setStyleSheet("background-color: transparent;")
        
        return expand_icon
    
    def _rotate_icon(self, angle: int):
        icon_path = ICONS_PATH_EXPANDABLE / "right-arrow-black.png"
        
        if icon_path.exists():
            try:
                pixmap = QPixmap(str(icon_path))
                if not pixmap.isNull():
                    pixmap = pixmap.scaled(16, 16, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    
                    if angle != 0:
                        transform = QTransform().rotate(angle)
                        pixmap = pixmap.transformed(transform, Qt.TransformationMode.SmoothTransformation)
                    
                    self.expand_icon.setPixmap(pixmap)
                    return
            except Exception:
                pass
        
        if angle == 90:
            self.expand_icon.setText("▼")
        else:
            self.expand_icon.setText("▶")
    
    def toggle_expand(self):
        self.expanded = not self.expanded
        
        if self.expanded:
            self._rotate_icon(90)
            if not self.details_loaded:
                self._load_details()
            self.details_container.setVisible(True)
            self.expanded_changed.emit(self)
        else:
            self._rotate_icon(0)
            self.details_container.setVisible(False)
    
    def collapse(self):
        if self.expanded:
            self.expanded = False
            self._rotate_icon(0)
            self.details_container.setVisible(False)
    
    def _load_details(self):
        if self.details_loaded:
            return
        
        loading_label = QLabel("Carregando detalhes...")
        loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loading_label.setStyleSheet("color: #999999; font-style: italic; padding: 20px; background-color: transparent;")
        self.details_layout.addWidget(loading_label)
        
        QTimer.singleShot(100, lambda: self._populate_details(loading_label))
    
    def _populate_details(self, loading_label: QLabel):
        self.details_layout.removeWidget(loading_label)
        loading_label.deleteLater()
        
        details_widget = self.details_builder(self.row_data)
        self.details_layout.addWidget(details_widget)
        
        self.details_loaded = True


class QuantumExpandableList(QWidget):
    
    def __init__(
        self,
        columns: List[Dict[str, Any]],
        row_data_builder: Callable[[Dict[str, Any]], List[str]],
        row_details_builder: Callable[[Dict[str, Any]], QWidget],
        empty_message: str = "Nenhum item encontrado",
        max_width: Optional[int] = None,
        parent=None
    ):
        super().__init__(parent)
        self._data: List[Dict[str, Any]] = []
        self._current_expanded_row: Optional[QuantumExpandableRow] = None
        self.columns = columns
        self.row_data_builder = row_data_builder
        self.row_details_builder = row_details_builder
        self.empty_message = empty_message
        if max_width:
            self.setMaximumWidth(max_width)
        self._setup_ui()
    
    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setStyleSheet(f"""
            QWidget {{
                background-color: {QUANTUM_BLUE};
            }}
            QLabel {{
                color: white;
                font-weight: bold;
                font-size: 13px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                background-color: transparent;
            }}
        """)
        
        layout = QHBoxLayout(header)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(15)
        
        expand_space = QLabel("")
        expand_space.setFixedWidth(35)
        layout.addWidget(expand_space)
        
        for col in self.columns:
            label = QLabel(col.get('label', ''))
            min_width = col.get('min_width', 100)
            label.setMinimumWidth(min_width)
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            
            stretch_factor = min_width
            layout.addWidget(label, stretch_factor)
        
        return header
    
    def _build_row_header(self, row_data: Dict[str, Any]) -> QWidget:
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)
        
        values = self.row_data_builder(row_data)
        
        for idx, (col, value) in enumerate(zip(self.columns, values)):
            label = QLabel(str(value))
            
            if idx == 0:
                label.setFont(QFont('Montserrat', 10, QFont.Weight.Bold))
                label.setStyleSheet("color: #333333; background-color: transparent;")
            else:
                label.setFont(QFont('Montserrat', 9))
                label.setStyleSheet("color: #666666; background-color: transparent;")
            
            min_width = col.get('min_width', 100)
            label.setMinimumWidth(min_width)
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            
            stretch_factor = min_width
            layout.addWidget(label, stretch_factor)
        
        return header
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet(f"""
            QScrollArea {{
                background-color: white;
                border: none;
            }}
            QScrollBar:vertical {{
                border: none;
                background: #f0f0f0;
                width: 10px;
                border-radius: 5px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {QUANTUM_BLUE};
                border-radius: 5px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: #1a3a6b;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                border: none;
                background: none;
                height: 0px;
            }}
            QScrollBar:horizontal {{
                border: none;
                background: #f0f0f0;
                height: 10px;
                border-radius: 5px;
                margin: 0px;
            }}
            QScrollBar::handle:horizontal {{
                background: {QUANTUM_BLUE};
                border-radius: 5px;
                min-width: 20px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background: #1a3a6b;
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                border: none;
                background: none;
                width: 0px;
            }}
        """)
        
        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background-color: transparent;")
        scroll_content_layout = QVBoxLayout(self.scroll_content)
        scroll_content_layout.setContentsMargins(0, 0, 0, 0)
        scroll_content_layout.setSpacing(0)
        scroll_content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.header_widget = self._build_header()
        scroll_content_layout.addWidget(self.header_widget)
        
        self.content_widget = QWidget()
        self.content_widget.setStyleSheet("background-color: transparent;")
        
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(8)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        scroll_content_layout.addWidget(self.content_widget)
        
        self.scroll_area.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll_area)
        self.empty_label = QLabel(self.empty_message)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("""
            color: #999999;
            font-size: 13px;
            font-style: italic;
            padding: 40px;
        """)
        self.empty_label.hide()
        main_layout.addWidget(self.empty_label)
    
    def set_data(self, data: List[Dict[str, Any]]):
        self._data = data
        self._populate()
    
    def _populate(self):
        while self.content_layout.count() > 0:
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        if not self._data:
            self.scroll_area.hide()
            self.empty_label.show()
            return
        
        self.scroll_area.show()
        self.empty_label.hide()
        
        for row_data in self._data:
            row_widget = QuantumExpandableRow(
                row_data=row_data,
                header_builder=lambda rd, data=row_data: self._build_row_header(data),
                details_builder=self.row_details_builder
            )
            row_widget.expanded_changed.connect(self._on_row_expanded)
            self.content_layout.addWidget(row_widget)
    
    def _on_row_expanded(self, expanded_row: QuantumExpandableRow):
        if self._current_expanded_row and self._current_expanded_row != expanded_row:
            self._current_expanded_row.collapse()
        self._current_expanded_row = expanded_row


__all__ = ['QuantumExpandableTable', 'QuantumExpandableRow', 'QuantumExpandableList']
