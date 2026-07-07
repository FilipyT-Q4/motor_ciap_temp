from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QCheckBox,
    QAbstractItemView, QLabel, QSizePolicy, QLineEdit
)
from PySide6.QtCore import Qt, Signal
from typing import Dict, Callable, List, Any, Optional
from src.config.styles import QUANTUM_BLUE, QUANTUM_BLUE_DARK
from src.widgets.quantum_combobox import QuantumComboBox
from src.utils.input_masks import InputMasks, TipoNotaOptions


class EditableListView(QWidget):    
    cell_edited = Signal(str, str, str)  # id_nf, campo, novo_valor
    data_changed = Signal()
    selection_changed = Signal(list)  # lista de ids selecionados
    excluir_selecionados = Signal(list)  # lista de ids para excluir
    
    CAMPOS_CNPJ = ['cnpj_prestador', 'cnpj_tomador']
    CAMPOS_DATA = ['data_emissao', 'data_extracao']
    CAMPOS_MOEDA = ['valor_total_nota']
    CAMPOS_DROPDOWN = ['tipo_nota']
    
    def __init__(
        self,
        parent=None,
        columns: Optional[List[Dict[str, Any]]] = None,
        editable_columns: Optional[List[str]] = None,
        id_column: str = "id_nf",
        title: str = "",
        show_checkboxes: bool = False,
        show_footer: bool = False,
        action_buttons: Optional[Dict[str, Callable]] = None,
        is_paginated: bool = False,
        on_next_page: Optional[Callable] = None,
        on_previous_page: Optional[Callable] = None
    ):
        super().__init__(parent)
        
        self.columns = columns or []
        self.editable_columns = editable_columns or []
        self.id_column = id_column
        self.title = title
        self.show_checkboxes = show_checkboxes
        self.show_footer = show_footer
        self.action_buttons = action_buttons or {}
        self.action_buttons_widgets = {}
        self.is_paginated = is_paginated
        self.on_next_page = on_next_page
        self.on_previous_page = on_previous_page
        self.current_page = 1
        self.total_pages = 1
        self.total_records = 0
        self.data_rows: List[Dict[str, Any]] = []
        
        self._error_cells: Dict[tuple, bool] = {}
        
        self._select_all_state = False
        
        self._setup_ui()
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(5)
        
        if self.title:
            title_label = QLabel(self.title)
            title_label.setStyleSheet(f"""
                QLabel {{
                    color: {QUANTUM_BLUE};
                    font-size: 14px;
                    font-weight: bold;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    padding: 5px 0;
                }}
            """)
            main_layout.addWidget(title_label)
        
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setShowGrid(False)
        self.table.setWordWrap(True)
        self.table.setSortingEnabled(False)  # Desabilitar sort para não conflitar com edição
        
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
            QLineEdit {{
                color: #000000;
                background-color: #fffef0;
                border: 2px solid {QUANTUM_BLUE};
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            QLineEdit:focus {{
                color: #000000;
                border: 2px solid {QUANTUM_BLUE_DARK};
                background-color: #fffff8;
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
        
        total_columns = (1 if self.show_checkboxes else 0) + len(self.columns)
        self.table.setColumnCount(total_columns)
        
        headers = []
        if self.show_checkboxes:
            headers.append('☐ Todos')
        headers.extend([col.get('label', col.get('key', '')) for col in self.columns])
        self.table.setHorizontalHeaderLabels(headers)
        
        if self.show_checkboxes:
            self.table.horizontalHeader().sectionClicked.connect(self._on_header_section_clicked)
            self.table.setColumnWidth(0, 80)
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        
        start_idx = 1 if self.show_checkboxes else 0
        for idx, col_config in enumerate(self.columns):
            col_idx = start_idx + idx
            if col_config.get('stretch', False):
                self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Stretch)
            elif col_config.get('min_width'):
                self.table.setColumnWidth(col_idx, col_config['min_width'])
                self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Fixed)
            else:
                self.table.horizontalHeader().setSectionResizeMode(col_idx, QHeaderView.ResizeMode.ResizeToContents)
        
        main_layout.addWidget(self.table)
        
        if self.action_buttons or self.is_paginated or self.show_footer:
            self._setup_footer(main_layout)
    
    def _setup_footer(self, layout: QVBoxLayout):
        footer_layout = QHBoxLayout()
        footer_layout.setSpacing(10)
        
        if self.show_checkboxes:
            self.label_selecionados = QLabel("0 item(ns) selecionado(s)")
            self.label_selecionados.setStyleSheet("""
                QLabel {
                    color: #666666;
                    font-size: 13px;
                    font-weight: bold;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    background: transparent;
                }
            """)
            footer_layout.addWidget(self.label_selecionados)
        
        if self.show_footer:
            self.btn_excluir = QPushButton("Excluir Selecionados")
            self.btn_excluir.setMinimumHeight(40)
            self.btn_excluir.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_excluir.setStyleSheet(f"""
                QPushButton {{
                    background-color: #dc3545;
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
                    background-color: #c82333;
                }}
                QPushButton:pressed {{
                    background-color: #bd2130;
                }}
                QPushButton:disabled {{
                    background-color: #cccccc;
                    color: #666666;
                }}
            """)
            self.btn_excluir.setEnabled(False)
            self.btn_excluir.clicked.connect(self._on_excluir_clicked)
            self.action_buttons_widgets["Excluir Selecionados"] = self.btn_excluir
            footer_layout.addWidget(self.btn_excluir)
        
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
        
        layout.addLayout(footer_layout)
    
    def set_data(self, data: List[Dict[str, Any]]):
        self.data_rows = data.copy()
        self._error_cells.clear()
        self._select_all_state = False
        self._render_table()
    
    def _render_table(self):
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.data_rows))
        
        col_offset = 1 if self.show_checkboxes else 0
        
        for row_idx, row_data in enumerate(self.data_rows):
            id_value = str(row_data.get(self.id_column, ""))
            
            if self.show_checkboxes:
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                
                checkbox = QCheckBox()
                checkbox.setProperty("id_value", id_value)
                checkbox.stateChanged.connect(lambda state, r=row_idx: self._on_checkbox_changed(r, state))
                checkbox_layout.addWidget(checkbox)
                self.table.setCellWidget(row_idx, 0, checkbox_widget)
            
            for col_idx, col_config in enumerate(self.columns):
                key = col_config.get('key', '')
                value = row_data.get(key, '')
                formatter = col_config.get('formatter')
                
                if formatter and callable(formatter):
                    display_value = str(formatter(value))
                else:
                    display_value = str(value) if value is not None else ""
                
                is_editable = key in self.editable_columns
                
                actual_col_idx = col_offset + col_idx
                
                if is_editable:
                    if key in self.CAMPOS_DROPDOWN:
                        self._create_dropdown_cell(row_idx, actual_col_idx, id_value, key, value)
                    else:
                        self._create_edit_cell(row_idx, actual_col_idx, id_value, key, display_value)
                else:
                    item = QTableWidgetItem(str(display_value))
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.table.setItem(row_idx, actual_col_idx, item)
        
        for row_idx in range(self.table.rowCount()):
            self.table.setRowHeight(row_idx, max(40, self.table.rowHeight(row_idx)))
        
        self._update_header_checkbox_text()
    
    def _create_edit_cell(self, row_idx: int, col_idx: int, id_value: str, key: str, display_value: str):
        edit_widget = QLineEdit()
        edit_widget.setText(str(display_value))
        edit_widget.setProperty("id_nf", id_value)
        edit_widget.setProperty("campo", key)
        edit_widget.setProperty("row_idx", row_idx)
        edit_widget.setMinimumWidth(80) 
        edit_widget.setMinimumHeight(30)
        
        if key in self.CAMPOS_CNPJ:
            InputMasks.setup_cnpj_input(edit_widget)
        elif key in self.CAMPOS_DATA:
            InputMasks.setup_date_input(edit_widget)
        elif key in self.CAMPOS_MOEDA:
            InputMasks.setup_currency_input(edit_widget)
        
        edit_widget.editingFinished.connect(
            lambda w=edit_widget: self._on_cell_edited(w)
        )
        
        if self._error_cells.get((id_value, key)):
            edit_widget.setStyleSheet("""
                QLineEdit {
                    background-color: #ffe0e0;
                    border: 2px solid #ff4444;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
            """)
        
        self.table.setCellWidget(row_idx, col_idx, edit_widget)
    
    def _create_dropdown_cell(self, row_idx: int, col_idx: int, id_value: str, key: str, value: Any):
        options = TipoNotaOptions.get_options()
        
        combo = QuantumComboBox(
            items=options,
            font_size=12,
            padding="4px 6px",
            is_transparent=True,
            use_min_height=True,
            min_height=25,
            max_height=25,
            enable_scroll=False
        )
        
        normalized_value = TipoNotaOptions.normalize(str(value) if value else "")
        combo.setCurrentText(normalized_value)
        
        combo.setProperty("id_nf", id_value)
        combo.setProperty("campo", key)
        
        combo.currentTextChanged.connect(
            lambda new_val, iv=id_value, k=key: self._on_dropdown_changed(iv, k, new_val)
        )
        
        self.table.setCellWidget(row_idx, col_idx, combo)
    
    def _on_dropdown_changed(self, id_nf: str, campo: str, novo_valor: str):
        for row_data in self.data_rows:
            if str(row_data.get(self.id_column, "")) == id_nf:
                row_data[campo] = novo_valor
                break
        
        self.cell_edited.emit(id_nf, campo, novo_valor)
        self.data_changed.emit()
    
    def _on_cell_edited(self, widget: QLineEdit):
        id_nf = widget.property("id_nf")
        campo = widget.property("campo")
        row_idx = widget.property("row_idx")
        novo_valor = widget.text()
        
        if 0 <= row_idx < len(self.data_rows):
            self.data_rows[row_idx][campo] = novo_valor
        
        self.cell_edited.emit(id_nf, campo, novo_valor)
        self.data_changed.emit()
    
    def _on_checkbox_changed(self, row: int, state: int):
        self._update_header_checkbox_state()
        self._update_footer_selection_count()
        
        selected_ids = self.get_selected_ids()
        self.selection_changed.emit(selected_ids)
    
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
            self._update_footer_selection_count()
            
            selected_ids = self.get_selected_ids()
            self.selection_changed.emit(selected_ids)
    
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
        
        headers.extend([col.get('label', col.get('key', '')) for col in self.columns])
        self.table.setHorizontalHeaderLabels(headers)
    
    def _update_footer_selection_count(self):
        if not self.show_checkboxes:
            return
        
        count = len(self.get_selected_ids())
        
        if hasattr(self, 'label_selecionados'):
            self.label_selecionados.setText(f"{count} item(ns) selecionado(s)")
        
        if hasattr(self, 'btn_excluir'):
            self.btn_excluir.setEnabled(count > 0)
    
    def _on_excluir_clicked(self):
        selected_ids = self.get_selected_ids()
        if selected_ids:
            self.excluir_selecionados.emit(selected_ids)
    
    def set_cell_error(self, id_nf: str, campo: str, has_error: bool = True):
        self._error_cells[(id_nf, campo)] = has_error
        
        col_offset = 1 if self.show_checkboxes else 0
        
        for row_idx, row_data in enumerate(self.data_rows):
            if str(row_data.get(self.id_column, "")) == id_nf:
                col_idx = self._get_column_index(campo)
                if col_idx is not None:
                    actual_col_idx = col_offset + col_idx
                    widget = self.table.cellWidget(row_idx, actual_col_idx)
                    
                    if isinstance(widget, QLineEdit):
                        if has_error:
                            widget.setStyleSheet("""
                                QLineEdit {
                                    color: #000000;
                                    background-color: #ffe0e0;
                                    border: 2px solid #ff4444;
                                    border-radius: 4px;
                                    padding: 4px 8px;
                                    font-size: 12px;
                                    font-family: 'Montserrat', 'Segoe UI', Arial;
                                }
                            """)
                        else:
                            widget.setStyleSheet(f"""
                                QLineEdit {{
                                    color: #000000;
                                    background-color: #fffef0;
                                    border: 2px solid {QUANTUM_BLUE};
                                    border-radius: 4px;
                                    padding: 4px 8px;
                                    font-size: 12px;
                                    font-family: 'Montserrat', 'Segoe UI', Arial;
                                }}
                            """)
                    elif isinstance(widget, QuantumComboBox):
                        # Para QuantumComboBox, aplicar estilo de erro
                        if has_error:
                            widget.setStyleSheet("""
                                QComboBox {
                                    background-color: #ffe0e0;
                                    border: 2px solid #ff4444;
                                    border-radius: 4px;
                                    padding: 4px 6px;
                                }
                            """)
                        else:
                            widget.setStyleSheet("")  # Resetar para estilo padrão
                break
    
    def clear_all_errors(self):
        self._error_cells.clear()
        self._render_table()
    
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
        
        self._update_footer_selection_count()
    
    def _get_column_index(self, key: str) -> Optional[int]:
        for idx, col in enumerate(self.columns):
            if col.get('key') == key:
                return idx
        return None
    
    def get_data(self) -> List[Dict[str, Any]]:
        return self.data_rows.copy()
    
    def get_item_by_id(self, id_value: str) -> Optional[Dict[str, Any]]:
        for row_data in self.data_rows:
            if str(row_data.get(self.id_column, "")) == id_value:
                return row_data.copy()
        return None
    
    def get_selected_ids(self) -> List[str]:
        selected_ids = []
        if not self.show_checkboxes:
            return selected_ids
        
        for row in range(self.table.rowCount()):
            checkbox_widget = self.table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    id_value = checkbox.property("id_value")
                    if id_value:
                        selected_ids.append(id_value)
        
        return selected_ids
    
    def get_selected_data(self) -> List[Dict[str, Any]]:
        selected_ids = set(self.get_selected_ids())
        return [
            row for row in self.data_rows
            if str(row.get(self.id_column, "")) in selected_ids
        ]
    
    def remove_items_by_ids(self, ids: List[str]):
        ids_set = set(ids)
        self.data_rows = [
            row for row in self.data_rows
            if str(row.get(self.id_column, "")) not in ids_set
        ]
        self._error_cells = {
            k: v for k, v in self._error_cells.items()
            if k[0] not in ids_set
        }
        self._render_table()
        self._update_footer_selection_count()
    
    def update_item(self, id_value: str, updates: Dict[str, Any]):
        for row_data in self.data_rows:
            if str(row_data.get(self.id_column, "")) == id_value:
                row_data.update(updates)
                break
        self._render_table()
    
    def clear(self):
        self.data_rows.clear()
        self._error_cells.clear()
        self._select_all_state = False
        self.table.setRowCount(0)
        self._update_header_checkbox_text()
        self._update_footer_selection_count()
    
    def row_count(self) -> int:
        return len(self.data_rows)
    
    
    def set_pagination_info(self, current_page: int, total_pages: int, total_records: int = 0):
        self.current_page = current_page
        self.total_pages = total_pages
        self.total_records = total_records
        
        if self.is_paginated:
            if hasattr(self, 'pagination_label'):
                self.pagination_label.setText(f"{current_page}/{total_pages}")
            if hasattr(self, 'total_label'):
                self.total_label.setText(f"Total: {total_records}")
            self._update_pagination_buttons()
    
    def _update_pagination_buttons(self):
        if not self.is_paginated:
            return
        
        if hasattr(self, 'btn_previous'):
            self.btn_previous.setEnabled(self.current_page > 1)
        if hasattr(self, 'btn_next'):
            self.btn_next.setEnabled(self.current_page < self.total_pages)
    
    def _on_previous_page(self):
        if self.on_previous_page and self.current_page > 1:
            self.on_previous_page()
    
    def _on_next_page(self):
        if self.on_next_page and self.current_page < self.total_pages:
            self.on_next_page()
    
    def get_action_button(self, button_label: str) -> QPushButton | None:
        return self.action_buttons_widgets.get(button_label)


__all__ = ['EditableListView']
