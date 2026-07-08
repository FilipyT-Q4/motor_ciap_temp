import os

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import QPushButton, QMessageBox, QAbstractButton
from typing import Callable, cast

from parser.carrega_excel import normalizar_headers, selecionar_e_carregar_arquivo_excel, selecionar_e_carregar_arquivo_excel_pyside
from parser.sped_parser import selecionar_arquivo_base_sped_individual
from helpers import get_arquivos_dir

from gui.components.nav import QuantumNav
from gui.components import FileSelectionCard, ProgressBadge
from gui.inicio.styles import (
    FONT_FAMILY,
    COLOR_PRIMARY,
    COLOR_MUTED,
    COLOR_BODY_BG,
    footer_button_stylesheet,
)


try:
    from widgets.quantum_button import QuantumButton
except Exception:
    QuantumButton = None


class InicioFrame(QuantumNav):
    FONT_FAMILY = FONT_FAMILY

    BODY_START_Y = 88

    CARD_Y = 168
    CARD_H = 68
    CARD_GAP = 7

    CARD_LEFT_MARGIN = 68
    CARD_RIGHT_MARGIN = 68

    # Em fullscreen, isso evita que o bloco fique exageradamente largo.
    CARD_MAX_W = 1050

    # Empurra o grupo um pouco para baixo/centro visual em telas grandes.
    FULLSCREEN_VERTICAL_SHIFT = 26

    PROGRESS_W = 205
    PROGRESS_H = 48
    PROGRESS_TOP_Y = 92
    PROGRESS_RIGHT_MARGIN = 8

    BACK_BUTTON_Y = 540
    FOOTER_BUTTON_W = 118
    FOOTER_BUTTON_H = 34

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.info_arquivos = {}
        self.info_cabecalhos = {}

        self.progress_badge = ProgressBadge(total=5)

        self.card_pasta_sped = FileSelectionCard(
            self,
            1,
            "Pasta SPED",
            "Selecione a pasta onde estão os arquivos SPED",
            "Selecionar",
            self.carregar_sped,
            icon_name="pasta.svg",
            show_header_selector=False,
        )

        self.card_arquivo_sped = FileSelectionCard(
            self,
            2,
            "Arquivo SPED",
            "Selecione o arquivo SPED base",
            "Selecionar",
            self.carregar_sped,
            icon_name="arquivo.svg",
            show_header_selector=False,
        )

        self.card_bd_ciap = FileSelectionCard(
            self,
            3,
            "Base de dados CIAP",
            "Selecione o arquivo Base de Dados CIAP",
            "Selecionar",
            self.carregar_bd_ciap,
            icon_name="excel.svg",
            show_header_selector=True,
        )

        self.card_fator_ciap = FileSelectionCard(
            self,
            4,
            "Fator CIAP",
            "Selecione o arquivo Fator CIAP",
            "Selecionar",
            self.carregar_fator_ciap,
            icon_name="excel.svg",
            show_header_selector=True,
        )

        self.card_bd_reg = FileSelectionCard(
            self,
            5,
            "Base de Dados Reg 0190",
            "Selecione o arquivo Base de Dados Reg 0190",
            "Selecionar",
            self.carregar_bd_reg,
            icon_name="excel.svg",
            show_header_selector=True,
        )

        self.cards = [
            self.card_arquivo_sped,
            self.card_pasta_sped,
            self.card_bd_ciap,
            self.card_fator_ciap,
            self.card_bd_reg,
        ]

        self.btn_voltar = self._create_footer_button(
            "Voltar",
            self._voltar,
            primary=False,
        )

        self.btn_confirmar = self._create_footer_button(
            "Continuar",
            self.carregar_dados,
            primary=True,
        )

        self.position_page_widgets()

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def draw_page_content(self, painter):
        self._draw_white_body_background(painter)
        self._draw_page_title(painter)
        self._draw_progress_badge(painter)

    def _draw_white_body_background(self, painter):
        painter.save()

        y = self._header_y(self.BODY_START_Y)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(COLOR_BODY_BG))
        painter.drawRect(QRectF(0, y, self.width(), self.height() - y))

        painter.restore()

    def _draw_page_title(self, painter):
        painter.save()

        scale = self._font_scale()
        title_rect, subtitle_rect, alignment = self._responsive_title_rects()

        title_font = QFont(self.FONT_FAMILY)
        title_font.setPixelSize(max(18, round(25 * scale)))
        title_font.setBold(True)

        painter.setFont(title_font)
        painter.setPen(QColor(COLOR_PRIMARY))

        painter.drawText(
            title_rect,
            alignment | Qt.AlignmentFlag.AlignVCenter,
            "Selecione os arquivos necessários",
        )

        subtitle_font = QFont(self.FONT_FAMILY)
        subtitle_font.setPixelSize(max(12, round(16 * scale)))
        subtitle_font.setWeight(QFont.Weight.Light)

        painter.setFont(subtitle_font)
        painter.setPen(QColor(COLOR_MUTED))

        painter.drawText(
            subtitle_rect,
            alignment | Qt.AlignmentFlag.AlignTop,
            "Para iniciar o processamento, informe os arquivos abaixo.\n"
            "Cada item será marcado automaticamente após a seleção.",
        )

        painter.restore()

    def _draw_progress_badge(self, painter):
        self.progress_badge.draw(
            painter=painter,
            rect=self._progress_rect(),
            selected=self._selected_count(),
            scale=self._font_scale(),
        )

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def position_page_widgets(self):
        card_rects = self._responsive_card_rects()

        for card, rect in zip(self.cards, card_rects):
            card.setGeometry(rect.toRect())
            card.position_children()
            card.raise_()

        self.btn_voltar.setGeometry(self._responsive_footer_back_rect().toRect())
        self.btn_confirmar.setGeometry(
            self._responsive_footer_continue_rect().toRect()
        )

        self._apply_footer_button_styles()

        self.btn_voltar.raise_()
        self.btn_confirmar.raise_()

    def _responsive_title_rects(self):
        scale = self._ui_scale()
        card_rect = self._responsive_card_rects()[0]

        is_small_screen = self.width() < 900 * scale

        title_w = min(560 * scale, card_rect.width())
        subtitle_w = min(620 * scale, card_rect.width())

        if is_small_screen:
            # Mais para a direita em tela pequena.
            x = card_rect.x() + 78 * scale
            alignment = Qt.AlignmentFlag.AlignLeft
        else:
            # Centralizado com o container em tela grande.
            x = card_rect.x() + (card_rect.width() - title_w) / 2
            alignment = Qt.AlignmentFlag.AlignCenter

        title_rect = QRectF(
            x,
            self._y(96),
            title_w,
            34 * scale,
        )

        subtitle_rect = QRectF(
            x if is_small_screen else card_rect.x() + (card_rect.width() - subtitle_w) / 2,
            self._y(126),
            subtitle_w,
            46 * scale,
        )

        return title_rect, subtitle_rect, alignment

    def _responsive_card_rects(self):
        scale = self._ui_scale()

        left = self.CARD_LEFT_MARGIN * scale
        right = self.width() - self.CARD_RIGHT_MARGIN * scale

        available_w = right - left
        max_w = self.CARD_MAX_W * scale

        card_w = min(available_w, max_w)

        # Centraliza melhor o container em fullscreen.
        x = (self.width() - card_w) / 2

        card_h = self.CARD_H * scale
        gap = self.CARD_GAP * scale

        base_y = self._y(self.CARD_Y)

        if self.width() > 1100 * scale and self.height() > 700 * scale:
            base_y += self.FULLSCREEN_VERTICAL_SHIFT * scale

        rects = []

        for index in range(len(self.cards)):
            y = base_y + index * (card_h + gap)
            rects.append(QRectF(x, y, card_w, card_h))

        return rects

    def _responsive_footer_back_rect(self):
        scale = self._ui_scale()
        card_rect = self._responsive_card_rects()[0]

        width = self.FOOTER_BUTTON_W * scale
        height = self.FOOTER_BUTTON_H * scale

        x = card_rect.x()
        y = self._footer_y()

        return QRectF(x, y, width, height)

    def _responsive_footer_continue_rect(self):
        scale = self._ui_scale()
        card_rect = self._responsive_card_rects()[0]

        width = self.FOOTER_BUTTON_W * scale
        height = self.FOOTER_BUTTON_H * scale

        x = card_rect.right() - width
        y = self._footer_y()

        return QRectF(x, y, width, height)

    def _footer_y(self):
        scale = self._ui_scale()
        last_card = self._responsive_card_rects()[-1]

        footer_from_design = self._y(self.BACK_BUTTON_Y)
        footer_below_cards = last_card.bottom() + 18 * scale

        return max(footer_from_design, footer_below_cards)

    def _progress_rect(self):
        scale = self._ui_scale()

        width = self.PROGRESS_W * scale
        height = self.PROGRESS_H * scale

        right = self.width() - self.PROGRESS_RIGHT_MARGIN * scale
        x = right - width
        y = self._y(self.PROGRESS_TOP_Y)

        return QRectF(x, y, width, height)

    # ------------------------------------------------------------------
    # Buttons
    # ------------------------------------------------------------------

    def _create_footer_button(
        self,
        text: str,
        callback: Callable[[], None],
        primary: bool,
    ) -> QAbstractButton:
        if QuantumButton is not None:
            factory_names = (
                ["primary", "infoPrimary"]
                if primary
                else ["secondaryOutline", "infoSecondary"]
            )

            for name in factory_names:
                factory = getattr(QuantumButton, name, None)

                if callable(factory):
                    try:
                        button = cast(
                            QAbstractButton,
                            factory(
                                text,
                                self,
                                padding="0px",
                                font_size="12px",
                                disable_min_size=True,
                            ),
                        )
                    except TypeError:
                        try:
                            button = cast(QAbstractButton, factory(text, self))
                        except TypeError:
                            continue

                    button.clicked.connect(callback)
                    button.setCursor(Qt.CursorShape.PointingHandCursor)
                    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                    return button

        button = QPushButton(text, self)
        button.clicked.connect(callback)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return button

    def _apply_footer_button_styles(self):
        scale = self._font_scale()

        self.btn_voltar.setStyleSheet(
            footer_button_stylesheet(scale=scale, primary=False)
        )

        self.btn_confirmar.setStyleSheet(
            footer_button_stylesheet(scale=scale, primary=True)
        )

    # ------------------------------------------------------------------
    # File loading
    # ------------------------------------------------------------------

    def carregar_sped(self):
        try:
            arquivo_base, mes, ano = selecionar_arquivo_base_sped_individual()

            if not arquivo_base:
                self.card_pasta_sped.set_selected_file("")
                self.card_arquivo_sped.set_selected_file("")
                self._show_error("Erro", "Erro ao carregar arquivo base.")
                return

        except Exception as e:
            self._show_error("Erro", str(e))
            return

        pasta_arquivos_sped = os.path.dirname(arquivo_base)
        arquivos_sped = get_arquivos_dir(pasta_arquivos_sped, "txt")

        self.card_pasta_sped.set_selected_file(pasta_arquivos_sped)
        self.card_arquivo_sped.set_selected_file(arquivo_base)

        self.info_arquivos["sped"] = (arquivos_sped, arquivo_base, mes, ano)

        self._show_info(
            "Sucesso",
            f"SPED de {mes:02d}/{ano} carregado com sucesso!",
        )
        self.update()

    def carregar_planilha(self, titulo, card, chave):
        try:
            df_planilha, caminho = selecionar_e_carregar_arquivo_excel_pyside(
                f"Selecione o arquivo: '{titulo}'"
            )

            if df_planilha.empty or not caminho:
                card.set_selected_file("")
                card.set_excel_preview(None)
                self._show_error(
                    "Erro",
                    f"Erro ao carregar planilha '{titulo}'.",
                )
                return None

        except Exception as e:
            self._show_error("Erro", str(e))
            return None

        card.set_selected_file(caminho)
        card.set_excel_preview(df_planilha)

        self.info_cabecalhos[chave] = card.selected_header_row()

        if card.header_combo_callback is not None:
            card.header_combo.currentIndexChanged.disconnect(card.header_combo_callback)

        card.header_combo_callback = (
            lambda _index, c=card, k=chave: self._atualizar_cabecalho(k, c)
        )

        card.header_combo.currentIndexChanged.connect(card.header_combo_callback)

        self._show_info("Sucesso", f"Arquivo '{titulo}' carregado com sucesso!")
        self.update()

        return df_planilha

    def carregar_bd_ciap(self):
        self.info_arquivos["bdciap"] = self.carregar_planilha(
            titulo="Base dados CIAP",
            card=self.card_bd_ciap,
            chave="bdciap",
        )

    def carregar_fator_ciap(self):
        self.info_arquivos["fatorciap"] = self.carregar_planilha(
            titulo="Fator CIAP",
            card=self.card_fator_ciap,
            chave="fatorciap",
        )

    def carregar_bd_reg(self):
        self.info_arquivos["bdreg"] = self.carregar_planilha(
            titulo="Base dados Reg 0190",
            card=self.card_bd_reg,
            chave="bdreg",
        )

    def _df_comecando_na_linha_escolhida(self, chave):
        df = self.info_arquivos.get(chave)

        if df is None:
            return None

        linha_escolhida = self.info_cabecalhos.get(chave)

        if linha_escolhida is None:
            return df

        try:
            header_index = int(linha_escolhida) - 1
        except Exception:
            return df

        if header_index < 0:
            header_index = 0

        if header_index >= len(df):
            return df

        df_processado = df.copy()

        # A linha escolhida vira o header.
        novos_headers = df_processado.iloc[header_index].tolist()

        # Os dados começam depois da linha do header.
        df_processado = df_processado.iloc[header_index + 1:].reset_index(drop=True)

        df_processado.columns = novos_headers

        try:
            df_processado = normalizar_headers(df_processado)
        except NameError:
            pass

        return df_processado

    def carregar_dados(self):
        try:
            self._validar_arquivos_carregados()

            arquivos_sped, arquivo_base, mes, ano = self.info_arquivos["sped"]

            planilhas = {
                "ciap": self._df_comecando_na_linha_escolhida("bdciap"),
                "fator": self._df_comecando_na_linha_escolhida("fatorciap"),
                "reg_0190": self._df_comecando_na_linha_escolhida("bdreg"),
            }

            exec_frame = self.controller.frames["ExecucaoFrame"]
            exec_frame.set_dados(
                planilhas,
                arquivos_sped,
                arquivo_base,
                mes,
                ano,
            )

            self._show_info("Sucesso", "Arquivos carregados com sucesso!")
            self.controller.show_frame("ExecucaoFrame")

        except Exception as e:
            self._show_error("Erro", str(e))

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------

    def _atualizar_cabecalho(self, chave, card):
        self.info_cabecalhos[chave] = card.selected_header_row()

    def _selected_count(self):
        selected = 0

        if self.info_arquivos.get("sped") is not None:
            selected += 2

        if self.info_arquivos.get("bdciap") is not None:
            selected += 1

        if self.info_arquivos.get("fatorciap") is not None:
            selected += 1

        if self.info_arquivos.get("bdreg") is not None:
            selected += 1

        return selected

    def _validar_arquivos_carregados(self):
        obrigatorios = {
            "sped": "SPED",
            "bdciap": "Base dados CIAP",
            "fatorciap": "Fator CIAP",
            "bdreg": "Base dados Reg 0190",
        }

        faltando = []

        for chave, nome in obrigatorios.items():
            valor = self.info_arquivos.get(chave)

            if valor is None:
                faltando.append(nome)

        if faltando:
            raise ValueError(
                "Arquivos obrigatórios não carregados:\n\n"
                + "\n".join(f"- {nome}" for nome in faltando)
            )

    def _voltar(self):
        self.controller.show_frame("HomeFrame")

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    def _show_info(self, title, message):
        QMessageBox.information(self, title, message)

    def _show_error(self, title, message):
        QMessageBox.critical(self, title, message)