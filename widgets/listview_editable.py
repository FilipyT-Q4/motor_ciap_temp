from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.config.styles import QUANTUM_BLUE, QUANTUM_BLUE_DARK
from src.utils.input_masks import InputMasks, TipoNotaOptions
from src.widgets.quantum_combobox import QuantumComboBox


class ListViewEditable(QWidget):
    cell_edited = Signal(str, str, str)  # id_nf, campo, novo_valor
    data_changed = Signal()
    selection_changed = Signal(list)  # ids selecionados
    excluir_selecionados = Signal(list)  # ids selecionados

    CAMPOS_CNPJ = ["cnpj_prestador", "cnpj_tomador"]
    CAMPOS_DATA = ["data_emissao", "data_extracao"]
    CAMPOS_MOEDA = ["valor_total_nota"]
    CAMPOS_DROPDOWN = ["tipo_nota"]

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
        stretch_columns: bool = False,
        is_paginated: bool = False,
        on_next_page: Optional[Callable] = None,
        on_previous_page: Optional[Callable] = None,
    ):
        super().__init__(parent)

        self.columns = columns or []
        self.editable_columns = editable_columns or []
        self.id_column = id_column
        self.title = title
        self.show_checkboxes = show_checkboxes
        self.show_footer = show_footer
        self.action_buttons = action_buttons or {}
        self.action_buttons_widgets: Dict[str, QPushButton] = {}
        self.stretch_columns = bool(stretch_columns)
        self.is_paginated = is_paginated
        self.on_next_page = on_next_page
        self.on_previous_page = on_previous_page

        self.current_page = 1
        self.total_pages = 1
        self.total_records = 0

        self._rows_by_id: Dict[str, Dict[str, Any]] = {}
        self._display_ids: List[str] = []
        self._selected_ids: set[str] = set()
        self.data_rows: List[Dict[str, Any]] = []

        self._error_cells: Dict[Tuple[str, str], bool] = {}
        self._select_all_state = False
        self._synthetic_id_counter = 0

        self._sort_key: Optional[str] = None
        self._sort_ascending = True
        self._sorting_enabled = True
        self._is_loading = False

        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(5)

        if self.title:
            title_label = QLabel(self.title)
            title_label.setStyleSheet(
                f"""
                QLabel {{
                    color: {QUANTUM_BLUE};
                    font-size: 14px;
                    font-weight: bold;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    padding: 5px 0;
                }}
                """
            )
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
        self.table.setSortingEnabled(False)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.setMinimumHeight(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.table.setStyleSheet(
            f"""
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
            """
        )

        total_columns = (1 if self.show_checkboxes else 0) + len(self.columns)
        self.table.setColumnCount(total_columns)

        self._apply_headers()

        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.sectionClicked.connect(self._on_header_section_clicked)
        header.setSortIndicatorShown(True)

        if self.show_checkboxes:
            self.table.setColumnWidth(0, 90)
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)

        col_offset = 1 if self.show_checkboxes else 0
        for idx, col in enumerate(self.columns):
            col_idx = col_offset + idx
            if self.stretch_columns:
                header.setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Stretch)
            else:
                header.setSectionResizeMode(col_idx, QHeaderView.ResizeMode.Interactive)
                self.table.setColumnWidth(col_idx, int(col.get("min_width", 140)))

        main_layout.addWidget(self.table)

        if self.action_buttons or self.is_paginated or self.show_footer:
            self._setup_footer(main_layout)

    def _setup_footer(self, layout: QVBoxLayout):
        footer_layout = QHBoxLayout()
        footer_layout.setSpacing(10)

        if self.show_checkboxes:
            self.label_selecionados = QLabel("0 item(ns) selecionado(s)")
            self.label_selecionados.setStyleSheet(
                """
                QLabel {
                    color: #666666;
                    font-size: 13px;
                    font-weight: bold;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    background: transparent;
                }
                """
            )
            footer_layout.addWidget(self.label_selecionados)

        if self.show_footer:
            self.btn_excluir = QPushButton("Excluir Selecionados")
            self.btn_excluir.setMinimumHeight(40)
            self.btn_excluir.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_excluir.setStyleSheet(
                """
                QPushButton {
                    background-color: #dc3545;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 13px;
                    font-weight: bold;
                    padding: 10px 25px;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    min-width: 120px;
                }
                QPushButton:hover { background-color: #c82333; }
                QPushButton:pressed { background-color: #bd2130; }
                QPushButton:disabled {
                    background-color: #cccccc;
                    color: #666666;
                }
                """
            )
            self.btn_excluir.setEnabled(False)
            self.btn_excluir.clicked.connect(self._on_excluir_clicked)
            self.action_buttons_widgets["Excluir Selecionados"] = self.btn_excluir
            footer_layout.addWidget(self.btn_excluir)

        for btn_label, btn_callback in self.action_buttons.items():
            btn = QPushButton(btn_label)
            btn.setMinimumHeight(40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"""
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
                QPushButton:hover {{ background-color: {QUANTUM_BLUE_DARK}; }}
                QPushButton:pressed {{ background-color: #1a2545; }}
                QPushButton:disabled {{
                    background-color: #cccccc;
                    color: #666666;
                }}
                """
            )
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
            self.total_label.setStyleSheet(
                """
                QLabel {
                    background-color: transparent;
                    color: #666666;
                    font-size: 13px;
                    font-weight: bold;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                }
                """
            )
            pagination_layout.addWidget(self.total_label)
            pagination_layout.addSpacing(20)

            self.btn_previous = QPushButton("<")
            self.btn_previous.setFixedSize(40, 40)
            self.btn_previous.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_previous.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {QUANTUM_BLUE};
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{ background-color: {QUANTUM_BLUE_DARK}; }}
                QPushButton:pressed {{ background-color: #1a2545; }}
                QPushButton:disabled {{
                    background-color: #cccccc;
                    color: #666666;
                }}
                """
            )
            self.btn_previous.clicked.connect(self._on_previous_page)
            pagination_layout.addWidget(self.btn_previous)

            self.pagination_label = QLabel(f"{self.current_page}/{self.total_pages}")
            self.pagination_label.setStyleSheet(
                """
                QLabel {
                    color: #333333;
                    font-size: 14px;
                    font-weight: bold;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    min-width: 60px;
                }
                """
            )
            self.pagination_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pagination_layout.addWidget(self.pagination_label)

            self.btn_next = QPushButton(">")
            self.btn_next.setFixedSize(40, 40)
            self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_next.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {QUANTUM_BLUE};
                    color: white;
                    border: none;
                    border-radius: 6px;
                    font-size: 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{ background-color: {QUANTUM_BLUE_DARK}; }}
                QPushButton:pressed {{ background-color: #1a2545; }}
                QPushButton:disabled {{
                    background-color: #cccccc;
                    color: #666666;
                }}
                """
            )
            self.btn_next.clicked.connect(self._on_next_page)
            pagination_layout.addWidget(self.btn_next)

            footer_layout.addWidget(pagination_widget)
            self._update_pagination_buttons()

        layout.addLayout(footer_layout)

    def _apply_headers(self):
        headers = []
        if self.show_checkboxes:
            headers.append("[x] Nenhum" if self._select_all_state else "[ ] Todos")
        headers.extend([col.get("label", col.get("key", "")) for col in self.columns])
        self.table.setHorizontalHeaderLabels(headers)

    def _resolve_row_id(self, row_data: Dict[str, Any], idx: int) -> str:
        raw_id = row_data.get(self.id_column)
        row_id = str(raw_id).strip() if raw_id is not None else ""
        if row_id:
            return row_id
        self._synthetic_id_counter += 1
        return f"__row_{idx}_{self._synthetic_id_counter}"

    def set_data(self, data: List[Dict[str, Any]]):
        self._rows_by_id.clear()
        self._display_ids.clear()

        for idx, raw_row in enumerate(data):
            row = raw_row.copy()
            row_id = self._resolve_row_id(row, idx)
            if row_id in self._rows_by_id:
                self._synthetic_id_counter += 1
                row_id = f"{row_id}__dup_{self._synthetic_id_counter}"
            row[self.id_column] = row_id
            self._rows_by_id[row_id] = row
            self._display_ids.append(row_id)

        self._selected_ids.intersection_update(self._rows_by_id.keys())
        self._error_cells = {
            key: value for key, value in self._error_cells.items()
            if key[0] in self._rows_by_id
        }

        if self._sort_key:
            self._sort_display_ids()

        self._render_table()

    def _sort_value(self, value: Any):
        if value is None:
            return (2, "")
        if isinstance(value, (int, float)):
            return (0, float(value))
        text = str(value).strip()
        if not text:
            return (2, "")
        numeric = text.replace(".", "").replace(",", ".")
        try:
            return (0, float(numeric))
        except Exception:
            return (1, text.lower())

    def _sort_display_ids(self):
        if not self._sort_key:
            return
        key = self._sort_key
        self._display_ids.sort(
            key=lambda row_id: self._sort_value(self._rows_by_id[row_id].get(key)),
            reverse=not self._sort_ascending
        )

    def _on_header_section_clicked(self, logical_index: int):
        if self.show_checkboxes and logical_index == 0:
            self._toggle_select_all()
            return

        if not self._sorting_enabled:
            return

        column_offset = 1 if self.show_checkboxes else 0
        col_idx = logical_index - column_offset
        if col_idx < 0 or col_idx >= len(self.columns):
            return

        sort_key = self.columns[col_idx].get("key")
        if not sort_key:
            return

        if self._sort_key == sort_key:
            self._sort_ascending = not self._sort_ascending
        else:
            self._sort_key = sort_key
            self._sort_ascending = True

        self._sort_display_ids()
        self._render_table()

        order = Qt.SortOrder.AscendingOrder if self._sort_ascending else Qt.SortOrder.DescendingOrder
        self.table.horizontalHeader().setSortIndicator(logical_index, order)

    def _toggle_select_all(self):
        self._select_all_state = not self._select_all_state
        if self._select_all_state:
            self._selected_ids = set(self._display_ids)
        else:
            self._selected_ids.clear()
        self._render_table()
        self.selection_changed.emit(self.get_selected_ids())

    def _render_table(self):
        self.table.setRowCount(len(self._display_ids))
        self.data_rows = [self._rows_by_id[row_id].copy() for row_id in self._display_ids]

        col_offset = 1 if self.show_checkboxes else 0

        for row_idx, row_id in enumerate(self._display_ids):
            row_data = self._rows_by_id[row_id]

            if self.show_checkboxes:
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

                checkbox = QCheckBox()
                checkbox.setProperty("id_value", row_id)
                checkbox.setChecked(row_id in self._selected_ids)
                checkbox.stateChanged.connect(
                    lambda state, rid=row_id: self._on_checkbox_changed(rid, state)
                )
                checkbox_layout.addWidget(checkbox)
                self.table.setCellWidget(row_idx, 0, checkbox_widget)

            for col_idx, col in enumerate(self.columns):
                key = col.get("key", "")
                value = row_data.get(key, "")
                formatter = col.get("formatter")
                display_value = str(formatter(value)) if callable(formatter) else ("" if value is None else str(value))
                actual_col = col_offset + col_idx

                if key in self.editable_columns:
                    if key in self.CAMPOS_DROPDOWN:
                        self._create_dropdown_cell(row_idx, actual_col, row_id, key, value)
                    else:
                        self._create_edit_cell(row_idx, actual_col, row_id, key, display_value)
                    continue

                item = QTableWidgetItem(display_value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                alignment = col.get("alignment")
                if alignment is not None:
                    item.setTextAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row_idx, actual_col, item)

        for row_idx in range(self.table.rowCount()):
            self.table.setRowHeight(row_idx, max(40, self.table.rowHeight(row_idx)))

        self._update_header_checkbox_state()
        self._update_footer_selection_count()
        self._apply_headers()

    def _create_edit_cell(self, row_idx: int, col_idx: int, row_id: str, key: str, display_value: str):
        edit_widget = QLineEdit(display_value)
        edit_widget.setProperty("id_nf", row_id)
        edit_widget.setProperty("campo", key)
        edit_widget.setMinimumWidth(80)
        edit_widget.setMinimumHeight(30)

        if key in self.CAMPOS_CNPJ:
            InputMasks.setup_cnpj_input(edit_widget)
        elif key in self.CAMPOS_DATA:
            InputMasks.setup_date_input(edit_widget)
        elif key in self.CAMPOS_MOEDA:
            InputMasks.setup_currency_input(edit_widget)

        edit_widget.editingFinished.connect(lambda w=edit_widget: self._on_cell_edited(w))

        if self._error_cells.get((row_id, key)):
            edit_widget.setStyleSheet(
                """
                QLineEdit {
                    background-color: #ffe0e0;
                    border: 2px solid #ff4444;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
                """
            )

        self.table.setCellWidget(row_idx, col_idx, edit_widget)

    def _create_dropdown_cell(self, row_idx: int, col_idx: int, row_id: str, key: str, value: Any):
        options = TipoNotaOptions.get_options()
        combo = QuantumComboBox(
            items=options,
            font_size=12,
            padding="4px 6px",
            is_transparent=True,
            use_min_height=True,
            min_height=25,
            max_height=25,
            enable_scroll=False,
        )
        normalized_value = TipoNotaOptions.normalize(str(value) if value else "")
        combo.setCurrentText(normalized_value)
        combo.setProperty("id_nf", row_id)
        combo.setProperty("campo", key)
        combo.currentTextChanged.connect(
            lambda new_val, rid=row_id, campo=key: self._on_dropdown_changed(rid, campo, new_val)
        )
        self.table.setCellWidget(row_idx, col_idx, combo)

    def _on_dropdown_changed(self, row_id: str, campo: str, novo_valor: str):
        row = self._rows_by_id.get(row_id)
        if row is None:
            return
        row[campo] = novo_valor
        self.cell_edited.emit(row_id, campo, novo_valor)
        self.data_changed.emit()

    def _on_cell_edited(self, widget: QLineEdit):
        row_id = str(widget.property("id_nf") or "")
        campo = str(widget.property("campo") or "")
        novo_valor = widget.text()
        row = self._rows_by_id.get(row_id)
        if row is None or not campo:
            return
        row[campo] = novo_valor
        self.cell_edited.emit(row_id, campo, novo_valor)
        self.data_changed.emit()

    def _on_checkbox_changed(self, row_id: str, state: int):
        if state == Qt.CheckState.Checked.value:
            self._selected_ids.add(row_id)
        else:
            self._selected_ids.discard(row_id)
        self._update_header_checkbox_state()
        self._update_footer_selection_count()
        self.selection_changed.emit(self.get_selected_ids())

    def _update_header_checkbox_state(self):
        if not self.show_checkboxes:
            return
        total = len(self._display_ids)
        selected = len([row_id for row_id in self._display_ids if row_id in self._selected_ids])
        self._select_all_state = total > 0 and selected == total

    def _update_footer_selection_count(self):
        count = len(self.get_selected_ids())
        if hasattr(self, "label_selecionados"):
            self.label_selecionados.setText(f"{count} item(ns) selecionado(s)")
        if hasattr(self, "btn_excluir"):
            self.btn_excluir.setEnabled(count > 0)

    def _on_excluir_clicked(self):
        selected_ids = self.get_selected_ids()
        if selected_ids:
            self.excluir_selecionados.emit(selected_ids)

    def get_selected_ids(self) -> List[str]:
        return [row_id for row_id in self._display_ids if row_id in self._selected_ids]

    def get_selected_rows(self) -> List[int]:
        selected = []
        for row_idx, row_id in enumerate(self._display_ids):
            if row_id in self._selected_ids:
                selected.append(row_idx)
        return selected

    def get_selected_data(self) -> List[Dict[str, Any]]:
        return [self._rows_by_id[row_id].copy() for row_id in self.get_selected_ids() if row_id in self._rows_by_id]

    def get_row_index_by_id(self, row_id: str) -> Optional[int]:
        try:
            return self._display_ids.index(str(row_id))
        except ValueError:
            return None

    def get_item_by_id(self, id_value: str) -> Optional[Dict[str, Any]]:
        row = self._rows_by_id.get(str(id_value))
        return row.copy() if row is not None else None

    def set_cell_error(self, id_nf: str, campo: str, has_error: bool = True):
        row_id = str(id_nf)
        key = (row_id, campo)
        if has_error:
            self._error_cells[key] = True
        else:
            self._error_cells.pop(key, None)

        row_idx = self.get_row_index_by_id(row_id)
        if row_idx is None:
            return
        col_idx = self._get_column_index(campo)
        if col_idx is None:
            return
        actual_col_idx = (1 if self.show_checkboxes else 0) + col_idx
        widget = self.table.cellWidget(row_idx, actual_col_idx)

        if isinstance(widget, QLineEdit):
            if has_error:
                widget.setStyleSheet(
                    """
                    QLineEdit {
                        color: #000000;
                        background-color: #ffe0e0;
                        border: 2px solid #ff4444;
                        border-radius: 4px;
                        padding: 4px 8px;
                        font-size: 12px;
                        font-family: 'Montserrat', 'Segoe UI', Arial;
                    }
                    """
                )
            else:
                widget.setStyleSheet(
                    f"""
                    QLineEdit {{
                        color: #000000;
                        background-color: #fffef0;
                        border: 2px solid {QUANTUM_BLUE};
                        border-radius: 4px;
                        padding: 4px 8px;
                        font-size: 12px;
                        font-family: 'Montserrat', 'Segoe UI', Arial;
                    }}
                    """
                )
        elif isinstance(widget, QuantumComboBox):
            widget.setStyleSheet(
                """
                QComboBox {
                    background-color: #ffe0e0;
                    border: 2px solid #ff4444;
                    border-radius: 4px;
                    padding: 4px 6px;
                }
                """
                if has_error else ""
            )

    def clear_all_errors(self):
        self._error_cells.clear()
        self._render_table()

    def clear_selection(self):
        self._selected_ids.clear()
        self._select_all_state = False
        self._render_table()
        self.selection_changed.emit([])

    def remove_items_by_ids(self, ids: List[str]):
        ids_set = {str(i) for i in ids}
        for row_id in list(ids_set):
            self._rows_by_id.pop(row_id, None)
        self._display_ids = [row_id for row_id in self._display_ids if row_id not in ids_set]
        self._selected_ids = {row_id for row_id in self._selected_ids if row_id not in ids_set}
        self._error_cells = {
            key: value for key, value in self._error_cells.items()
            if key[0] not in ids_set
        }
        self._render_table()

    def update_item(self, id_value: str, updates: Dict[str, Any]):
        row_id = str(id_value)
        row = self._rows_by_id.get(row_id)
        if row is None:
            return
        row.update(updates)
        self._render_table()

    def get_data(self) -> List[Dict[str, Any]]:
        return [self._rows_by_id[row_id].copy() for row_id in self._display_ids]

    def row_count(self) -> int:
        return len(self._display_ids)

    def clear(self):
        self._rows_by_id.clear()
        self._display_ids.clear()
        self._selected_ids.clear()
        self._error_cells.clear()
        self._select_all_state = False
        self.table.setRowCount(0)
        self.data_rows = []
        self._apply_headers()
        self._update_footer_selection_count()

    def _get_column_index(self, key: str) -> Optional[int]:
        for idx, col in enumerate(self.columns):
            if col.get("key") == key:
                return idx
        return None

    def set_pagination_info(self, current_page: int, total_pages: int, total_records: int = 0):
        self.current_page = current_page
        self.total_pages = total_pages
        self.total_records = total_records
        if self.is_paginated:
            if hasattr(self, "pagination_label"):
                self.pagination_label.setText(f"{current_page}/{total_pages}")
            if hasattr(self, "total_label"):
                self.total_label.setText(f"Total: {total_records}")
            self._update_pagination_buttons()

    def _update_pagination_buttons(self):
        if not self.is_paginated:
            return
        if hasattr(self, "btn_previous"):
            self.btn_previous.setEnabled(self.current_page > 1 and not self._is_loading)
        if hasattr(self, "btn_next"):
            self.btn_next.setEnabled(self.current_page < self.total_pages and not self._is_loading)

    def _on_previous_page(self):
        if self.on_previous_page and self.current_page > 1 and not self._is_loading:
            self.on_previous_page()

    def _on_next_page(self):
        if self.on_next_page and self.current_page < self.total_pages and not self._is_loading:
            self.on_next_page()

    def get_action_button(self, button_label: str) -> QPushButton | None:
        return self.action_buttons_widgets.get(button_label)

    def set_sorting_enabled(self, enabled: bool):
        self._sorting_enabled = enabled

    def set_loading(self, loading: bool = True):
        self._is_loading = loading
        self.table.setEnabled(not loading)
        for btn in self.action_buttons_widgets.values():
            btn.setEnabled(not loading)
        self._update_pagination_buttons()

    def is_loading(self) -> bool:
        return self._is_loading


__all__ = ["ListViewEditable"]
