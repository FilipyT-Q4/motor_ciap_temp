from typing import Optional

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget

from src.config.menu_config import is_menu_item_available
from src.utils.selection_manager import SelectionManager
from src.utils.session_validator import get_session_token, get_user_atuacao
from src.widgets import QuantumMenuContainer


class BasePage(QuantumMenuContainer):
    def __init__(
        self,
        navigator=None,
        produto_id=None,
        cliente_id=None,
        produto_nome=None,
        produto_ano=None,
        cliente_nome=None,
        session_token=None,
        active_menu_item="home",
        title=None,
        enable_scroll=True,
    ):
        self._navigator = navigator
        self._selection_manager = SelectionManager.get_instance()
        self._content_widgets = []

        if cliente_id is None:
            selection = self._selection_manager.get_selection()
            cliente_id = selection["cliente_id"]
            cliente_nome = selection["cliente_nome"]
            produto_id = selection["produto_id"]
            produto_nome = selection["produto_nome"]
            produto_ano = selection["produto_ano"]

        self.produto_id = produto_id
        self.cliente_id = cliente_id
        self.produto_nome = produto_nome
        self.produto_ano = produto_ano
        self.cliente_nome = cliente_nome
        self.session_token = session_token or get_session_token()

        if title is None and cliente_nome and produto_nome and produto_ano:
            title = f"{cliente_nome} - {produto_nome} ({produto_ano})"

        super().__init__(
            title=title or "Sistema Quantum",
            active_menu_item=active_menu_item,
            enable_scroll=enable_scroll,
        )

        self.menu_item_changed.connect(self._on_menu_changed)
        self.menu_subitem_changed.connect(self._on_menu_subitem_changed)

        self.selection_complete.connect(self._on_selection_complete)
        self.selection_cleared.connect(self._on_selection_cleared)

        self._sync_selector_with_data()
        self._update_menu_state()
        self._sync_menu_expansion()

    def set_navigator(self, navigator):
        self._navigator = navigator

    @property
    def navigator(self):
        return self._navigator

    def _navigate_to_page(self, page_class, menu_item_id):
        if not self._navigator:
            print("Navigator nao disponivel")
            return

        try:
            self._process_events_multiple()

            page = page_class(
                navigator=self._navigator,
                produto_id=self.produto_id,
                cliente_id=self.cliente_id,
                produto_nome=self.produto_nome,
                produto_ano=self.produto_ano,
                cliente_nome=self.cliente_nome,
                session_token=self.session_token,
            )

            self._process_events_multiple()

            self._navigator.push(page)
            print(f"Navegou para: {menu_item_id}")

        except Exception as e:
            self.menu.set_navigation_locked(False)
            self.hide_content_loading()
            print(f"Erro ao navegar para {menu_item_id}: {e}")
            import traceback

            traceback.print_exc()
    def _navigate_to_simple_widget(self, widget_class, menu_item_id, subitem_id: str | None = None):
        if not self._navigator:
            print("Navigator nao disponivel")
            return

        try:
            self._process_events_multiple()

            from src.widgets.base_page import BasePage

            container_page = BasePage(
                navigator=self._navigator,
                produto_id=self.produto_id,
                cliente_id=self.cliente_id,
                produto_nome=self.produto_nome,
                produto_ano=self.produto_ano,
                cliente_nome=self.cliente_nome,
                session_token=self.session_token,
                active_menu_item=menu_item_id,
                enable_scroll=False,
            )

            if subitem_id:
                container_page.set_active_menu_item(menu_item_id, subitem_id)
            self._process_events_multiple()

            widget = widget_class(parent=container_page, produto_id=self.produto_id)

            self._process_events_multiple()

            container_page.add_content_widget(widget)
            container_page.emit_page_ready()

            self._navigator.push(container_page)
            print(f"Navegou para: {menu_item_id}")

        except Exception as e:
            self.menu.set_navigation_locked(False)
            self.hide_content_loading()
            print(f"Erro ao navegar para {menu_item_id}: {e}")
            import traceback

            traceback.print_exc()

    def _navigate_to_beneficio_lei_do_bem(self):
        if not self._navigator:
            print("Navigator nao disponivel")
            return

        try:
            self._process_events_multiple()

            from src.terceiros.modulo_financeiro.View import BeneficioLeiDoBemPage

            page = BeneficioLeiDoBemPage(
                navigator=self._navigator,
                produto_id=self.produto_id,
                cliente_id=self.cliente_id,
                produto_nome=self.produto_nome,
                produto_ano=self.produto_ano,
                cliente_nome=self.cliente_nome,
                session_token=self.session_token,
                initial_submenu_item="setup_beneficio",
            )

            self._navigator.push(page)
            print("Navegou para: beneficio_lei_do_bem")

        except Exception as e:
            self.menu.set_navigation_locked(False)
            self.hide_content_loading()
            print(f"Erro ao navegar para beneficio_lei_do_bem: {e}")
            import traceback

            traceback.print_exc()

    def _on_menu_changed(self, item_id: str):
        if not self._navigator:
            print("Navigator nao disponivel")
            return

        current_page_item = self._get_current_page_menu_item()
        if item_id == current_page_item:
            return

        atuacao = get_user_atuacao()
        if not is_menu_item_available(item_id, atuacao):
            print(f"Item de menu '{item_id}' nao disponivel no modo atual")
            return

        self.menu.set_navigation_locked(True)
        self.menu.set_active_item(item_id)
        self.show_content_loading("Carregando...")

        QTimer.singleShot(10, lambda: self._do_navigate(item_id))

    def _process_events_multiple(self, count: int = 5):
        for _ in range(count):
            QApplication.processEvents()
            import time

            time.sleep(0.016)
            QApplication.processEvents()

    def _do_navigate(self, item_id: str):
        try:
            self._process_events_multiple()

            if item_id == "admin":
                self._process_events_multiple()
                from src.admin import AdminPage

                self._process_events_multiple()
                self._navigate_to_page(AdminPage, "admin")
                return

            if item_id != "home" and not self._has_valid_selection():
                self.menu.set_navigation_locked(False)
                self.hide_content_loading()
                print(f"Selecione cliente e produto antes de acessar '{item_id}'")
                return

            if item_id == "home":
                self._process_events_multiple()
                from src.home.View.home import HomePage

                self._process_events_multiple()
                self._navigate_to_page(HomePage, "home")
            elif item_id == "controle_projetos":
                self._process_events_multiple()
                from src.parte_tecnica.projetos.View.projetos_view import ProjetosWidget

                self._process_events_multiple()
                self._navigate_to_simple_widget(ProjetosWidget, "controle_projetos")
            elif item_id == "parte_tecnica":
                self.menu.set_navigation_locked(False)
                self.hide_content_loading()
                print("Selecione um item dentro de 'Parte tecnica'")
            elif item_id == "servicos":
                self._process_events_multiple()
                from src.terceiros import TerceirosPage

                self._process_events_multiple()
                self._navigate_to_page(TerceirosPage, "servicos")
            elif item_id == "rh":
                self._process_events_multiple()
                from src.rh import Rhpage

                self._process_events_multiple()
                self._navigate_to_page(Rhpage, "rh")
            elif item_id == "beneficio_lei_do_bem":
                self._navigate_to_beneficio_lei_do_bem()
            elif item_id == "form_mcti":
                self.menu.set_navigation_locked(False)
                self.hide_content_loading()
                print("Form MCTI ainda nao implementado")
            else:
                self.menu.set_navigation_locked(False)
                self.hide_content_loading()
                print(f"Rota desconhecida: {item_id}")
        except Exception as e:
            self.menu.set_navigation_locked(False)
            self.hide_content_loading()
            print(f"Erro na navegacao: {e}")
            import traceback

            traceback.print_exc()

    def _on_menu_subitem_changed(self, parent_id: str, subitem_id: str):
        if not self._navigator:
            print("Navigator nao disponivel")
            return

        if (
            parent_id == "parte_tecnica"
            and subitem_id == "modelos_documentos"
            and not self._can_access_modelos_documentos()
        ):
            print("Acesso negado para configuracao de modelos de documentos.")
            return

        current_page_item = self._get_current_page_menu_item()
        if parent_id == current_page_item:
            self._handle_subitem_navigation(subitem_id)
            return

        self.menu.set_navigation_locked(True)
        self.menu.set_active_subitem(parent_id, subitem_id)
        self.show_content_loading("Carregando...")

        QTimer.singleShot(10, lambda: self._do_navigate_subitem(parent_id, subitem_id))

    def _do_navigate_subitem(self, parent_id: str, subitem_id: str):
        try:
            self._process_events_multiple()

            if parent_id == "admin":
                self._process_events_multiple()
                from src.admin import AdminPage

                self._process_events_multiple()
                page = AdminPage(
                    navigator=self._navigator,
                    produto_id=self.produto_id,
                    cliente_id=self.cliente_id,
                    produto_nome=self.produto_nome,
                    produto_ano=self.produto_ano,
                    cliente_nome=self.cliente_nome,
                    session_token=self.session_token,
                )
                self._process_events_multiple()
                page._on_submenu_clicked(subitem_id)
                self._navigator.push(page)  # type: ignore
                return

            if not self._has_valid_selection():
                self.menu.set_navigation_locked(False)
                self.hide_content_loading()
                print(f"Selecione cliente e produto antes de acessar '{parent_id}/{subitem_id}'")
                return

            if parent_id == "servicos":
                self._process_events_multiple()
                from src.terceiros import TerceirosPage

                self._process_events_multiple()
                page = TerceirosPage(
                    navigator=self._navigator,
                    produto_id=self.produto_id,
                    cliente_id=self.cliente_id,
                    produto_nome=self.produto_nome,
                    produto_ano=self.produto_ano,
                    cliente_nome=self.cliente_nome,
                    session_token=self.session_token,
                )
                self._process_events_multiple()
                page._on_submenu_clicked(subitem_id)
                self._navigator.push(page)  # type: ignore
                return

            if parent_id == "rh":
                self._process_events_multiple()
                from src.rh import Rhpage

                self._process_events_multiple()
                page = Rhpage(
                    navigator=self._navigator,
                    produto_id=self.produto_id,
                    cliente_id=self.cliente_id,
                    produto_nome=self.produto_nome,
                    produto_ano=self.produto_ano,
                    cliente_nome=self.cliente_nome,
                    session_token=self.session_token,
                )
                self._process_events_multiple()
                page._on_submenu_clicked(subitem_id)
                self._navigator.push(page)  # type: ignore
                return

            if parent_id == "beneficio_lei_do_bem":
                self._process_events_multiple()
                from src.terceiros.modulo_financeiro.View import BeneficioLeiDoBemPage

                self._process_events_multiple()
                page = BeneficioLeiDoBemPage(
                    navigator=self._navigator,
                    produto_id=self.produto_id,
                    cliente_id=self.cliente_id,
                    produto_nome=self.produto_nome,
                    produto_ano=self.produto_ano,
                    cliente_nome=self.cliente_nome,
                    session_token=self.session_token,
                    initial_submenu_item=subitem_id,
                )
                self._navigator.push(page)  # type: ignore
                return

            if parent_id == "parte_tecnica":
                if subitem_id == "controle_projetos":
                    self._process_events_multiple()
                    from src.parte_tecnica.projetos.View.projetos_view import ProjetosWidget

                    self._process_events_multiple()
                    self._navigate_to_simple_widget(
                        ProjetosWidget,
                        "parte_tecnica",
                        "controle_projetos",
                    )
                elif subitem_id == "projeto":
                    self.menu.set_navigation_locked(False)
                    self.hide_content_loading()
                    print("Tela de 'Projeto' ainda nao implementada")
                elif subitem_id == "producao_documentos":
                    self._process_events_multiple()
                    from src.parte_tecnica.documentos.View import DocumentosWidget
                    self._process_events_multiple()
                    self._navigate_to_simple_widget(
                        DocumentosWidget,
                        "parte_tecnica",
                        "producao_documentos",
                    )
                elif subitem_id == "descritivos_terceiros":
                    self._process_events_multiple()
                    from src.parte_tecnica.descritivos_terceiros.View import DescritivosWidget
                    self._process_events_multiple()
                    self._navigate_to_simple_widget(
                        DescritivosWidget,
                        "parte_tecnica",
                        "descritivos_terceiros",
                    )
                elif subitem_id == "descritivos_rh":
                    self._process_events_multiple()
                    from src.parte_tecnica.descritivos_rh.View import DescritivosWidget

                    self._process_events_multiple()
                    self._navigate_to_simple_widget(
                        DescritivosWidget,
                        "parte_tecnica",
                        "descritivos_rh",
                    )
                elif subitem_id == "modelos_documentos":
                    if not self._can_access_modelos_documentos():
                        self.menu.set_navigation_locked(False)
                        self.hide_content_loading()
                        print("Acesso negado para configuracao de modelos de documentos.")
                        return

                    self._process_events_multiple()
                    from src.parte_tecnica.modelos_documentos.View import ModelosDocumentosWidget
                    self._process_events_multiple()
                    self._navigate_to_simple_widget(
                        ModelosDocumentosWidget,
                        "parte_tecnica",
                        "modelos_documentos",
                    )
                else:
                    self.menu.set_navigation_locked(False)
                    self.hide_content_loading()
                    print(f"Subitem de menu desconhecido: {parent_id}/{subitem_id}")
                return

            self.menu.set_navigation_locked(False)
            self.hide_content_loading()
            print(f"Subitem de menu desconhecido: {parent_id}/{subitem_id}")
        except Exception as e:
            self.menu.set_navigation_locked(False)
            self.hide_content_loading()
            print(f"Erro na navegacao de subitem: {e}")
            import traceback

            traceback.print_exc()

    def _has_valid_selection(self) -> bool:
        if self.cliente_id and self.produto_id:
            return True
        return self.is_selection_complete()

    @staticmethod
    def _can_access_modelos_documentos() -> bool:
        return str(get_user_atuacao() or "").strip().lower() != "consultor"
    def _handle_subitem_navigation(self, subitem_id: str):
        pass

    def _get_current_page_menu_item(self) -> str:
        return "home"

    def _sync_selector_with_data(self):
        pass

    def _sync_menu_expansion(self):
        if not self.menu:
            return

        current_item, current_subitem = self._get_current_menu_position()

        if current_subitem:
            self.menu.set_active_subitem(current_item, current_subitem)
        elif current_item:
            self.menu.set_active_item(current_item)

    def _get_current_menu_position(self) -> tuple[str, str | None]:
        return (self.active_menu_item, None)

    def _update_menu_state(self):
        self._update_sidebar_state()

    def _on_selection_complete(self, selection: dict):
        self.cliente_id = selection.get("cliente_id")
        self.cliente_nome = selection.get("cliente_nome")
        self.produto_id = selection.get("produto_id")
        self.produto_nome = selection.get("produto_nome")
        self.produto_ano = selection.get("produto_ano")

        self._update_menu_state()
        self._on_selection_changed()

    def _on_selection_cleared(self):
        self._update_menu_state()

    def _on_selection_changed(self):
        for widget in self._content_widgets:
            if hasattr(widget, "reload_data") and callable(getattr(widget, "reload_data")):
                try:
                    widget.reload_data()
                except Exception as e:
                    print(f"Erro ao recarregar dados do widget {widget.__class__.__name__}: {e}")
                    import traceback

                    traceback.print_exc()

    def add_content_widget(self, widget):
        super().add_content_widget(widget)
        self._content_widgets.append(widget)

    def lock_selector(self, reason: str = "", widget: Optional[QWidget] = None):
        self.set_selector_locked(True, reason, widget)

    def unlock_selector(self):
        self.set_selector_locked(False)

