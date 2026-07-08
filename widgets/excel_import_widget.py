from typing import List, Tuple, Callable, Optional, Any, Dict
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFileDialog,
    QComboBox, QLineEdit, QSizePolicy, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Signal, QThread, Qt, QEvent
from PySide6.QtGui import QIntValidator

from src.widgets.quantum_message_box import QuantumMessageBox
from src.widgets.quantum_button import QuantumButton
from src.widgets.quantum_page_header import QuantumPageHeader
from src.widgets.quantum_scroll_area import QuantumScrollArea, apply_quantum_scrollbar

CAMPO_INFO_COMPLEMENTAR = "__informacoes_complementares__"
PREFIXO_COLUNA_INFO_COMPLEMENTAR = "__coluna_excel_info_complementar__::"


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event):
        event.ignore()


class CarregarExcelWorker(QThread):
    finished = Signal(object)
    error = Signal(str)
    
    def __init__(self, caminho_arquivo: str, linha_cabecalho: int = 0, aba: str = ""):
        super().__init__()
        self.caminho_arquivo = caminho_arquivo
        self.linha_cabecalho = linha_cabecalho
        self.aba = aba
    
    def run(self):
        try:
            import pandas as pd
            
            excel_file = pd.ExcelFile(self.caminho_arquivo)
            abas = [str(aba) for aba in excel_file.sheet_names]
            
            aba_selecionada = self.aba if self.aba else abas[0]
            
            df = pd.read_excel(
                self.caminho_arquivo, 
                sheet_name=aba_selecionada, 
                header=self.linha_cabecalho, 
                nrows=0
            )
            headers = [str(col) for col in df.columns]
            
            self.finished.emit({
                "abas": abas,
                "headers": headers,
                "aba_selecionada": aba_selecionada,
                "caminho": self.caminho_arquivo
            })
        except Exception as e:
            self.error.emit(str(e))


class ProcessarDadosWorker(QThread):
    finished = Signal(object)
    error = Signal(str)
    progress = Signal(int, int)
    
    def __init__(
        self, 
        caminho_arquivo: str, 
        aba: str, 
        linha_inicial: int, 
        mapeamento: Dict[str, str],
        callback_processar: Optional[Callable] = None
    ):
        super().__init__()
        self.caminho_arquivo = caminho_arquivo
        self.aba = aba
        self.linha_inicial = linha_inicial
        self.mapeamento = mapeamento
        self.callback_processar = callback_processar
    
    def run(self):
        try:
            import pandas as pd
            
            df = pd.read_excel(
                self.caminho_arquivo, 
                sheet_name=self.aba, 
                header=self.linha_inicial - 1,  
                dtype=str
            )
            
            original_headers = {
                str(c).strip().lower(): str(c).strip()
                for c in list(df.columns)
            }
            df.columns = [str(c).strip().lower() for c in df.columns]
            
            df = df.dropna(how="all")
            
            mapeamento_normalizado = {k.strip().lower(): v for k, v in self.mapeamento.items()}
            colunas_renomeadas = []
            colunas_complementares: Dict[str, str] = {}
            for coluna in list(df.columns):
                destino = mapeamento_normalizado.get(coluna)
                if destino == CAMPO_INFO_COMPLEMENTAR:
                    header_original = original_headers.get(coluna, coluna)
                    novo_nome = f"{PREFIXO_COLUNA_INFO_COMPLEMENTAR}{header_original}"
                    colunas_renomeadas.append(novo_nome)
                    colunas_complementares[novo_nome] = header_original
                elif destino:
                    colunas_renomeadas.append(destino)
                else:
                    colunas_renomeadas.append(coluna)
            df.columns = colunas_renomeadas
            df.attrs["colunas_complementares"] = dict(colunas_complementares)
            df.attrs["mapeamento_excel"] = dict(self.mapeamento)
            
            if self.callback_processar:
                resultado = self.callback_processar(df, self.progress.emit)
                self.finished.emit(resultado)
            else:
                self.finished.emit({
                    "dataframe": df,
                    "total_linhas": len(df)
                })
                
        except Exception as e:
            self.error.emit(str(e))


class MapeamentoColunaWidget(QWidget):
    mapeamento_changed = Signal(bool)
    
    def __init__(
        self, 
        campos_destino: List[Tuple[str, str]] = None, # type: ignore
        campos_obrigatorios: List[str] = None, # type: ignore
        parent=None
    ):
        super().__init__(parent)
        
        self._campos_destino = campos_destino or [
            ("", "-- Ignorar --"),
        ]
        self._campos_obrigatorios = set(campos_obrigatorios or [])
        self._campos_repetiveis = {CAMPO_INFO_COMPLEMENTAR}
        
        self._colunas_excel: List[str] = []
        self._mapeamento_combos: Dict[int, QComboBox] = {}
        self._campos_usados: set = set()
        
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        
        self.titulo_label = QLabel("Mapeamento de Colunas")
        self.titulo_label.setStyleSheet("""
            QLabel {
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 14px;
                font-weight: bold;
                color: #333;
            }
        """)
        layout.addWidget(self.titulo_label)
        
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(2)
        self.tabela.setHorizontalHeaderLabels(["Coluna do Excel", "Campo de Destino"])
        self.tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.tabela.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.tabela.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabela.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabela.setMinimumHeight(260)
        self.tabela.setStyleSheet("""
            QTableWidget {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                gridline-color: #e0e0e0;
                background-color: white;
            }
            QTableWidget::item {
                padding: 8px;
                color: black;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                padding: 10px;
                border: none;
                border-bottom: 1px solid #e0e0e0;
                font-family: 'Montserrat';
                font-weight: bold;
                color: black;
            }
        """)
        apply_quantum_scrollbar(self.tabela)
        layout.addWidget(self.tabela, 1)
    
    def set_campos_destino(self, campos: List[Tuple[str, str]], obrigatorios: List[str] = None): # type: ignore
        self._campos_destino = campos
        if obrigatorios:
            self._campos_obrigatorios = set(obrigatorios)
        self._campos_usados.clear()
        if self._colunas_excel:
            self._popular_tabela()
    
    def set_colunas(self, colunas: List[str]):
        self._colunas_excel = colunas
        self._campos_usados.clear()
        self._popular_tabela()
    
    def _popular_tabela(self):
        self.tabela.setRowCount(len(self._colunas_excel))
        self._mapeamento_combos.clear()
        
        for row, coluna in enumerate(self._colunas_excel):
            item = QTableWidgetItem(coluna)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tabela.setItem(row, 0, item)
            
            combo = NoWheelComboBox()
            combo.setMinimumHeight(30)
            combo.setStyleSheet("""
                QComboBox {
                    font-family: 'Montserrat';
                    font-size: 13px;
                    color: black;
                    background-color: white;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
                QComboBox:focus {
                    border: 1px solid #1E3A5F;
                }
                QComboBox QAbstractItemView {
                    color: black;
                    background-color: white;
                    selection-background-color: #1E3A5F;
                    selection-color: white;
                }
            """)
            self._atualizar_opcoes_combo(combo)
            combo.currentIndexChanged.connect(lambda idx, r=row: self._on_mapeamento_changed(r))
            self.tabela.setCellWidget(row, 1, combo)
            self._mapeamento_combos[row] = combo
        
        self.tabela.resizeRowsToContents()
    
    def _atualizar_opcoes_combo(self, combo: QComboBox, valor_atual: str = ""):
        combo.blockSignals(True)
        combo.clear()
        
        for valor, label in self._campos_destino:
            if (
                valor == ""
                or valor in self._campos_repetiveis
                or valor not in self._campos_usados
                or valor == valor_atual
            ):
                combo.addItem(label, valor)
        
        if valor_atual:
            index = combo.findData(valor_atual)
            if index >= 0:
                combo.setCurrentIndex(index)
        
        combo.blockSignals(False)
    
    def _on_mapeamento_changed(self, row: int):
        self._campos_usados.clear()
        
        for r, combo in self._mapeamento_combos.items():
            valor = combo.currentData()
            if valor and valor not in self._campos_repetiveis:
                self._campos_usados.add(valor)
        
        for r, combo in self._mapeamento_combos.items():
            valor_atual = combo.currentData() or ""
            self._atualizar_opcoes_combo(combo, valor_atual)
        
        pode_prosseguir = self._campos_obrigatorios.issubset(self._campos_usados)
        self.mapeamento_changed.emit(pode_prosseguir)
    
    def get_mapeamento(self) -> Dict[str, str]:
        mapeamento = {}
        for row, combo in self._mapeamento_combos.items():
            campo = combo.currentData()
            if campo:
                coluna_excel = self._colunas_excel[row]
                mapeamento[coluna_excel] = campo
        return mapeamento
    
    def pode_prosseguir(self) -> bool:
        return self._campos_obrigatorios.issubset(self._campos_usados)
    
    def get_campos_faltantes(self) -> List[str]:
        return list(self._campos_obrigatorios - self._campos_usados)
    
    def reset(self):
        self.tabela.setRowCount(0)
        self._mapeamento_combos.clear()
        self._campos_usados.clear()
        self._colunas_excel.clear()


class ExcelImportWidget(QWidget):
    voltar_clicked = Signal()
    importacao_concluida = Signal(object)
    importacao_erro = Signal(str)
    
    def __init__(
        self,
        titulo: str = "Importar Excel",
        campos_destino: List[Tuple[str, str]] = None, # type: ignore
        campos_obrigatorios: List[str] = None, # type: ignore
        callback_processar: Callable = None, # type: ignore
        mostrar_voltar: bool = True,
        mostrar_botao_processar: bool = True,
        mostrar_botao_limpar: bool = True,
        parent=None
    ):
        super().__init__(parent)
        
        self._titulo = titulo
        self._campos_destino = campos_destino or [("", "-- Ignorar --")]
        self._campos_obrigatorios = campos_obrigatorios or []
        self._callback_processar = callback_processar
        self._mostrar_voltar = mostrar_voltar
        self._mostrar_botao_processar = bool(mostrar_botao_processar)
        self._mostrar_botao_limpar = bool(mostrar_botao_limpar)
        
        self._caminho_arquivo: str = ""
        self._worker: Optional[QThread] = None
        
        self.setStyleSheet("background-color: white;")
        self._setup_ui()
    
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(21, 15, 21, 21)
        main_layout.setSpacing(20)
        
        header_actions = self._create_header_actions()
        self.header = QuantumPageHeader(
            self._titulo, 
            mostrar_voltar=self._mostrar_voltar, 
            widget_actions=header_actions
        )
        self.header.voltar_clicked.connect(self._on_voltar)
        main_layout.addWidget(self.header)
        
        self.mapeamento_widget = MapeamentoColunaWidget(
            campos_destino=self._campos_destino,
            campos_obrigatorios=self._campos_obrigatorios
        )
        self.mapeamento_widget.mapeamento_changed.connect(self._on_mapeamento_changed)
        self.mapeamento_scroll = QuantumScrollArea(
            self,
            horizontal_policy=Qt.ScrollBarPolicy.ScrollBarAsNeeded,
            vertical_policy=Qt.ScrollBarPolicy.ScrollBarAsNeeded,
        )
        self.mapeamento_scroll.setWidget(self.mapeamento_widget)
        self.mapeamento_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(self.mapeamento_scroll, 1)
        
        self._botoes_layout = QHBoxLayout()
        self._botoes_layout.setSpacing(10)
        
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("""
            QLabel {
                font-family: 'Montserrat'; 
                font-size: 12px; 
                color: #666;
            }
        """)
        self._botoes_layout.addStretch()
        self._botoes_layout.addWidget(self.status_label, 0, Qt.AlignmentFlag.AlignVCenter)
        
        self.btn_limpar = QuantumButton.infoSecondary("Limpar Selecoes", disable_min_size=False)
        self.btn_limpar.setMinimumHeight(40)
        self.btn_limpar.clicked.connect(self._on_limpar)
        self._botoes_layout.addWidget(self.btn_limpar)
        self.btn_limpar.setVisible(self._mostrar_botao_limpar)
        
        self.btn_processar = QuantumButton.info("Processar", disable_min_size=False)
        self.btn_processar.setMinimumHeight(40)
        self.btn_processar.clicked.connect(self._on_processar)
        self.btn_processar.setEnabled(False)
        self._botoes_layout.addWidget(self.btn_processar)
        self.btn_processar.setVisible(self._mostrar_botao_processar)
        
        main_layout.addLayout(self._botoes_layout, 0)

        self._left_action_widget: Optional[QWidget] = None

    def set_left_action_widget(self, widget: Optional[QWidget]):
        if self._left_action_widget is not None:
            self._botoes_layout.removeWidget(self._left_action_widget)
            self._left_action_widget.setParent(None)
            self._left_action_widget = None

        if widget is None:
            return

        self._left_action_widget = widget
        self._botoes_layout.insertWidget(0, widget, 0, Qt.AlignmentFlag.AlignVCenter)
    
    def _create_header_actions(self) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        self.btn_carregar = QuantumButton.info("Carregar Excel", disable_min_size=True)
        self.btn_carregar.setMinimumHeight(35)
        self.btn_carregar.setMaximumHeight(35)
        self.btn_carregar.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.btn_carregar.clicked.connect(self._on_carregar_excel)
        layout.addWidget(self.btn_carregar, 0, Qt.AlignmentFlag.AlignBottom)
        
        aba_container = QWidget()
        aba_container.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        aba_layout = QVBoxLayout(aba_container)
        aba_layout.setContentsMargins(0, 0, 0, 0)
        aba_layout.setSpacing(2)
        
        aba_label = QLabel("Aba:")
        aba_label.setStyleSheet("font-family: 'Montserrat'; font-size: 11px; color: #666;")
        aba_layout.addWidget(aba_label)
        
        self.combo_aba = NoWheelComboBox()
        self.combo_aba.setMaximumWidth(200)
        self.combo_aba.setMinimumHeight(35)
        self.combo_aba.setMaximumHeight(35)
        self.combo_aba.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.combo_aba.setStyleSheet("""
            QComboBox {
                font-family: 'Montserrat';
                font-size: 13px;
                color: black;
                background-color: white;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QComboBox:focus {
                border: 1px solid #1E3A5F;
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }
            QComboBox QAbstractItemView {
                color: black;
                background-color: white;
                selection-background-color: #1E3A5F;
                selection-color: white;
            }
        """)
        self.combo_aba.currentIndexChanged.connect(self._on_aba_changed)
        aba_layout.addWidget(self.combo_aba)
        layout.addWidget(aba_container, 0, Qt.AlignmentFlag.AlignVCenter)
        
        linha_container = QWidget()
        linha_container.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        linha_layout = QVBoxLayout(linha_container)
        linha_layout.setContentsMargins(0, 0, 0, 0)
        linha_layout.setSpacing(2)
        
        linha_label = QLabel("Linha inicial:")
        linha_label.setStyleSheet("font-family: 'Montserrat'; font-size: 11px; color: #666;")
        linha_layout.addWidget(linha_label)
        
        self.input_linha = QLineEdit()
        self.input_linha.setText("1")
        self.input_linha.setValidator(QIntValidator(1, 9999))
        self.input_linha.setMaximumWidth(80)
        self.input_linha.setMinimumHeight(35)
        self.input_linha.setMaximumHeight(35)
        self.input_linha.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.input_linha.setStyleSheet("""
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px 10px;
                font-family: 'Montserrat';
                font-size: 13px;
                color: black;
                background-color: white;
            }
            QLineEdit:focus {
                border: 1px solid #1E3A5F;
            }
        """)
        linha_layout.addWidget(self.input_linha)
        layout.addWidget(linha_container, 0, Qt.AlignmentFlag.AlignVCenter)
        
        self.btn_padronizar = QuantumButton.info("Padronizar", disable_min_size=True)
        self.btn_padronizar.setMinimumHeight(35)
        self.btn_padronizar.setMaximumHeight(35)
        self.btn_padronizar.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.btn_padronizar.clicked.connect(self._on_padronizar)
        self.btn_padronizar.setEnabled(False)
        layout.addWidget(self.btn_padronizar, 0, Qt.AlignmentFlag.AlignBottom)
        
        layout.addStretch()
        
        return container
    
    def _on_voltar(self):
        self.voltar_clicked.emit()
    
    def _on_carregar_excel(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Arquivo Excel",
            "",
            "Arquivos Excel (*.xlsx *.xls);;Todos os Arquivos (*.*)"
        )
        
        if not caminho:
            return
        
        self._caminho_arquivo = caminho
        self._set_loading(True)
        self.status_label.setText("Carregando arquivo...")
        
        self._worker = CarregarExcelWorker(caminho)
        self._worker.finished.connect(self._on_excel_carregado)
        self._worker.error.connect(self._on_erro_carregar)
        self._worker.start()
    
    def _on_excel_carregado(self, resultado: dict):
        self._set_loading(False)
        
        abas = resultado.get("abas", [])
        self.combo_aba.clear()
        self.combo_aba.addItems(abas)
        if abas:
            self.combo_aba.setCurrentIndex(0)
            self.btn_padronizar.setEnabled(True)
        
        self.mapeamento_widget.reset()
        self.btn_processar.setEnabled(False)
        
        self.status_label.setText(f"Arquivo carregado: {len(abas)} aba(s) encontrada(s)")
    
    def _on_erro_carregar(self, erro: str):
        self._set_loading(False)
        self.status_label.setText("")
        QuantumMessageBox.error(self, "Erro ao Carregar", erro)
        self.importacao_erro.emit(erro)
    
    def _on_aba_changed(self, index: int):
        self.mapeamento_widget.reset()
        self.btn_processar.setEnabled(False)
    
    def _on_padronizar(self):
        if not self._caminho_arquivo:
            return
        
        nome_aba = self.combo_aba.currentText()
        linha_header = int(self.input_linha.text() or "1") - 1  # 0-indexed
        
        self._set_loading(True)
        self.status_label.setText("Carregando colunas...")
        
        self._worker = CarregarExcelWorker(
            self._caminho_arquivo, 
            linha_cabecalho=linha_header,
            aba=nome_aba
        )
        self._worker.finished.connect(self._on_headers_carregados)
        self._worker.error.connect(self._on_erro_carregar)
        self._worker.start()
    
    def _on_headers_carregados(self, resultado: dict):
        self._set_loading(False)
        
        headers = resultado.get("headers", [])
        self.mapeamento_widget.set_colunas(headers)
        
        self.status_label.setText(
            f"{len(headers)} coluna(s) encontrada(s). "
            "Mapeie os campos e continue."
        )
    
    def _on_mapeamento_changed(self, pode_prosseguir: bool):
        self.btn_processar.setEnabled(pode_prosseguir)
        
        if pode_prosseguir:
            self.status_label.setText("Mapeamento valido. Continue para revisar os dados.")
        else:
            campos_faltantes = self.mapeamento_widget.get_campos_faltantes()
            if campos_faltantes:
                self.status_label.setText(
                    f"Mapeie os campos obrigatorios: {', '.join(campos_faltantes)}"
                )
    
    def _on_limpar(self):
        self.mapeamento_widget.reset()
        self.btn_processar.setEnabled(False)
        self.status_label.setText("Mapeamento limpo. Configure novamente para continuar.")
    
    def _on_processar(self):
        if not self._caminho_arquivo:
            return
        
        mapeamento = self.mapeamento_widget.get_mapeamento()
        nome_aba = self.combo_aba.currentText()
        linha_dados = int(self.input_linha.text() or "1")
        
        self._set_loading(True)
        self.status_label.setText("Processando dados...")
        
        self._worker = ProcessarDadosWorker(
            self._caminho_arquivo,
            nome_aba,
            linha_dados,
            mapeamento,
            self._callback_processar
        )
        self._worker.finished.connect(self._on_dados_processados)
        self._worker.error.connect(self._on_erro_processar)
        self._worker.start()

    def processar(self) -> bool:
        if not self._caminho_arquivo:
            self.status_label.setText("Carregue um arquivo Excel antes de continuar.")
            return False
        if not self.mapeamento_widget.pode_prosseguir():
            campos_faltantes = self.mapeamento_widget.get_campos_faltantes()
            if campos_faltantes:
                self.status_label.setText(
                    f"Mapeie os campos obrigatorios: {', '.join(campos_faltantes)}"
                )
            return False
        self._on_processar()
        return True

    def limpar_selecoes(self):
        self._on_limpar()
    
    def _on_dados_processados(self, resultado):
        self._set_loading(False)
        self.status_label.setText("Processamento concluído!")
        self.importacao_concluida.emit(resultado)
    
    def _on_erro_processar(self, erro: str):
        self._set_loading(False)
        self.status_label.setText("")
        QuantumMessageBox.error(self, "Erro ao Processar", erro)
        self.importacao_erro.emit(erro)
    
    def _set_loading(self, loading: bool):
        self.header.set_loading(loading)
        self.btn_carregar.setEnabled(not loading)
        self.combo_aba.setEnabled(not loading)
        self.input_linha.setEnabled(not loading)
        self.btn_padronizar.setEnabled(not loading and self.combo_aba.count() > 0)
        self.btn_processar.setEnabled(
            not loading and self.mapeamento_widget.pode_prosseguir()
        )
        self.btn_limpar.setEnabled(not loading)
    
    def get_caminho_arquivo(self) -> str:
        return self._caminho_arquivo
    
    def get_mapeamento(self) -> Dict[str, str]:
        return self.mapeamento_widget.get_mapeamento()
    
    def reset(self):
        self._caminho_arquivo = ""
        self.combo_aba.clear()
        self.input_linha.setText("1")
        self.mapeamento_widget.reset()
        self.btn_padronizar.setEnabled(False)
        self.btn_processar.setEnabled(False)
        self.status_label.setText("")


__all__ = [
    'ExcelImportWidget',
    'MapeamentoColunaWidget',
    'CarregarExcelWorker',
    'ProcessarDadosWorker'
]
