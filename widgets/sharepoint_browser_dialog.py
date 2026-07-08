from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from PySide6.QtCore import QSize, QThreadPool, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFrame,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.config.logger import get_logger
from src.config.styles import QUANTUM_BLUE, QUANTUM_BLUE_DARK, QUANTUM_BLUE_HOVER, QUANTUM_CARD
from src.microsoft.Controller.microsoft_controller import MicrosoftIntegrationController
from src.utils.logging_config import LogCategory
from src.utils.session_validator import get_user_id
from src.widgets.database_worker import DatabaseWorker
from src.widgets.quantum_help_icon import QuantumHelpIconButton
from src.widgets.quantum_message_box import QuantumMessageBox

try:
    import qtawesome as qta
except Exception:  # pragma: no cover
    qta = None


class SharePointBrowserDialog(QDialog):
    MAX_FILES_PER_UPLOAD = 10

    def __init__(
        self,
        parent=None,
        *,
        title: str = "Vincular documentos Microsoft",
        description: Optional[str] = None,
        max_files: Optional[int] = None,
        allowed_extensions: Optional[List[str]] = None,
        allowed_mime_types: Optional[List[str]] = None,
        allowed_sources: Optional[List[str]] = None,
        initial_source: str = "onedrive",
        helper_tooltip_text: Optional[str] = None,
        helper_tooltip_title: Optional[str] = None,
    ):
        super().__init__(parent)

        self._dialog_id = uuid4()
        self._logger = get_logger(
            category=LogCategory.SYSTEM,
            stage="sharepoint_browser_dialog",
            tag="SharePointBrowserDialog",
            id=self._dialog_id,
        )

        self._controller = MicrosoftIntegrationController()
        self._thread_pool = QThreadPool.globalInstance()
        self._worker: Optional[DatabaseWorker] = None
        self._worker_context: Dict[str, Any] = {}

        self._user_id = get_user_id()
        self._allowed_sources = self._normalizar_allowed_sources(allowed_sources)
        initial_source_norm = str(initial_source or "").strip().lower()
        if initial_source_norm not in self._allowed_sources:
            initial_source_norm = self._allowed_sources[0]
        self._current_source = initial_source_norm
        self._current_site: Optional[Dict[str, Any]] = None
        self._current_drive: Optional[Dict[str, Any]] = None
        self._breadcrumbs: List[Dict[str, Optional[str]]] = [{"nome": "Raiz", "item_id": None}]
        self._next_cursor: Optional[str] = None
        self._updating_tree_checks = False
        self._selected_items: Dict[Tuple[str, str], Dict[str, Any]] = {}

        self._sites_cache: List[Dict[str, Any]] = []
        self._documents_loading = False
        self.documentos_selecionados: List[Dict[str, Any]] = []
        self._dialog_title = str(title or "Vincular documentos Microsoft")
        self._dialog_description = (
            description
            or "Navegue por OneDrive ou SharePoint, selecione arquivos/pastas e clique em "
            "'Carregar Selecionados' para resolver os documentos."
        )
        self._max_files = int(max_files) if max_files and int(max_files) > 0 else None
        self._allowed_extensions = {
            f".{str(ext).strip().lower().lstrip('.')}"
            for ext in (allowed_extensions or [])
            if str(ext).strip()
        }
        self._allowed_mime_types = {
            str(mime).strip().lower()
            for mime in (allowed_mime_types or [])
            if str(mime).strip()
        }
        self._helper_tooltip_text = str(helper_tooltip_text or "").strip()
        self._helper_tooltip_title = str(helper_tooltip_title or "").strip() or None

        self.setWindowTitle(self._dialog_title)
        self.setModal(True)
        self._apply_responsive_geometry()
        self._aplicar_estilo_cores_fixas()

        self._setup_ui()
        self._set_selector_visible(False)
        self._sync_source_ui()
        self._update_sharepoint_panel_visibility()
        self._update_selected_counter()
        self._update_breadcrumb_ui()
        if self._current_source == "sharepoint":
            self.status_label.setText("Selecione um site SharePoint para continuar.")
            self._buscar_sites_sharepoint()
            self._update_content_visibility()
        else:
            self._carregar_contexto_onedrive()

    @staticmethod
    def _normalizar_allowed_sources(allowed_sources: Optional[List[str]]) -> List[str]:
        fontes: List[str] = []
        for source in allowed_sources or ["onedrive", "sharepoint"]:
            source_norm = str(source or "").strip().lower()
            if source_norm in {"onedrive", "sharepoint"} and source_norm not in fontes:
                fontes.append(source_norm)
        return fontes or ["onedrive", "sharepoint"]

    def _apply_responsive_geometry(self) -> None:
        base_width = 1160
        base_height = 760

        screen = self.screen() or QGuiApplication.primaryScreen()
        if screen is None:
            self.setMinimumSize(760, 520)
            self.resize(base_width, base_height)
            return

        available = screen.availableGeometry()
        max_width = max(640, int(available.width() * 0.95))
        max_height = max(500, int(available.height() * 0.95))

        min_width = min(760, max_width)
        min_height = min(520, max_height)
        self.setMinimumSize(min_width, min_height)
        self.setMaximumSize(max_width, max_height)
        self.resize(min(base_width, max_width), min(base_height, max_height))

    def _aplicar_estilo_cores_fixas(self) -> None:
        self.setStyleSheet(
            f"""
            QDialog {{
                background-color: #EEF2FA;
                color: #1F2C4C;
            }}
            QFrame#dialogHeader {{
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #FFFFFF,
                    stop: 1 #F3F7FF
                );
                border: 1px solid #DCE5F6;
                border-radius: 12px;
            }}
            QLabel#dialogTitle {{
                color: #1E3D73;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 20px;
                font-weight: 700;
                background: transparent;
            }}
            QLabel#dialogSubtitle {{
                color: #4D5F82;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                background: transparent;
            }}
            QLabel#dialogStatus {{
                color: #3B4E73;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }}
            QFrame#selectorPanel,
            QFrame#mainPanel {{
                background-color: #FFFFFF;
                border: 1px solid #D3DEF1;
                border-radius: 12px;
            }}
            QLabel#sectionTitle {{
                color: #1F2C4C;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 700;
                background: transparent;
            }}
            QListWidget#sourceList,
            QListWidget#siteList,
            QComboBox#driveCombo,
            QLineEdit#siteSearch {{
                background-color: #FFFFFF;
                color: #1F2C4C;
                border: 1px solid #C8D6ED;
                border-radius: 8px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                selection-background-color: {QUANTUM_BLUE};
                selection-color: #FFFFFF;
            }}
            QComboBox#driveCombo {{
                color: #000000;
            }}
            QComboBox#driveCombo QAbstractItemView {{
                color: #000000;
                background-color: #FFFFFF;
                selection-color: #FFFFFF;
                selection-background-color: {QUANTUM_BLUE};
            }}
            QListWidget#sourceList::item {{
                min-height: 36px;
                padding: 6px 12px;
                border: 1px solid #C8D6ED;
                border-radius: 8px;
                margin: 2px;
                color: #1F2C4C;
                background-color: #FFFFFF;
            }}
            QListWidget#sourceList::item:selected {{
                color: #FFFFFF;
                background-color: {QUANTUM_BLUE};
                border: 1px solid {QUANTUM_BLUE};
            }}
            QListWidget#siteList::item {{
                padding: 8px 10px;
                border-bottom: 1px solid #EDF2FB;
            }}
            QListWidget#siteList::item:selected {{
                color: #FFFFFF;
                background-color: {QUANTUM_BLUE};
            }}
            QPushButton#primaryActionButton {{
                background-color: #FFFFFF;
                color: #000000;
                border: 1px solid #BED0EE;
                border-radius: 9px;
                padding: 8px 14px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 700;
                text-align: left;
            }}
            QPushButton#primaryActionButton:hover {{
                background-color: #F1F6FF;
            }}
            QPushButton#primaryActionButton:pressed {{
                background-color: #E4EEFF;
            }}
            QPushButton#secondaryActionButton {{
                background-color: #FFFFFF;
                color: #000000;
                border: 1px solid #BED0EE;
                border-radius: 9px;
                padding: 8px 14px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 700;
                text-align: left;
            }}
            QPushButton#secondaryActionButton:hover {{
                background-color: #F1F6FF;
            }}
            QPushButton#secondaryActionButton:pressed {{
                background-color: #E4EEFF;
            }}
            QPushButton#iconActionButton {{
                background-color: #FFFFFF;
                color: {QUANTUM_BLUE_DARK};
                border: 1px solid #BED0EE;
                border-radius: 9px;
                padding: 0px;
                text-align: center;
            }}
            QPushButton#iconActionButton:hover {{
                background-color: #F1F6FF;
            }}
            QPushButton#iconActionButton:pressed {{
                background-color: #E4EEFF;
            }}
            QLabel#sourceBadge {{
                background-color: #E9F0FF;
                color: #1D4D9A;
                border: 1px solid #C6D8F7;
                border-radius: 10px;
                padding: 4px 10px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 700;
            }}
            QLabel#selectedCounter {{
                color: #3B4E73;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }}
            QPushButton#breadcrumbButton {{
                background-color: {QUANTUM_CARD};
                color: #20355F;
                border: 1px solid #C9D8F1;
                border-radius: 8px;
                padding: 4px 10px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#breadcrumbButton:hover {{
                background-color: #EAF1FF;
                border-color: #ABC2E9;
            }}
            QLabel#documentsLoading {{
                color: #2A487D;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
                font-weight: 700;
                background: #ECF3FF;
                border: 1px solid #C8D6ED;
                border-radius: 8px;
                padding: 8px 10px;
            }}
            """
        )

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        header = QFrame()
        header.setObjectName("dialogHeader")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(14, 12, 14, 12)
        header_layout.setSpacing(5)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(8)

        title = QLabel(self._dialog_title)
        title.setObjectName("dialogTitle")
        title_row.addWidget(title)

        if self._helper_tooltip_text:
            title_row.addWidget(
                QuantumHelpIconButton(
                    self._helper_tooltip_text,
                    header,
                    tooltip_title=self._helper_tooltip_title,
                    icon_name="fa5s.question-circle",
                    icon_color=QUANTUM_BLUE_DARK,
                    icon_size=12,
                    button_size=22,
                    background_color="#F2F6FF",
                    hover_background_color="#E7EFFF",
                    border_color="#C7D6EF",
                    tooltip_position="right",
                    trigger="hover",
                ),
                0,
                Qt.AlignmentFlag.AlignTop,
            )
        title_row.addStretch()
        header_layout.addLayout(title_row)

        subtitle = QLabel(self._dialog_description)
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        header_layout.addWidget(subtitle)

        self.status_label = QLabel("Preparando navegador Microsoft...")
        self.status_label.setObjectName("dialogStatus")
        header_layout.addWidget(self.status_label)
        root.addWidget(header)

        self.selector_panel = self._build_selector_panel()
        self.selector_panel.setVisible(False)

        root.addWidget(self._build_right_panel(), 1)

        footer = QHBoxLayout()
        footer.addStretch()

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setObjectName("secondaryActionButton")
        self.btn_cancel.clicked.connect(self.reject)
        self._set_button_text(self.btn_cancel, "Cancelar")
        self._set_button_icon(self.btn_cancel, "fa5s.times", color=QUANTUM_BLUE_DARK)
        footer.addWidget(self.btn_cancel)

        self.btn_carregar = QPushButton("Carregar Selecionados")
        self.btn_carregar.setObjectName("primaryActionButton")
        self.btn_carregar.clicked.connect(self._on_carregar_selecionados)
        self._set_button_text(self.btn_carregar, "Carregar Selecionados")
        self._set_button_icon(self.btn_carregar, "fa5s.file-import", color="#000000")
        footer.addWidget(self.btn_carregar)

        root.addLayout(footer)

    def _build_selector_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("selectorPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(9)

        head_row = QHBoxLayout()
        origem_label = QLabel("Selecione a origem e a página")
        origem_label.setObjectName("sectionTitle")
        head_row.addWidget(origem_label)
        head_row.addStretch()

        self.btn_toggle_selector = QPushButton("Ocultar seleção")
        self.btn_toggle_selector.setObjectName("secondaryActionButton")
        self.btn_toggle_selector.clicked.connect(lambda: self._set_selector_visible(False))
        self._set_button_icon(self.btn_toggle_selector, "fa5s.chevron-up", color=QUANTUM_BLUE_DARK, size=12)
        head_row.addWidget(self.btn_toggle_selector)
        layout.addLayout(head_row)

        self.list_origem = QListWidget()
        self.list_origem.setObjectName("sourceList")
        self.list_origem.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_origem.setFlow(QListView.Flow.LeftToRight)
        self.list_origem.setWrapping(False)
        self.list_origem.setMovement(QListView.Movement.Static)
        self.list_origem.setViewMode(QListView.ViewMode.ListMode)
        self.list_origem.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_origem.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_origem.setSpacing(6)
        self.list_origem.setFixedHeight(56)

        if "onedrive" in self._allowed_sources:
            item_onedrive = QListWidgetItem("OneDrive")
            item_onedrive.setData(Qt.ItemDataRole.UserRole, "onedrive")
            item_onedrive.setSizeHint(QSize(138, 38))
            self.list_origem.addItem(item_onedrive)
        if "sharepoint" in self._allowed_sources:
            item_sharepoint = QListWidgetItem("SharePoint")
            item_sharepoint.setData(Qt.ItemDataRole.UserRole, "sharepoint")
            item_sharepoint.setSizeHint(QSize(138, 38))
            self.list_origem.addItem(item_sharepoint)
        self.list_origem.currentItemChanged.connect(self._on_origem_changed)
        self._set_source_list_current(self._current_source)
        self.list_origem.setVisible(len(self._allowed_sources) > 1)
        layout.addWidget(self.list_origem)

        self.sharepoint_panel = QFrame()
        self.sharepoint_panel.setObjectName("sharepointSelector")
        sp_layout = QVBoxLayout(self.sharepoint_panel)
        sp_layout.setContentsMargins(0, 2, 0, 0)
        sp_layout.setSpacing(6)

        site_label = QLabel("Sites SharePoint")
        site_label.setObjectName("sectionTitle")
        sp_layout.addWidget(site_label)

        search_row = QHBoxLayout()
        self.input_busca_site = QLineEdit()
        self.input_busca_site.setObjectName("siteSearch")
        self.input_busca_site.setPlaceholderText("Buscar site...")
        self.input_busca_site.returnPressed.connect(self._buscar_sites_sharepoint)
        search_row.addWidget(self.input_busca_site, 1)

        self.btn_buscar_site = QPushButton("Buscar")
        self.btn_buscar_site.setObjectName("primaryActionButton")
        self.btn_buscar_site.clicked.connect(self._buscar_sites_sharepoint)
        self._set_button_icon(self.btn_buscar_site, "fa5s.search", color="#FFFFFF", size=12)
        search_row.addWidget(self.btn_buscar_site)
        sp_layout.addLayout(search_row)

        self.list_sites = QListWidget()
        self.list_sites.setObjectName("siteList")
        self.list_sites.setAlternatingRowColors(True)
        self.list_sites.itemClicked.connect(self._on_site_clicked)
        self.list_sites.setMaximumHeight(152)
        sp_layout.addWidget(self.list_sites)

        layout.addWidget(self.sharepoint_panel)
        return panel

    def _build_right_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("mainPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        top_row.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.label_origem_badge = QLabel("OneDrive")
        self.label_origem_badge.setObjectName("sourceBadge")
        top_row.addWidget(self.label_origem_badge)
        top_row.addStretch()

        self.btn_select_other_page = QPushButton("Selecionar outra página")
        self.btn_select_other_page.setObjectName("secondaryActionButton")
        self.btn_select_other_page.clicked.connect(self._on_switch_source_clicked)
        self._set_button_text(self.btn_select_other_page, "Selecionar outra página")
        self._set_button_icon(self.btn_select_other_page, "fa5s.compass", color=QUANTUM_BLUE_DARK, size=12)
        top_row.addWidget(self.btn_select_other_page)
        layout.addLayout(top_row)

        self.label_contexto = QLabel("OneDrive")
        self.label_contexto.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #1E3D73; font-family: 'Montserrat', 'Segoe UI', Arial;"
        )
        layout.addWidget(self.label_contexto)

        site_row = QHBoxLayout()
        site_row.setContentsMargins(0, 0, 0, 0)
        site_row.setSpacing(6)

        self.label_site_atual = QLabel("")
        self.label_site_atual.setStyleSheet(
            "font-size: 12px; color: #4D5F82; font-family: 'Montserrat', 'Segoe UI', Arial;"
        )
        site_row.addWidget(self.label_site_atual, 1)

        self.btn_change_site = QPushButton("")
        self.btn_change_site.setObjectName("iconActionButton")
        self.btn_change_site.setToolTip("Alterar site")
        self.btn_change_site.setFixedSize(30, 30)
        self.btn_change_site.clicked.connect(self._on_change_site_clicked)
        self._set_button_icon(self.btn_change_site, "fa5s.random", color=QUANTUM_BLUE_DARK, size=12)
        site_row.addWidget(self.btn_change_site)
        layout.addLayout(site_row)

        self.sites_inline_panel = QFrame()
        self.sites_inline_panel.setObjectName("selectorPanel")
        self.sites_inline_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sites_layout = QVBoxLayout(self.sites_inline_panel)
        sites_layout.setContentsMargins(10, 10, 10, 10)
        sites_layout.setSpacing(6)
        sites_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        sites_title = QLabel("Selecione um site SharePoint")
        sites_title.setObjectName("sectionTitle")
        sites_layout.addWidget(sites_title)
        sites_layout.addSpacing(20)

        search_row = QHBoxLayout()
        self.input_busca_site = QLineEdit()
        self.input_busca_site.setObjectName("siteSearch")
        self.input_busca_site.setPlaceholderText("Buscar site...")
        self.input_busca_site.returnPressed.connect(self._buscar_sites_sharepoint)
        search_row.addWidget(self.input_busca_site, 1)

        self.btn_buscar_site = QPushButton("Buscar")
        self.btn_buscar_site.setObjectName("primaryActionButton")
        self.btn_buscar_site.clicked.connect(self._buscar_sites_sharepoint)
        self._set_button_text(self.btn_buscar_site, "Buscar")
        self._set_button_icon(self.btn_buscar_site, "fa5s.search", color="#000000", size=12)
        search_row.addWidget(self.btn_buscar_site)
        sites_layout.addLayout(search_row)

        self.list_sites = QListWidget()
        self.list_sites.setObjectName("siteList")
        self.list_sites.setAlternatingRowColors(True)
        self.list_sites.itemClicked.connect(self._on_site_clicked)
        self.list_sites.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sites_layout.addWidget(self.list_sites, 1)
        layout.addWidget(self.sites_inline_panel, 1)

        self.documents_container = QWidget()
        docs_layout = QVBoxLayout(self.documents_container)
        docs_layout.setContentsMargins(0, 0, 0, 0)
        docs_layout.setSpacing(8)

        self.drive_row_container = QWidget()
        drive_row = QHBoxLayout(self.drive_row_container)
        drive_row.setContentsMargins(0, 0, 0, 0)
        drive_row.setSpacing(8)
        drive_label = QLabel("Biblioteca:")
        drive_label.setObjectName("sectionTitle")
        drive_row.addWidget(drive_label)
        self.combo_drives = QComboBox()
        self.combo_drives.setObjectName("driveCombo")
        self.combo_drives.currentIndexChanged.connect(self._on_drive_changed)
        drive_row.addWidget(self.combo_drives, 1)
        docs_layout.addWidget(self.drive_row_container)

        self.breadcrumb_container = QWidget()
        self.breadcrumb_layout = QHBoxLayout(self.breadcrumb_container)
        self.breadcrumb_layout.setContentsMargins(0, 0, 0, 0)
        self.breadcrumb_layout.setSpacing(4)
        docs_layout.addWidget(self.breadcrumb_container)

        self.docs_loading_label = QLabel("Carregando documentos...")
        self.docs_loading_label.setObjectName("documentsLoading")
        self.docs_loading_label.setVisible(False)
        docs_layout.addWidget(self.docs_loading_label)

        self.tree_itens = QTreeWidget()
        self.tree_itens.setHeaderLabels(["", "Nome", "Tipo", "Caminho"])
        self.tree_itens.setAlternatingRowColors(True)
        self.tree_itens.setRootIsDecorated(False)
        self.tree_itens.setItemsExpandable(False)
        self.tree_itens.setExpandsOnDoubleClick(False)
        self.tree_itens.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree_itens.itemChanged.connect(self._on_item_changed)
        self.tree_itens.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree_itens.setColumnWidth(0, 44)
        self.tree_itens.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tree_itens.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tree_itens.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_itens.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tree_itens.header().setStretchLastSection(True)
        self._aplicar_estilo_tree_itens()
        docs_layout.addWidget(self.tree_itens, 1)

        self.bottom_row_container = QWidget()
        bottom_row = QHBoxLayout(self.bottom_row_container)
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(8)
        self.btn_carregar_mais = QPushButton("Carregar mais")
        self.btn_carregar_mais.setObjectName("secondaryActionButton")
        self.btn_carregar_mais.clicked.connect(self._on_carregar_mais)
        self.btn_carregar_mais.setVisible(False)
        self._set_button_text(self.btn_carregar_mais, "Carregar mais")
        self._set_button_icon(self.btn_carregar_mais, "fa5s.angle-double-down", color=QUANTUM_BLUE_DARK, size=11)
        bottom_row.addWidget(self.btn_carregar_mais)
        bottom_row.addStretch()

        self.label_selecionados = QLabel("Selecionados: 0")
        self.label_selecionados.setObjectName("selectedCounter")
        bottom_row.addWidget(self.label_selecionados)
        docs_layout.addWidget(self.bottom_row_container)
        layout.addWidget(self.documents_container, 1)

        return panel

    def _set_button_icon(self, button: QPushButton, icon_name: str, *, color: str, size: int = 13) -> None:
        if qta is None:
            return
        try:
            button.setIcon(qta.icon(icon_name, color=color))
            button.setIconSize(QSize(size, size))
        except Exception:
            return

    def _set_button_text(self, button: QPushButton, text: str) -> None:
        base_text = str(text or "").strip()
        if not base_text:
            button.setText("")
            return
        button.setText(f"  {base_text}")

    def _on_switch_source_clicked(self) -> None:
        if len(self._allowed_sources) <= 1:
            return
        target_source = "sharepoint" if self._current_source == "onedrive" else "onedrive"
        self._change_source(target_source)

    def _set_selector_visible(self, visible: bool) -> None:
        self.selector_panel.setVisible(bool(visible) and len(self._allowed_sources) > 1)

    def _change_source(self, source: str) -> None:
        source_norm = str(source or "").strip().lower()
        if (
            source_norm not in {"onedrive", "sharepoint"}
            or source_norm not in self._allowed_sources
            or source_norm == self._current_source
        ):
            return

        self._current_source = source_norm
        self._clear_selected_items()
        self._reset_navegacao()
        self._update_sharepoint_panel_visibility()
        self._sync_source_ui()

        if source_norm == "onedrive":
            self.status_label.setText("Origem alterada para OneDrive. Carregando biblioteca...")
            self._carregar_contexto_onedrive()
            return

        self.status_label.setText("Origem alterada para SharePoint. Selecione um site.")
        self.label_contexto.setText("SharePoint")
        self.label_site_atual.setText("Site selecionado: nenhum")
        self.combo_drives.clear()
        self.tree_itens.clear()
        self.btn_carregar_mais.setVisible(False)
        self._buscar_sites_sharepoint()
        self._update_content_visibility()

    def _on_change_site_clicked(self) -> None:
        if self._current_source != "sharepoint":
            return
        self._clear_selected_items()
        self._reset_navegacao()
        self.label_site_atual.setText("Site selecionado: nenhum")
        self.status_label.setText("Selecione um site para continuar.")
        self._update_content_visibility()
        if not self._sites_cache:
            self._buscar_sites_sharepoint()

    def _sync_source_ui(self) -> None:
        self._set_source_list_current(self._current_source)

        single_source = len(self._allowed_sources) <= 1
        self.btn_select_other_page.setVisible(not single_source)

        if self._current_source == "sharepoint":
            self._set_button_text(self.btn_select_other_page, "Alterar para OneDrive")
            self._set_button_icon(self.btn_select_other_page, "fa5s.cloud", color=QUANTUM_BLUE_DARK, size=12)
        else:
            self._set_button_text(self.btn_select_other_page, "Alterar para SharePoint")
            self._set_button_icon(self.btn_select_other_page, "fa5s.sitemap", color=QUANTUM_BLUE_DARK, size=12)

        self.btn_change_site.setVisible(self._current_source == "sharepoint")
        self.btn_change_site.setEnabled(self._current_source == "sharepoint" and bool(self._sites_cache))

        if self._current_source == "sharepoint":
            self.label_origem_badge.setText("SharePoint")
            self.label_origem_badge.setStyleSheet(
                """
                QLabel#sourceBadge {
                    background-color: #E9F0FF;
                    color: #1D4D9A;
                    border: 1px solid #C6D8F7;
                    border-radius: 10px;
                    padding: 4px 10px;
                    font-family: 'Montserrat', 'Segoe UI', Arial;
                    font-size: 11px;
                    font-weight: 700;
                }
                """
            )
            return

        self.label_origem_badge.setText("OneDrive")
        self.label_origem_badge.setStyleSheet(
            """
            QLabel#sourceBadge {
                background-color: #EAF9F4;
                color: #0E7B55;
                border: 1px solid #BFEAD8;
                border-radius: 10px;
                padding: 4px 10px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 11px;
                font-weight: 700;
            }
            """
        )
        self._update_content_visibility()

    def _set_source_list_current(self, source: str) -> None:
        if not hasattr(self, "list_origem"):
            return
        source_norm = str(source or "").strip().lower()
        for row in range(self.list_origem.count()):
            item = self.list_origem.item(row)
            item_source = str(item.data(Qt.ItemDataRole.UserRole) or "").strip().lower()
            if item_source == source_norm:
                if self.list_origem.currentRow() != row:
                    self.list_origem.blockSignals(True)
                    self.list_origem.setCurrentRow(row)
                    self.list_origem.blockSignals(False)
                return

    def _set_documents_loading(self, loading: bool, message: Optional[str] = None) -> None:
        self._documents_loading = bool(loading)
        if self._documents_loading:
            text = str(message or "Carregando documentos...").strip()
            self.docs_loading_label.setText(text)
        self.docs_loading_label.setVisible(self._documents_loading and self.documents_container.isVisible())

    def _update_content_visibility(self) -> None:
        is_sharepoint_without_site = self._current_source == "sharepoint" and self._current_site is None

        self.sites_inline_panel.setVisible(is_sharepoint_without_site)
        self.documents_container.setVisible(not is_sharepoint_without_site)
        if not is_sharepoint_without_site:
            self.docs_loading_label.setVisible(self._documents_loading)
        else:
            self.docs_loading_label.setVisible(False)

    def _aplicar_estilo_tree_itens(self) -> None:
        # Reaproveita o estilo visual de checks do QuantumListView para manter consistência.
        self.tree_itens.setStyleSheet(
            f"""
            QTreeWidget {{
                background-color: #FFFFFF;
                border: 1px solid #C8D6ED;
                border-radius: 10px;
            }}
            QTreeWidget::item {{
                color: #1F2C4C;
                padding: 8px;
                border: none;
                background-color: #FFFFFF;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: 12px;
            }}
            QTreeWidget::item:alternate {{
                background-color: #F7FAFF;
            }}
            QTreeWidget::item:hover {{
                background-color: #EAF1FF;
            }}
            QHeaderView::section {{
                background-color: {QUANTUM_BLUE};
                color: #ffffff;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 13px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            QTreeView::indicator,
            QTreeWidget::indicator {{
                width: 18px;
                height: 18px;
                border-radius: 3px;
                border: 2px solid #AFC2E3;
                background: #FFFFFF;
            }}
            QTreeView::indicator:checked,
            QTreeWidget::indicator:checked {{
                background-color: {QUANTUM_BLUE};
                border: 2px solid {QUANTUM_BLUE_DARK};
            }}
            """
        )

    def _set_busy(self, busy: bool, message: Optional[str] = None) -> None:
        self.list_origem.setEnabled((not busy) and len(self._allowed_sources) > 1)
        self.btn_buscar_site.setEnabled(not busy and self._current_source == "sharepoint")
        self.input_busca_site.setEnabled(not busy and self._current_source == "sharepoint")
        self.list_sites.setEnabled(not busy and self._current_source == "sharepoint")
        self.combo_drives.setEnabled(not busy)
        self.tree_itens.setEnabled(not busy)
        self.btn_carregar_mais.setEnabled(not busy and self._next_cursor is not None)
        self.btn_select_other_page.setEnabled(not busy)
        self.btn_change_site.setEnabled((not busy) and self._current_source == "sharepoint" and bool(self._sites_cache))
        self.btn_carregar.setEnabled(not busy)
        if message is not None:
            self.status_label.setText(message)

    def _on_origem_changed(self, current: Optional[QListWidgetItem], _previous: Optional[QListWidgetItem]) -> None:
        if current is None:
            return

        source = str(current.data(Qt.ItemDataRole.UserRole) or "").strip().lower()
        if source not in self._allowed_sources:
            return
        self._change_source(source)

    def _update_sharepoint_panel_visibility(self) -> None:
        self.sharepoint_panel.setVisible(self._current_source == "sharepoint")
        self.combo_drives.setEnabled(self._current_source in {"onedrive", "sharepoint"})
        self._sync_source_ui()

    def _reset_navegacao(self) -> None:
        self._current_site = None
        self._current_drive = None
        self._breadcrumbs = [{"nome": "Raiz", "item_id": None}]
        self._next_cursor = None
        self.combo_drives.blockSignals(True)
        self.combo_drives.clear()
        self.combo_drives.blockSignals(False)
        self.tree_itens.clear()
        self._update_breadcrumb_ui()
        self.btn_carregar_mais.setVisible(False)

    def _clear_selected_items(self) -> None:
        if self._selected_items:
            self._selected_items.clear()
            self._logger.info("Seleção limpa por troca de origem.")
        self._update_selected_counter()

    def _buscar_sites_sharepoint(self) -> None:
        if self._current_source != "sharepoint":
            return
        if not self._user_id:
            QuantumMessageBox.error(self, "Erro", "Usuário da sessão não encontrado.")
            return

        busca = self.input_busca_site.text().strip() or None
        self._start_worker(
            action="listar_sites",
            message="Buscando sites SharePoint...",
            operation=self._controller.listar_sites_sharepoint,
            args=(str(self._user_id), busca, 25),
        )

    def _on_site_clicked(self, item: QListWidgetItem) -> None:
        site = item.data(Qt.ItemDataRole.UserRole) or {}
        self._selecionar_site(site)

    def _selecionar_site(self, site: Dict[str, Any]) -> None:
        site_id = str(site.get("site_id") or "").strip()
        if not site_id:
            QuantumMessageBox.error(self, "SharePoint", "Site selecionado sem identificador válido.")
            return

        self._current_site = site
        nome_site = str(site.get("nome") or "Site SharePoint")
        self.label_contexto.setText("SharePoint")
        self.label_site_atual.setText(f"Site selecionado: {nome_site}")
        self._update_content_visibility()
        self._carregar_drives_sharepoint(site_id)

    def _carregar_drives_sharepoint(self, site_id: str) -> None:
        if not self._user_id:
            QuantumMessageBox.error(self, "Erro", "Usuário da sessão não encontrado.")
            return

        self._start_worker(
            action="listar_drives_sharepoint",
            message="Carregando bibliotecas do site...",
            operation=self._controller.listar_drives_sharepoint,
            args=(str(self._user_id), site_id),
        )

    def _carregar_contexto_onedrive(self) -> None:
        if not self._user_id:
            QuantumMessageBox.error(self, "Erro", "Usuário da sessão não encontrado.")
            return

        self.label_contexto.setText("OneDrive")
        self.label_site_atual.setText("Biblioteca pessoal")
        self._start_worker(
            action="contexto_onedrive",
            message="Obtendo contexto do OneDrive...",
            operation=self._controller.obter_contexto_onedrive_picker,
            args=(str(self._user_id),),
        )

    def _on_drive_changed(self, index: int) -> None:
        if index < 0:
            return
        drive = self.combo_drives.itemData(index, Qt.ItemDataRole.UserRole)
        if not isinstance(drive, dict):
            return

        self._current_drive = drive
        self._breadcrumbs = [{"nome": "Raiz", "item_id": None}]
        self._update_breadcrumb_ui()
        self._carregar_itens(parent_item_id=None, cursor=None, append=False)

    def _carregar_itens(
        self,
        parent_item_id: Optional[str],
        cursor: Optional[str],
        append: bool,
    ) -> None:
        if not self._user_id:
            QuantumMessageBox.error(self, "Erro", "Usuário da sessão não encontrado.")
            return
        if not self._current_drive:
            QuantumMessageBox.warning(self, "SharePoint", "Selecione uma biblioteca para navegar.")
            return

        drive_id = str(self._current_drive.get("drive_id") or "").strip()
        source_type = str(self._current_drive.get("source_type") or self._current_source).strip().lower()
        site_id = str(self._current_drive.get("site_id") or "").strip() or None
        if not drive_id:
            QuantumMessageBox.error(self, "SharePoint", "Biblioteca sem drive_id válido.")
            return

        self._start_worker(
            action="listar_itens_drive",
            message="Carregando itens...",
            operation=self._controller.listar_itens_drive,
            args=(
                str(self._user_id),
                drive_id,
                source_type,
                site_id,
                parent_item_id,
                100,
                cursor,
            ),
            context={"append": append},
        )

    def _start_worker(
        self,
        action: str,
        message: str,
        operation,
        args: tuple,
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._worker_context = {"action": action}
        if context:
            self._worker_context.update(context)
        if action in {"contexto_onedrive", "listar_drives_sharepoint", "listar_itens_drive"}:
            self._set_documents_loading(True, "Carregando documentos...")
        self._set_busy(True, message)
        self._worker = DatabaseWorker(operation, *args)
        self._worker.signals.finished.connect(self._on_worker_finished)
        self._worker.signals.error.connect(self._on_worker_error)
        self._thread_pool.start(self._worker)

    def _on_worker_finished(self, success: bool, payload: Any) -> None:
        action = str(self._worker_context.get("action") or "")
        if action in {"contexto_onedrive", "listar_drives_sharepoint", "listar_itens_drive"}:
            self._set_documents_loading(False)
        self._set_busy(False)

        if action == "listar_sites":
            self._on_sites_loaded(success, payload)
            return
        if action == "contexto_onedrive":
            self._on_contexto_onedrive_loaded(success, payload)
            return
        if action == "listar_drives_sharepoint":
            self._on_drives_sharepoint_loaded(success, payload)
            return
        if action == "listar_itens_drive":
            append = bool(self._worker_context.get("append"))
            self._on_itens_drive_loaded(success, payload, append=append)
            return
        if action == "resolver_selecao":
            self._on_resolve_loaded(success, payload)
            return

        if not success:
            QuantumMessageBox.error(self, "SharePoint", str(payload))

    def _on_sites_loaded(self, success: bool, payload: Any) -> None:
        if not success:
            self._logger.error(f"Falha ao listar sites SharePoint: {payload}")
            QuantumMessageBox.error(self, "SharePoint", str(payload))
            self.status_label.setText("Falha ao carregar sites SharePoint.")
            return

        self._sites_cache = payload or []
        self.list_sites.clear()
        for site in self._sites_cache:
            nome = str(site.get("nome") or "Site sem nome")
            web_url = str(site.get("web_url") or "").strip()
            text = nome if not web_url else f"{nome}\n{web_url}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, site)
            item.setToolTip(web_url or nome)
            if qta is not None:
                try:
                    item.setIcon(qta.icon("fa5s.globe-americas", color=QUANTUM_BLUE_DARK))
                except Exception:
                    try:
                        item.setIcon(qta.icon("fa5s.globe", color=QUANTUM_BLUE_DARK))
                    except Exception:
                        pass
            self.list_sites.addItem(item)

        self._sync_source_ui()
        self.status_label.setText(f"{len(self._sites_cache)} site(s) carregado(s).")
        self._update_content_visibility()

    def _on_contexto_onedrive_loaded(self, success: bool, payload: Any) -> None:
        if not success:
            self._logger.error(f"Falha ao obter contexto OneDrive: {payload}")
            QuantumMessageBox.error(self, "OneDrive", str(payload))
            return

        drive = payload or {}
        drive_id = str(drive.get("drive_id") or "").strip()
        if not drive_id:
            QuantumMessageBox.error(self, "OneDrive", "Drive OneDrive não encontrado.")
            return

        drive["source_type"] = "onedrive"
        drive["site_id"] = None
        nome_drive = str(drive.get("nome") or "OneDrive")

        self.combo_drives.blockSignals(True)
        self.combo_drives.clear()
        self.combo_drives.addItem(nome_drive, drive)
        self.combo_drives.blockSignals(False)
        self.combo_drives.setCurrentIndex(0)
        self._logger.info(
            f"OneDrive carregado. drive_id={drive_id}, index_atual={self.combo_drives.currentIndex()}"
        )
        self.status_label.setText("OneDrive carregado. Carregando itens da raiz...")
        self._update_content_visibility()
        self._on_drive_changed(self.combo_drives.currentIndex())

    def _on_drives_sharepoint_loaded(self, success: bool, payload: Any) -> None:
        if not success:
            self._logger.error(f"Falha ao listar bibliotecas SharePoint: {payload}")
            QuantumMessageBox.error(self, "SharePoint", str(payload))
            return

        drives = payload or []
        self.combo_drives.blockSignals(True)
        self.combo_drives.clear()
        for drive in drives:
            nome = str(drive.get("nome") or "Biblioteca sem nome")
            self.combo_drives.addItem(nome, drive)
        self.combo_drives.blockSignals(False)

        if not drives:
            self.tree_itens.clear()
            self.btn_carregar_mais.setVisible(False)
            self.status_label.setText("Nenhuma biblioteca encontrada para o site selecionado.")
            return

        self.combo_drives.setCurrentIndex(0)
        self._logger.info(
            f"Bibliotecas SharePoint carregadas: {len(drives)}. index_atual={self.combo_drives.currentIndex()}"
        )
        self.status_label.setText("Biblioteca selecionada. Carregando itens da raiz...")
        self._update_content_visibility()
        self._on_drive_changed(self.combo_drives.currentIndex())

    def _on_itens_drive_loaded(self, success: bool, payload: Any, append: bool) -> None:
        if not success:
            self._logger.error(f"Falha ao listar itens do drive: {payload}")
            QuantumMessageBox.error(self, "SharePoint", str(payload))
            return

        pagina = payload or {}
        itens = pagina.get("items") or []
        self._logger.info(
            "Itens de drive retornados. "
            f"append={append}, total_payload={len(itens)}, next_cursor={bool(pagina.get('next_cursor'))}"
        )
        self._next_cursor = str(pagina.get("next_cursor") or "").strip() or None
        self.btn_carregar_mais.setVisible(self._next_cursor is not None)
        self.btn_carregar_mais.setEnabled(self._next_cursor is not None)

        if not append:
            self.tree_itens.clear()

        existentes = {
            self._item_key_from_tree(self.tree_itens.topLevelItem(i))
            for i in range(self.tree_itens.topLevelItemCount())
        }
        adicionados = 0
        self._updating_tree_checks = True
        for item_data in itens:
            item_norm = self._normalizar_item_navegacao(item_data)
            if not item_norm:
                continue
            key = self._item_key(item_norm)
            if key in existentes:
                continue
            existentes.add(key)
            tree_item = QTreeWidgetItem(
                [
                    "",
                    str(item_norm.get("nome") or ""),
                    str(item_norm.get("tipo") or ""),
                    str(item_norm.get("caminho_item") or ""),
                ]
            )
            tree_item.setData(0, Qt.ItemDataRole.UserRole, item_norm)
            tree_item.setFlags(
                tree_item.flags()
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsUserCheckable
            )
            if key in self._selected_items:
                tree_item.setCheckState(0, Qt.CheckState.Checked)
            else:
                tree_item.setCheckState(0, Qt.CheckState.Unchecked)
            if qta is not None:
                try:
                    if str(item_norm.get("tipo") or "").lower() == "folder":
                        tree_item.setIcon(1, qta.icon("fa5s.folder", color="#23467F"))
                    else:
                        tree_item.setIcon(1, qta.icon("fa5s.file-alt", color="#4A5F87"))
                except Exception:
                    pass
            if item_norm.get("web_url"):
                tree_item.setToolTip(0, str(item_norm.get("web_url")))
            self.tree_itens.addTopLevelItem(tree_item)
            adicionados += 1
        self._updating_tree_checks = False

        if append:
            self.status_label.setText(f"{adicionados} item(ns) adicionados nesta página.")
        else:
            self.status_label.setText(f"{len(itens)} item(ns) carregado(s) para a pasta atual.")

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._updating_tree_checks or column != 0:
            return

        item_data = item.data(0, Qt.ItemDataRole.UserRole)
        item_norm = self._normalizar_item_navegacao(item_data)
        if not item_norm:
            return

        key = self._item_key(item_norm)
        if item.checkState(0) == Qt.CheckState.Checked:
            self._selected_items[key] = item_norm
        else:
            self._selected_items.pop(key, None)

        self._update_selected_counter()

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        item_data = item.data(0, Qt.ItemDataRole.UserRole)
        item_norm = self._normalizar_item_navegacao(item_data)
        if not item_norm:
            return
        if str(item_norm.get("tipo") or "").lower() != "folder":
            return

        folder_id = str(item_norm.get("sharepoint_item_id") or "").strip()
        folder_nome = str(item_norm.get("nome") or "Pasta")
        if not folder_id:
            return

        self._breadcrumbs.append({"nome": folder_nome, "item_id": folder_id})
        self._update_breadcrumb_ui()
        self._carregar_itens(parent_item_id=folder_id, cursor=None, append=False)

    def _update_breadcrumb_ui(self) -> None:
        while self.breadcrumb_layout.count():
            child = self.breadcrumb_layout.takeAt(0)
            widget = child.widget()
            if widget:
                widget.deleteLater()

        for idx, crumb in enumerate(self._breadcrumbs):
            btn = QPushButton(str(crumb.get("nome") or "Raiz"))
            btn.setObjectName("breadcrumbButton")
            btn.clicked.connect(lambda _checked=False, i=idx: self._on_breadcrumb_clicked(i))
            if idx == 0:
                self._set_button_icon(btn, "fa5s.home", color=QUANTUM_BLUE_DARK, size=11)
            else:
                self._set_button_icon(btn, "fa5s.folder-open", color=QUANTUM_BLUE_DARK, size=11)
            self.breadcrumb_layout.addWidget(btn)
            if idx < len(self._breadcrumbs) - 1:
                sep = QLabel(">")
                sep.setStyleSheet("color: #7B8AA8; font-family: 'Montserrat', 'Segoe UI', Arial;")
                self.breadcrumb_layout.addWidget(sep)
        self.breadcrumb_layout.addStretch()

    def _on_breadcrumb_clicked(self, index: int) -> None:
        if index < 0 or index >= len(self._breadcrumbs):
            return
        self._breadcrumbs = self._breadcrumbs[: index + 1]
        self._update_breadcrumb_ui()
        parent_item_id = self._breadcrumbs[-1].get("item_id")
        self._carregar_itens(parent_item_id=parent_item_id, cursor=None, append=False)

    def _on_carregar_mais(self) -> None:
        if not self._next_cursor:
            return
        parent_item_id = self._breadcrumbs[-1].get("item_id")
        self._carregar_itens(parent_item_id=parent_item_id, cursor=self._next_cursor, append=True)

    def _effective_max_files(self) -> int:
        if self._max_files is None:
            return self.MAX_FILES_PER_UPLOAD
        return max(1, min(int(self._max_files), self.MAX_FILES_PER_UPLOAD))

    def _on_carregar_selecionados(self) -> None:
        if not self._user_id:
            QuantumMessageBox.error(self, "Erro", "Usuário da sessão não encontrado.")
            return
        if not self._selected_items:
            QuantumMessageBox.warning(self, "SharePoint", "Nenhum item selecionado para carregar.")
            return

        selected_items = list(self._selected_items.values())
        arquivos_diretos = [
            item for item in selected_items
            if str(item.get("tipo") or "").strip().lower() == "file"
        ]
        itens_para_resolver = [
            item for item in selected_items
            if str(item.get("tipo") or "").strip().lower() != "file"
        ]
        effective_max = self._effective_max_files()
        if len(selected_items) > effective_max:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                (
                    f"Selecione no máximo {effective_max} arquivo(s) por envio. "
                    "Diminua os itens selecionados e tente novamente."
                ),
            )
            return

        if not itens_para_resolver:
            self._finalizar_selecao_resolvida(arquivos_diretos)
            return

        self._start_worker(
            action="resolver_selecao",
            message="Resolvendo seleção em arquivos...",
            operation=self._controller.resolver_selecao_sharepoint,
            args=(str(self._user_id), itens_para_resolver),
            context={"arquivos_diretos": arquivos_diretos},
        )

    def _on_resolve_loaded(self, success: bool, payload: Any) -> None:
        if not success:
            QuantumMessageBox.error(self, "SharePoint", str(payload))
            return

        arquivos = list(self._worker_context.get("arquivos_diretos") or []) + list(payload or [])
        arquivos = self._deduplicar_arquivos_resolvidos(arquivos)
        self._finalizar_selecao_resolvida(arquivos)
        return
        if not arquivos:
            QuantumMessageBox.warning(self, "SharePoint", "Nenhum arquivo encontrado na seleção.")
            return

        arquivos_filtrados, ignorados = self._filtrar_arquivos_resolvidos(arquivos)
        if ignorados > 0:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                f"{ignorados} arquivo(s) foram ignorados por formato não suportado.",
            )

        if not arquivos_filtrados:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                "Nenhum arquivo compatível com os formatos permitidos foi encontrado na seleção.",
            )
            return

        effective_max = self._effective_max_files()
        if len(arquivos_filtrados) > effective_max:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                (
                    f"Selecione no máximo {effective_max} arquivo(s) por envio. "
                    "Diminua os itens selecionados e tente novamente."
                ),
            )
            return

        self.documentos_selecionados = arquivos_filtrados
        self.accept()

    def _finalizar_selecao_resolvida(self, arquivos: List[Dict[str, Any]]) -> None:
        if not arquivos:
            QuantumMessageBox.warning(self, "SharePoint", "Nenhum arquivo encontrado na seleÃ§Ã£o.")
            return

        arquivos_filtrados, ignorados = self._filtrar_arquivos_resolvidos(arquivos)
        if ignorados > 0:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                f"{ignorados} arquivo(s) foram ignorados por formato nÃ£o suportado.",
            )

        if not arquivos_filtrados:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                "Nenhum arquivo compatÃ­vel com os formatos permitidos foi encontrado na seleÃ§Ã£o.",
            )
            return

        effective_max = self._effective_max_files()
        if len(arquivos_filtrados) > effective_max:
            QuantumMessageBox.warning(
                self,
                "SharePoint",
                (
                    f"Selecione no mÃ¡ximo {effective_max} arquivo(s) por envio. "
                    "Diminua os itens selecionados e tente novamente."
                ),
            )
            return

        self.documentos_selecionados = arquivos_filtrados
        self.accept()

    def _deduplicar_arquivos_resolvidos(self, arquivos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        deduplicados: List[Dict[str, Any]] = []
        vistos: set[Tuple[str, str]] = set()
        for item in arquivos:
            if not isinstance(item, dict):
                continue
            key = self._item_key(item)
            if not key[0] or not key[1] or key in vistos:
                continue
            vistos.add(key)
            deduplicados.append(item)
        return deduplicados

    def _on_worker_error(self, error: str) -> None:
        self._set_documents_loading(False)
        self._set_busy(False)
        self._logger.error(f"Erro assincrono no dialogo de SharePoint: {error}")
        QuantumMessageBox.error(self, "SharePoint", error)

    def _update_selected_counter(self) -> None:
        self.label_selecionados.setText(f"Selecionados: {len(self._selected_items)}")

    @staticmethod
    def _extract_extension(file_name: str) -> Optional[str]:
        nome = str(file_name or "").strip()
        if "." not in nome:
            return None
        ext = nome.rsplit(".", 1)[-1].strip().lower()
        return f".{ext}" if ext else None

    def _is_supported_resolved_file(self, item: Dict[str, Any]) -> bool:
        if not self._allowed_extensions and not self._allowed_mime_types:
            return True

        nome_arquivo = str(item.get("nome_arquivo") or item.get("nome") or "").strip()
        ext = str(item.get("file_extension") or "").strip().lower() or self._extract_extension(nome_arquivo)
        mime = str(item.get("mime_type") or "").strip().lower()

        if self._allowed_extensions and ext not in self._allowed_extensions:
            return False

        if self._allowed_mime_types and mime and mime != "application/octet-stream":
            if mime not in self._allowed_mime_types:
                return False

        return True

    def _filtrar_arquivos_resolvidos(self, arquivos: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
        filtrados: List[Dict[str, Any]] = []
        ignorados = 0
        for item in arquivos:
            if not isinstance(item, dict):
                ignorados += 1
                continue
            if self._is_supported_resolved_file(item):
                filtrados.append(item)
            else:
                ignorados += 1
        return filtrados, ignorados

    @staticmethod
    def _item_key(item: Dict[str, Any]) -> Tuple[str, str]:
        return (
            str(item.get("drive_id") or "").strip(),
            str(item.get("sharepoint_item_id") or "").strip(),
        )

    def _item_key_from_tree(self, item: Optional[QTreeWidgetItem]) -> Tuple[str, str]:
        if item is None:
            return "", ""
        item_data = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(item_data, dict):
            return "", ""
        return self._item_key(item_data)

    def _normalizar_item_navegacao(self, item: Any) -> Optional[Dict[str, Any]]:
        if not isinstance(item, dict):
            return None

        drive_id = str(item.get("drive_id") or "").strip()
        item_id = str(item.get("sharepoint_item_id") or "").strip()
        if not drive_id or not item_id:
            return None

        source_type = str(item.get("source_type") or self._current_source).strip().lower()
        if source_type not in {"onedrive", "sharepoint"}:
            source_type = "sharepoint" if item.get("site_id") else "onedrive"

        tipo = str(item.get("tipo") or "").strip().lower()
        if tipo not in {"file", "folder"}:
            tipo = "folder" if item.get("folder") else "file"

        return {
            "source_type": source_type,
            "drive_id": drive_id,
            "site_id": str(item.get("site_id") or "").strip() or None,
            "sharepoint_item_id": item_id,
            "tipo": tipo,
            "nome": str(item.get("nome") or "").strip(),
            "web_url": str(item.get("web_url") or "").strip() or None,
            "caminho_item": str(item.get("caminho_item") or "").strip() or None,
            "mime_type": str(item.get("mime_type") or "").strip() or None,
            "file_extension": str(item.get("file_extension") or "").strip() or None,
        }
