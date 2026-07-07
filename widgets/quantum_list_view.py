from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QCheckBox, QHeaderView,
    QAbstractItemView, QLabel, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from typing import Dict, Callable, List, Any, Optional
from src.config.styles import QUANTUM_BLUE, QUANTUM_BLUE_DARK
from src.widgets.quantum_button import QuantumButton
from src.widgets.quantum_combobox import QuantumComboBox
from src.widgets.quantum_chip import QuantumChip, QuantumChipColor


class SpinnerWidget(QWidget):    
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


class QuantumListView(QWidget):
    selection_changed = Signal(list)
    row_button_clicked = Signal(str, int, dict)
    page_changed = Signal(int)
    
    def __init__(
        self,
        parent=None,
        columns: Optional[List[Dict[str, Any]]] = None,
        action_buttons: Optional[Dict[str, Callable]] = None,
        row_buttons: Optional[Dict[str, Callable]] = None,
        row_button_options: Optional[Dict[str, Dict[str, Any]]] = None,
        row_button_visibility_fn: Optional[Callable[[Dict[str, Any], str], bool]] = None,
        show_checkboxes: bool = True,
        loading_label: Optional[str] = None,
        is_paginated: bool = False,
        on_next_page: Optional[Callable] = None,
        on_previous_page: Optional[Callable] = None,
        actions_column_width: int = 120,
        min_row_height: int = 0,
    ):
        super().__init__(parent)

        self.columns = columns or []
        self.action_buttons = action_buttons or {}
        self.row_buttons = row_buttons or {}
        self.row_button_visibility_fn = row_button_visibility_fn
        self.row_button_options = row_button_options or {}
        self.data_rows = []
        self.show_checkboxes = show_checkboxes
        self.action_buttons_widgets = {}
        self._loading_label = loading_label
        self._is_loading = False
        self._spinner_angle = 0
        self.actions_column_width = actions_column_width
        self.min_row_height = max(0, int(min_row_height))
        
        self.is_paginated = is_paginated
        self.on_next_page = on_next_page
        self.on_previous_page = on_previous_page
        self.current_page = 1
        self.total_pages = 1
        self.total_records = 0
        
        self._select_all_state = False
        
        self._setup_ui()
        self._setup_loading_overlay()
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(10)
        
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setShowGrid(False)
        self.table.setWordWrap(True)
        self.table.setSortingEnabled(True)
        
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.setMinimumHeight(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: white;
                border: 1px solid #d0d0d0;
                border-radius: 8px;
                gridline-color: transparent;
            }}
            QTableWidget::item {{
                color: #000000;
                padding: 8px;
                border: none;
                background-color: white;
            }}
            QTableWidget::item:alternate {{
                background-color: #f9f9f9;
            }}
            QTableWidget::item:hover {{
                background-color: #f2f2f2;
            }}
            QHeaderView::section {{
                background-color: {QUANTUM_BLUE};
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 13px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border-radius: 3px;
                border: 2px solid #cccccc;
                background: white;
            }}
            QCheckBox::indicator:checked {{
                background-color: {QUANTUM_BLUE};
                border: 2px solid {QUANTUM_BLUE_DARK};
            }}
            /* Scrollbar Vertical */
            QScrollBar:vertical {{
                background-color: #f5f5f5;
                width: 12px;
                border-radius: 6px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background-color: #c0c0c0;
                border-radius: 6px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {QUANTUM_BLUE};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: none;
            }}
            /* Scrollbar Horizontal */
            QScrollBar:horizontal {{
                background-color: #f5f5f5;
                height: 12px;
                border-radius: 6px;
                margin: 0px;
            }}
            QScrollBar::handle:horizontal {{
                background-color: #c0c0c0;
                border-radius: 6px;
                min-width: 30px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background-color: {QUANTUM_BLUE};
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                width: 0px;
            }}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
                background: none;
            }}
        """)
        
        total_columns = (1 if self.show_checkboxes else 0) + len(self.columns) + (1 if self.row_buttons else 0)
        self.table.setColumnCount(total_columns)

        headers = []
        if self.show_checkboxes:
            headers.append('☐ Todos')
        for col in self.columns:
            headers.append(col.get('label', col.get('key', '')))
        if self.row_buttons:
            headers.append('Ações')

        self.table.setHorizontalHeaderLabels(headers)
        
        # Conectar clique no header para select all/deselect all
        if self.show_checkboxes:
            self.table.horizontalHeader().sectionClicked.connect(self._on_header_section_clicked)

        if self.show_checkboxes:
            self.table.setColumnWidth(0, 100)
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)

        start_idx = 1 if self.show_checkboxes else 0
        stretch_column_idx = None
        has_min_width_columns = False
        
        for idx, col_config in enumerate(self.columns):
            col_idx = start_idx + idx
            
            if col_config.get('stretch', False):
                stretch_column_idx = col_idx
            
            min_width = col_config.get('min_width')
            if min_width:
                has_min_width_columns = True
                self.table.setColumnWidth(col_idx, min_width)
                if col_config.get('stretch', False):
                    self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Stretch)
                else:
                    self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Fixed)
            else:
                if col_config.get('stretch', False):
                    self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Stretch)
                else:
                    self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.ResizeToContents)
        
        if stretch_column_idx is None and not has_min_width_columns:
            last_col_idx = start_idx + len(self.columns) - 1
            self.table.horizontalHeader().setSectionResizeMode(last_col_idx, QHeaderView.ResizeMode.Stretch)
        
        if self.row_buttons:
            actions_col_idx = start_idx + len(self.columns)
            self.table.setColumnWidth(actions_col_idx, self.actions_column_width)
            self.table.horizontalHeader().setSectionResizeMode(actions_col_idx, QHeaderView.ResizeMode.Fixed)
        
        main_layout.addWidget(self.table)
        
        if self.action_buttons or self.is_paginated:
            footer_layout = QHBoxLayout()
            footer_layout.setSpacing(10)
            
            if self.action_buttons:
                for btn_label, btn_callback in self.action_buttons.items():
                    btn = QPushButton(btn_label)
                    btn.setMinimumHeight(40)
                    btn.setCursor(Qt.CursorShape.PointingHandCursor)
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {QUANTUM_BLUE};
                            color: white;
                            border: none;
                            border-radius: 6px;
                            font-size: 13px;
                            font-weight: bold;
                            padding: 10px 25px;
                            font-family: 'Montserrat', 'Segoe UI', Arial;
                            min-width: 120px;
                        }}
                        QPushButton:hover {{
                            background-color: {QUANTUM_BLUE_DARK};
                        }}
                        QPushButton:pressed {{
                            background-color: #1a2545;
                        }}
                        QPushButton:disabled {{
                            background-color: #cccccc;
                            color: #666666;
                        }}
                    """)
                    btn.clicked.connect(btn_callback)
                    self.action_buttons_widgets[btn_label] = btn
                    footer_layout.addWidget(btn)
            
            footer_layout.addStretch()
            
            if self.is_paginated:
                pagination_widget = QWidget()
                pagination_layout = QHBoxLayout(pagination_widget)
                pagination_layout.setContentsMargins(0, 0, 0, 0)
                pagination_layout.setSpacing(10)
                
                self.total_label = QLabel(f"Total: {self.total_records}")
                self.total_label.setStyleSheet("""
                    QLabel {
                        background-color: transparent;
                        color: #666666;
                        font-size: 13px;
                        font-weight: bold;
                        font-family: 'Montserrat', 'Segoe UI', Arial;
                    }
                """)
                self.total_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                pagination_layout.addWidget(self.total_label)
                
                pagination_layout.addSpacing(20)
                
                self.btn_previous = QPushButton("◀")
                self.btn_previous.setFixedSize(40, 40)
                self.btn_previous.setCursor(Qt.CursorShape.PointingHandCursor)
                self.btn_previous.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {QUANTUM_BLUE};
                        color: white;
                        border: none;
                        border-radius: 6px;
                        font-size: 16px;
                        font-weight: bold;
                    }}
                    QPushButton:hover {{
                        background-color: {QUANTUM_BLUE_DARK};
                    }}
                    QPushButton:pressed {{
                        background-color: #1a2545;
                    }}
                    QPushButton:disabled {{
                        background-color: #cccccc;
                        color: #666666;
                    }}
                """)
                self.btn_previous.clicked.connect(self._on_previous_page)
                pagination_layout.addWidget(self.btn_previous)
                
                self.pagination_label = QLabel(f"{self.current_page}/{self.total_pages}")
                self.pagination_label.setStyleSheet("""
                    QLabel {
                        color: #333333;
                        font-size: 14px;
                        font-weight: bold;
                        font-family: 'Montserrat', 'Segoe UI', Arial;
                        min-width: 60px;
                    }
                """)
                self.pagination_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                pagination_layout.addWidget(self.pagination_label)
                
                self.btn_next = QPushButton("▶")
                self.btn_next.setFixedSize(40, 40)
                self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
                self.btn_next.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {QUANTUM_BLUE};
                        color: white;
                        border: none;
                        border-radius: 6px;
                        font-size: 16px;
                        font-weight: bold;
                    }}
                    QPushButton:hover {{
                        background-color: {QUANTUM_BLUE_DARK};
                    }}
                    QPushButton:pressed {{
                        background-color: #1a2545;
                    }}
                    QPushButton:disabled {{
                        background-color: #cccccc;
                        color: #666666;
                    }}
                """)
                self.btn_next.clicked.connect(self._on_next_page)
                pagination_layout.addWidget(self.btn_next)
                
                footer_layout.addWidget(pagination_widget)
                
                self._update_pagination_buttons()
            
            main_layout.addLayout(footer_layout)

    def _build_chip_cell_widget(self, row_data: Dict[str, Any], col_config: Dict[str, Any], value: Any) -> QWidget:
        container = QWidget()
        container.setAutoFillBackground(False)
        container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        container.setStyleSheet("background-color: transparent; border: none;")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        chip_items_key = col_config.get('chip_items_key')
        if chip_items_key:
            chip_values = row_data.get(chip_items_key, [])
        else:
            chip_values = value

        if chip_values is None:
            chip_values = []
        if not isinstance(chip_values, list):
            chip_values = [chip_values]

        default_color = col_config.get('chip_default_color', QuantumChipColor.BLUE.value)
        chip_font_size = int(col_config.get('chip_font_size', 12))
        chip_opacity = float(col_config.get('chip_opacity', 0.18))

        for chip_item in chip_values:
            if isinstance(chip_item, dict):
                chip_text = str(chip_item.get('text') or chip_item.get('label') or '')
                chip_color = chip_item.get('color', default_color)
            else:
                chip_text = str(chip_item)
                chip_color = default_color

            if not chip_text.strip():
                continue

            try:
                enum_color = QuantumChipColor[str(chip_color).upper()]
            except Exception:
                enum_color = chip_color

            chip = QuantumChip(
                chip_text,
                color=enum_color,
                font_size=chip_font_size,
                background_opacity=chip_opacity,
            )
            layout.addWidget(chip)

        if layout.count() == 0:
            layout.addStretch()

        return container
    
    def _setup_loading_overlay(self):
        self._loading_overlay = QWidget(self)
        self._loading_overlay.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.9);
            }
        """)
        
        overlay_layout = QVBoxLayout(self._loading_overlay)
        overlay_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        content_widget = QWidget()
        content_widget.setStyleSheet("background-color: transparent;")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.setSpacing(15)
        
        self._spinner = SpinnerWidget(size=40, line_width=4)
        content_layout.addWidget(self._spinner, alignment=Qt.AlignmentFlag.AlignCenter)
        
        loading_text = self._default_loading_text()
        
        self._loading_text_label = QLabel(loading_text)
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
        
        overlay_layout.addWidget(content_widget)
        
        self._spinner_timer = QTimer(self)
        self._spinner_timer.timeout.connect(self._rotate_spinner)
        
        self._loading_overlay.hide()
    
    def _rotate_spinner(self):
        self._spinner_angle = (self._spinner_angle + 10) % 360
        self._spinner.set_angle(self._spinner_angle)

    def _default_loading_text(self) -> str:
        loading_text = "Carregando"
        if self._loading_label:
            loading_text = f"Carregando {self._loading_label}"
        return f"{loading_text}..."

    def set_loading_message(self, message: str | None = None):
        if not hasattr(self, "_loading_text_label"):
            return
        self._loading_text_label.setText(message or self._default_loading_text())
    
    def set_loading(self, show: bool = True):
        self._is_loading = show
        if show:
            self._loading_overlay.setGeometry(self.rect())
            self._loading_overlay.raise_()
            self._loading_overlay.show()
            self._spinner_timer.start(50)
            if hasattr(self, 'btn_previous'):
                self.btn_previous.setEnabled(False)
            if hasattr(self, 'btn_next'):
                self.btn_next.setEnabled(False)
        else:
            self._loading_overlay.hide()
            self._spinner_timer.stop()
            self._update_pagination_buttons()
    
    def is_loading(self) -> bool:
        return self._is_loading
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, '_loading_overlay') and self._loading_overlay.isVisible():
            self._loading_overlay.setGeometry(self.rect())
    
    def set_data(self, data: List[Dict[str, Any]]):
        self.set_loading(False)
        self.data_rows = data
        self.table.setRowCount(len(data))
        
        for row_idx, row_data in enumerate(data):
            col_offset = 0
            
            if self.show_checkboxes:
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                
                checkbox = QCheckBox()
                checkbox.setStyleSheet(f"""
                    QCheckBox::indicator {{
                        width: 18px;
                        height: 18px;
                        border-radius: 3px;
                        border: 2px solid #cccccc;
                        background: white;
                    }}
                    QCheckBox::indicator:checked {{
                        background-color: {QUANTUM_BLUE};
                        border: 2px solid {QUANTUM_BLUE_DARK};
                    }}
                """)
                checkbox.stateChanged.connect(lambda state, r=row_idx: self._on_checkbox_changed(r, state))
                checkbox_layout.addWidget(checkbox)
                self.table.setCellWidget(row_idx, 0, checkbox_widget)
                col_offset = 1
            
            for col_idx, col_config in enumerate(self.columns, start=col_offset):
                key = col_config.get('key', '')
                value = row_data.get(key, '')
                
                formatter = col_config.get('formatter')
                if formatter:
                    value = formatter(value)
                
                widget_type = col_config.get('widget_type')
                if widget_type == 'dropdown':
                    dropdown_items_key = col_config.get('dropdown_items_key')
                    dropdown_items = row_data.get(dropdown_items_key, []) if dropdown_items_key else []
                    dropdown_callback = col_config.get('dropdown_callback')
                    enable_scroll = col_config.get('enable_scroll', False)
                    
                    combo = QuantumComboBox(
                        items=dropdown_items,
                        font_size=12,
                        padding="4px 6px",
                        is_transparent=True,
                        use_min_height=True,
                        min_height=20,
                        max_height=20,
                        enable_scroll=enable_scroll
                    )
                    combo.setCurrentText(str(value))
                    
                    if dropdown_callback:
                        combo.currentTextChanged.connect(
                            lambda new_val, r=row_idx, rd=row_data, cb=dropdown_callback:
                            cb(r, new_val, rd)
                        )
                    
                    self.table.setCellWidget(row_idx, col_idx, combo)
                elif widget_type == 'chip':
                    chip_widget = self._build_chip_cell_widget(row_data, col_config, value)
                    self.table.setCellWidget(row_idx, col_idx, chip_widget)
                elif col_config.get('rich_text', False):
                    label = QLabel(str(value))
                    label.setTextFormat(Qt.TextFormat.RichText)
                    label.setWordWrap(col_config.get('word_wrap', False))
                    label.setStyleSheet("""
                        QLabel {
                            background-color: transparent;
                            color: #000000;
                            padding: 8px;
                        }
                    """)
                    alignment = col_config.get('alignment', Qt.AlignmentFlag.AlignCenter)
                    label.setAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setCellWidget(row_idx, col_idx, label)
                else:
                    item = QTableWidgetItem(str(value))
                    
                    alignment = col_config.get('alignment', Qt.AlignmentFlag.AlignCenter)
                    item.setTextAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
                    
                    if col_config.get('word_wrap', False):
                        item.setTextAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
                    
                    foreground = col_config.get('foreground')
                    if foreground:
                        if callable(foreground):
                            color = foreground(row_data)
                        else:
                            color = foreground
                        if isinstance(color, QColor):
                            item.setForeground(color)
                        else:
                            item.setForeground(Qt.black)  # type: ignore
                    else:
                        item.setForeground(Qt.black)  # type: ignore
                    
                    self.table.setItem(row_idx, col_idx, item)
            
            if self.row_buttons:
                button_widget = QWidget()
                button_widget.setStyleSheet("background-color: transparent;")
                button_layout = QHBoxLayout(button_widget)
                button_layout.setContentsMargins(4, 1, 4, 1)
                button_layout.setSpacing(5)
                button_layout.addStretch()
                
                for btn_label, btn_callback in self.row_buttons.items():
                    if self.row_button_visibility_fn and not self.row_button_visibility_fn(row_data, btn_label):
                        continue
                    button_options = self.row_button_options.get(btn_label, {})
                    if bool(button_options.get("icon_only", False)):
                        tooltip_text = str(button_options.get("tooltip") or btn_label)
                        btn = QuantumButton.icon_only_action(
                            button_widget,
                            icon_name=str(button_options.get("icon_name") or "fa5s.pen"),
                            shape=str(button_options.get("shape") or "rounded_square"),
                            button_size=int(button_options.get("button_size") or 30),
                            icon_size=int(button_options.get("icon_size") or 14),
                            tooltip_text=tooltip_text,
                        )
                    else:
                        btn = QPushButton(btn_label)
                        btn.setMaximumHeight(30)
                        btn.setCursor(Qt.CursorShape.PointingHandCursor)
                        btn.setStyleSheet(f"""
                            QPushButton {{
                                background-color: {QUANTUM_BLUE};
                                color: white;
                                border: none;
                                border-radius: 4px;
                                font-size: 11px;
                                font-weight: bold;
                                padding: 5px 12px;
                                min-width: 70px;
                            }}
                            QPushButton:hover {{
                                background-color: {QUANTUM_BLUE_DARK};
                            }}
                        """)
                    btn.clicked.connect(
                        lambda checked, r=row_idx, d=row_data, l=btn_label, c=btn_callback:
                        self._on_row_button_clicked(l, r, d, c)
                    )
                    button_layout.addWidget(btn)
                
                button_layout.addStretch()
                self.table.setCellWidget(row_idx, col_offset + len(self.columns), button_widget)
        
        self.table.resizeRowsToContents()
        
        for row in range(self.table.rowCount()):
            current_height = self.table.rowHeight(row)
            target_min = self.min_row_height
            if self.row_buttons:
                target_min = max(target_min, 44)
            if target_min > 0 and current_height < target_min:
                self.table.setRowHeight(row, target_min)
                continue
            if current_height > 80:
                self.table.setRowHeight(row, 80)
    
    def _on_checkbox_changed(self, row: int, state: int):
        self._update_header_checkbox_state()
        selected = self.get_selected_rows()
        self.selection_changed.emit(selected)
    
    def _on_header_section_clicked(self, logical_index: int):
        if logical_index == 0 and self.show_checkboxes:
            self._select_all_state = not self._select_all_state
            
            for row in range(self.table.rowCount()):
                checkbox_widget = self.table.cellWidget(row, 0)
                if checkbox_widget:
                    checkbox = checkbox_widget.findChild(QCheckBox)
                    if checkbox:
                        checkbox.blockSignals(True)
                        checkbox.setChecked(self._select_all_state)
                        checkbox.blockSignals(False)
            
            self._update_header_checkbox_text()
            
            selected = self.get_selected_rows()
            self.selection_changed.emit(selected)
    
    def _update_header_checkbox_state(self):
        if not self.show_checkboxes or self.table.rowCount() == 0:
            return
        
        all_checked = True
        any_checked = False
        
        for row in range(self.table.rowCount()):
            checkbox_widget = self.table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    if checkbox.isChecked():
                        any_checked = True
                    else:
                        all_checked = False
        
        if all_checked and any_checked:
            self._select_all_state = True
        else:
            self._select_all_state = False
        
        self._update_header_checkbox_text()
    
    def _update_header_checkbox_text(self):
        if not self.show_checkboxes:
            return
        
        headers = []
        if self._select_all_state:
            headers.append('☑ Nenhum')
        else:
            headers.append('☐ Todos')
        
        for col in self.columns:
            headers.append(col.get('label', col.get('key', '')))
        if self.row_buttons:
            headers.append('Ações')
        
        self.table.setHorizontalHeaderLabels(headers)
    
    def _on_row_button_clicked(self, button_label: str, row: int, row_data: dict, callback: Callable):
        self.row_button_clicked.emit(button_label, row, row_data)
        if callback:
            callback(row, row_data)
    
    def get_selected_rows(self) -> List[int]:
        selected = []
        if not self.show_checkboxes:
            return selected
        for row in range(self.table.rowCount()):
            checkbox_widget = self.table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    selected.append(row)
        return selected
    
    def get_selected_data(self) -> List[Dict[str, Any]]:
        selected_indices = self.get_selected_rows()
        return [self.data_rows[i] for i in selected_indices if i < len(self.data_rows)]
    
    def clear_selection(self):
        if not self.show_checkboxes:
            return
        
        self._select_all_state = False
        self._update_header_checkbox_text()
        
        for row in range(self.table.rowCount()):
            checkbox_widget = self.table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.blockSignals(True)
                    checkbox.setChecked(False)
                    checkbox.blockSignals(False)
    
    def refresh(self):
        if not self.show_checkboxes:
            self.set_data(self.data_rows)
            return
        selected = self.get_selected_rows()
        self.set_data(self.data_rows)
        for row in selected:
            if row < self.table.rowCount():
                checkbox_widget = self.table.cellWidget(row, 0)
                if checkbox_widget:
                    checkbox = checkbox_widget.findChild(QCheckBox)
                    if checkbox:
                        checkbox.setChecked(True)
    
    def set_columns(self, columns: List[Dict[str, Any]]):
        """Atualiza dinamicamente as colunas da tabela."""
        self.columns = columns
        
        total_columns = (1 if self.show_checkboxes else 0) + len(self.columns) + (1 if self.row_buttons else 0)
        self.table.setColumnCount(total_columns)
        
        headers = []
        if self.show_checkboxes:
            headers.append('')
        for col in self.columns:
            headers.append(col.get('label', col.get('key', '')))
        if self.row_buttons:
            headers.append('Ações')
        
        self.table.setHorizontalHeaderLabels(headers)
        
        if self.show_checkboxes:
            self.table.setColumnWidth(0, 100)
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        
        start_idx = 1 if self.show_checkboxes else 0
        for idx, col_config in enumerate(self.columns):
            col_idx = start_idx + idx
            min_width = col_config.get('min_width')
            if min_width:
                self.table.setColumnWidth(col_idx, min_width)
                if col_config.get('stretch', False):
                    self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Stretch)
                else:
                    self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Stretch)
            else:
                self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.ResizeToContents)
        
        if self.row_buttons:
            actions_col_idx = start_idx + len(self.columns)
            self.table.setColumnWidth(actions_col_idx, self.actions_column_width)
            self.table.horizontalHeader().setSectionResizeMode(actions_col_idx, QHeaderView.ResizeMode.Fixed)

    def get_action_button(self, button_label: str) -> QPushButton | None:
        return self.action_buttons_widgets.get(button_label)
    
    def set_pagination_info(self, current_page: int, total_pages: int, total_records: int = 0):
        self.current_page = current_page
        self.total_pages = total_pages
        self.total_records = total_records
        
        if hasattr(self, 'pagination_label'):
            self.pagination_label.setText(f"{current_page}/{total_pages}")
        
        if hasattr(self, 'total_label'):
            self.total_label.setText(f"Total de Itens: {total_records}")
        
        self._update_pagination_buttons()
    
    def _update_pagination_buttons(self):
        if not self.is_paginated:
            return
        
        if hasattr(self, 'btn_previous'):
            self.btn_previous.setEnabled(self.current_page > 1)
        
        if hasattr(self, 'btn_next'):
            self.btn_next.setEnabled(self.current_page < self.total_pages)
    
    def _on_previous_page(self):
        if self.current_page > 1:
            new_page = self.current_page - 1
            if self.on_previous_page:
                self.on_previous_page()
            self.page_changed.emit(new_page)
    
    def _on_next_page(self):
        if self.current_page < self.total_pages:
            new_page = self.current_page + 1
            if self.on_next_page:
                self.on_next_page()
            self.page_changed.emit(new_page)
