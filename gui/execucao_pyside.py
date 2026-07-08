from pathlib import Path
import os
import pandas as pd
from PySide6.QtWidgets import (QFrame, QLabel, QPushButton, QProgressBar, 
QDialog, QVBoxLayout, QHBoxLayout,QWidget, QSizePolicy,  QGraphicsBlurEffect, QMessageBox, QApplication)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QTimer

from gerador.bloco_g import *
from gerador.outros_blocos import *
from saida.valida_excel import *
from saida.txt_entrega import gerar_txt_final_com_insercao

ASSETS = Path(__file__).parent.parent / "assets"

class ExecucaoFrame(QFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        self.planilhas = None
        self.arquivos_sped = None
        self.arquivo_base = None
        self.mes = None
        self.ano = None

        self.popup = None
        self.status = None
        self.progress = None

        self.erros_validacao = []

        self.setObjectName("ExecucaoFrame")

        self.interface()
        self.aplicar_estilos()
        self.overlay_progresso()
        self.processando()

    # INTERFACE VISUAL

    def interface(self):
        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setContentsMargins(0, 0, 0, 0)
        self.layout_principal.setSpacing(0)

        self.header()
        self.conteudo()
        self.rodape()

    def header(self):
        self.header = QFrame()
        self.header.setObjectName("Header")
        self.header.setFixedHeight(70)

        self.header_bg = QLabel(self.header)
        self.header_bg.setPixmap(QPixmap(str(ASSETS / "fundo-motor-ciap.png")))
        
        layout_header = QHBoxLayout(self.header)
        layout_header.setContentsMargins(16, 0, 16, 0)

        self.titulo_header = QLabel("Motor Ciap - Execução")
        self.titulo_header.setObjectName("TituloHeader")

        self.logo = QLabel()
        self.logo.setObjectName("LogoHeader")
        self.logo.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        logo_quantum4 = QPixmap(str(ASSETS / "Quantum4_Principal_White 1.png"))
        logo_quantum4 = logo_quantum4.scaled(
            130,
            45,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.logo.setPixmap(logo_quantum4)

        layout_header.addWidget(self.titulo_header)
        layout_header.addStretch()
        layout_header.addWidget(self.logo)

        self.layout_principal.addWidget(self.header)
    
    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "header_bg"):
            self.header_bg.setGeometry(0, 0, self.width(), 70)
        if hasattr(self, "overlay"):
            self.overlay.setGeometry(self.rect())

    def conteudo(self):
        self.conteudo = QFrame()
        self.conteudo.setObjectName("Conteudo")

        layout_conteudo = QVBoxLayout(self.conteudo)
        layout_conteudo.setContentsMargins(58, 28, 58, 10)
        layout_conteudo.setSpacing(14)

        self.titulo = QLabel("Comece a automação")
        self.titulo.setObjectName("TituloConteudo")
        self.titulo.setAlignment(Qt.AlignCenter)

        self.subtitulo = QLabel(
            "Execute o processo para validar os dados e gerar automaticamente."
        )
        self.subtitulo.setObjectName("SubtituloConteudo")
        self.subtitulo.setAlignment(Qt.AlignCenter)

        layout_conteudo.addWidget(self.titulo)
        layout_conteudo.addWidget(self.subtitulo)

        layout_conteudo.addSpacing(22)

        self.card = QFrame()
        self.card.setObjectName("CardResultado")
        self.card.setMinimumHeight(170)

        self.layout_card = QVBoxLayout(self.card)
        self.layout_card.setContentsMargins(18, 18, 18, 18)
        self.layout_card.setSpacing(8)

        self.icone = QLabel()
        self.icone.setObjectName("IconeStatus")
        self.icone.setAlignment(Qt.AlignCenter)
        self.icone.setFixedSize(46, 46)

        self.titulo_status = QLabel()
        self.titulo_status.setObjectName("TituloStatus")
        self.titulo_status.setAlignment(Qt.AlignCenter)

        self.descricao_status = QLabel()
        self.descricao_status.setObjectName("DescricaoStatus")
        self.descricao_status.setAlignment(Qt.AlignCenter)
        self.descricao_status.setWordWrap(True)

        self.area_erros = QWidget()
        self.area_erros.setObjectName("AreaErros")

        self.layout_erros = QVBoxLayout(self.area_erros)
        self.layout_erros.setContentsMargins(0, 8, 0, 0)
        self.layout_erros.setSpacing(8)

        self.area_botoes_geracao = QWidget()
        self.layout_botoes_geracao = QHBoxLayout(self.area_botoes_geracao)
        self.layout_botoes_geracao.setContentsMargins(0, 12, 0, 0)

        self.btn_excel = QPushButton("Gerar Excel")
        self.btn_excel.setObjectName("BtnExcel")
        self.btn_excel.clicked.connect(self.executar_excel)

        self.btn_txt = QPushButton("Gerar Txt")
        self.btn_txt.setObjectName("BtnTxt")
        self.btn_txt.clicked.connect(self.executar_txt)

        self.layout_botoes_geracao.addStretch()
        self.layout_botoes_geracao.addWidget(self.btn_excel)
        self.layout_botoes_geracao.addStretch()
        self.layout_botoes_geracao.addWidget(self.btn_txt)
        self.layout_botoes_geracao.addStretch()

        self.layout_card.addWidget(self.icone, alignment=Qt.AlignCenter)
        self.layout_card.addWidget(self.titulo_status)
        self.layout_card.addWidget(self.descricao_status)
        self.layout_card.addWidget(self.area_erros)
        self.layout_card.addWidget(self.area_botoes_geracao)

        layout_conteudo.addWidget(self.card)

        self.layout_principal.addWidget(self.conteudo, stretch=1)

    def rodape(self):
        self.rodape = QFrame()
        self.rodape.setObjectName("Rodape")
        self.rodape.setFixedHeight(70)

        layout_rodape = QHBoxLayout(self.rodape)
        layout_rodape.setContentsMargins(58, 0, 58, 24)

        self.btn_voltar = QPushButton("Voltar")
        self.btn_voltar.setObjectName("BtnVoltar")
        self.btn_voltar.clicked.connect(self.voltar)

        self.btn_reprocessar = QPushButton("Reprocessar")
        self.btn_reprocessar.setObjectName("BtnReprocessar")
        self.btn_reprocessar.clicked.connect(self.reprocessar)

        layout_rodape.addWidget(self.btn_voltar)
        layout_rodape.addStretch()
        layout_rodape.addWidget(self.btn_reprocessar)

        self.layout_principal.addWidget(self.rodape)

    # ESTADOS VISUAIS PROCESSANDO/SUCESSO/ERRO

    def processando(self):
        self.limpar_erros()

        self.icone.setText("◔")
        self.icone.setProperty("estado", "processando")

        self.titulo_status.setText("Processando")
        self.descricao_status.setText(
            "O arquivo aparecerá baixado na pasta Motor Ciap com o nome saída validação."
        )

        self.area_erros.hide()
        self.area_botoes_geracao.show()
        self.btn_reprocessar.show()

        self.atualizar_estilo_dinamico()

    def sucesso(self):
        self.limpar_erros()

        self.icone.setText("✓")
        self.icone.setProperty("estado", "sucesso")

        self.titulo_status.setText("Resultado satisfatório")
        self.descricao_status.setText("Tudo pronto para gerar os arquivos.")

        self.area_erros.hide()
        self.area_botoes_geracao.show()
        self.btn_reprocessar.show()

        self.atualizar_estilo_dinamico()

    def erro(self, erros):
        self.limpar_erros()

        self.icone.setText("!")
        self.icone.setProperty("estado", "erro")

        self.titulo_status.setText("Resultado insatisfatório")
        self.descricao_status.setText(
            "Erro na validação dos dados. Confira o arquivo enviado e a seleção do cabeçalho."
        )

        for erro in erros:
            self.adicionar_erro(erro)

        self.area_erros.show()
        self.area_botoes_geracao.hide()
        self.btn_reprocessar.show()

        self.atualizar_estilo_dinamico()

    def adicionar_erro(self, texto):
        linha_erro = QFrame()
        linha_erro.setObjectName("LinhaErro")

        layout = QHBoxLayout(linha_erro)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        icone = QLabel("!")
        icone.setObjectName("IconeErroPequeno")
        icone.setAlignment(Qt.AlignCenter)
        icone.setFixedSize(18, 18)

        label = QLabel(texto)
        label.setObjectName("TextoErro")
        label.setWordWrap(True)

        layout.addWidget(icone)
        layout.addWidget(label, stretch=1)

        self.layout_erros.addWidget(linha_erro)

    def limpar_erros(self):
        while self.layout_erros.count():
            item = self.layout_erros.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def atualizar_estilo_dinamico(self):
        self.icone.style().unpolish(self.icone)
        self.icone.style().polish(self.icone)
        self.icone.update()

    
    # ESTILOS SEGUINDO O DESING PROPOSTO
    def aplicar_estilos(self):
        self.setStyleSheet("""
            QFrame#ExecucaoFrame {
                background-color: #ffffff;
            }

            QFrame#Header {
                background-color: #29457f;
                border-bottom: 3px solid #d8e4ff;
            }

            QLabel#TituloHeader {
                color: white;
                font-size: 22px;
                font-weight: 700;
                background: transparent;
            }

            QLabel#LogoHeader {
                background: transparent;
            }

            QFrame#Conteudo {
                background-color: white;
            }

            QLabel#TituloConteudo {
                color: #28457f;
                font-size: 18px;
                font-weight: 700;
            }

            QLabel#SubtituloConteudo {
                color: #6e7da6;
                font-size: 13px;
            }

            QFrame#CardResultado {
                background-color: white;
                border-radius: 8px;
                border: 1px solid #f0f1f5;
            }

            QLabel#IconeStatus {
                border-radius: 23px;
                font-size: 28px;
                font-weight: 800;
            }

            QLabel#IconeStatus[estado="processando"] {
                color: white;
                background-color: #8bbcff;
            }

            QLabel#IconeStatus[estado="sucesso"] {
                color: white;
                background-color: #2d477f;
            }

            QLabel#IconeStatus[estado="erro"] {
                color: white;
                background-color: #2d477f;
            }

            QLabel#TituloStatus {
                color: #2d477f;
                font-size: 16px;
                font-weight: 500;
            }

            QLabel#DescricaoStatus {
                color: #50669d;
                font-size: 11px;
            }

            QPushButton {
                border-radius: 8px;
                font-size: 10px;
                font-weight: 700;
                min-height: 27px;
                min-width: 86px;
                padding-left: 12px;
                padding-right: 12px;
            }

            QPushButton#BtnExcel {
                background-color: #137749;
                color: white;
                border: none;
            }

            QPushButton#BtnExcel:hover {
                background-color: #0f633c;
            }

            QPushButton#BtnTxt {
                background-color: #344b86;
                color: white;
                border: none;
            }

            QPushButton#BtnTxt:hover {
                background-color: #263b6c;
            }

            QPushButton#BtnVoltar {
                background-color: white;
                color: #344b86;
                border: 1px solid #344b86;
                min-width: 90px;
            }

            QPushButton#BtnVoltar:hover {
                background-color: #eef3ff;
            }

            QPushButton#BtnReprocessar {
                background-color: #344b86;
                color: white;
                border: none;
                min-width: 105px;
            }

            QPushButton#BtnReprocessar:hover {
                background-color: #263b6c;
            }

            QFrame#LinhaErro {
                background-color: #fff3c9;
                border-radius: 8px;
            }

            QLabel#IconeErroPequeno {
                background-color: #ffad6b;
                color: white;
                border-radius: 9px;
                font-size: 11px;
                font-weight: 800;
            }

            QLabel#TextoErro {
                color: #f28b45;
                font-size: 10px;
            }
                           
            QWidget#OverlayProgresso {
                background-color: rgba(255, 255, 255, 150);
            }

            QFrame#CardProgresso {
                background-color: white;
                border-radius: 14px;
                border: 1px solid #e5ecff;
            }

            QLabel#TituloProgresso {
                color: #28457f;
                font-size: 17px;
                font-weight: 700;
                background: transparent;
            }

            QLabel#StatusProgresso {
                color: #50669d;
                font-size: 12px;
                font-weight: 500;
                background: transparent;
            }

            QLabel#PercentualProgresso {
                color: #28457f;
                font-size: 13px;
                font-weight: 700;
                background: transparent;
            }

            QProgressBar {
                border: 1px solid #d8e4ff;
                border-radius: 10px;
                background-color: #eef3ff;
                height: 20px;
            }

            QProgressBar::chunk {
                background-color: #344b86;
                border-radius: 10px;
            }
        """)
    def overlay_progresso(self):
        self.overlay = QWidget(self)
        self.overlay.setObjectName("OverlayProgresso")
        self.overlay.hide()

        layout_overlay = QVBoxLayout(self.overlay)
        layout_overlay.setContentsMargins(0, 0, 0, 0)
        layout_overlay.setAlignment(Qt.AlignCenter)

        self.card_progresso = QFrame()
        self.card_progresso.setObjectName("CardProgresso")
        self.card_progresso.setFixedSize(390, 190)

        layout_card = QVBoxLayout(self.card_progresso)
        layout_card.setContentsMargins(30, 24, 30, 24)
        layout_card.setSpacing(12)

        self.titulo_progresso = QLabel("Gerando arquivos")
        self.titulo_progresso.setObjectName("TituloProgresso")
        self.titulo_progresso.setAlignment(Qt.AlignCenter)

        self.status = QLabel("Iniciando geração...")
        self.status.setObjectName("StatusProgresso")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setWordWrap(True)

        self.progress = QProgressBar()
        self.progress.setMinimum(0)
        self.progress.setMaximum(100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(20)

        layout_card.addWidget(self.titulo_progresso)
        layout_card.addWidget(self.status)
        layout_card.addWidget(self.progress)

        layout_overlay.addWidget(self.card_progresso)

        self.overlay.setGeometry(self.rect())
        self.overlay.raise_()

    def testar_barra_progresso(self):
        self.popup_progresso()

        self.valor_teste_progresso = 0

        self.timer_progresso = QTimer(self)
        self.timer_progresso.timeout.connect(self._atualizar_teste_progresso)
        self.timer_progresso.start(50)

    def _atualizar_teste_progresso(self):
        self.valor_teste_progresso += 1

        self.barra_de_progresso(
            self.valor_teste_progresso,
            "Testando progresso..."
        )

        if self.valor_teste_progresso >= 100:
            self.timer_progresso.stop()
            self.barra_de_progresso(100, "Teste finalizado")

            QTimer.singleShot(700, self.fechar_progresso)

    def popup_progresso(self):
        self.progress.setValue(0)

        self.status.setText("Iniciando geração...")

        self.ativar_blur_fundo()

        self.overlay.setGeometry(self.rect())
        self.overlay.show()
        self.overlay.raise_()

        QApplication.processEvents()

    def barra_de_progresso(self, valor_progresso, text=""):
        if self.progress:
            self.progress.setValue(valor_progresso)

        if self.status:
            self.status.setText(text)

        QApplication.processEvents()

    def fechar_progresso(self):
        if hasattr(self, "overlay"):
            self.overlay.hide()

        self.desativar_blur_fundo()
        QApplication.processEvents()
    
    def ativar_blur_fundo(self):
        self._blur_effects = []

        for widget in [self.header, self.conteudo, self.rodape]:
            efeito = QGraphicsBlurEffect()
            efeito.setBlurRadius(4)

            widget.setGraphicsEffect(efeito)
            self._blur_effects.append(efeito)


    def desativar_blur_fundo(self):
        for widget in [self.header, self.conteudo, self.rodape]:
            widget.setGraphicsEffect(None)

        self._blur_effects = []

    def set_dados(self, planilhas, arquivos_sped, arquivo_base, mes, ano):
        self.planilhas = planilhas
        self.arquivos_sped = arquivos_sped
        self.arquivo_base = arquivo_base
        self.mes = mes
        self.ano = ano

    def executar_excel(self):
        if not self.planilhas:
            QMessageBox.warning(self,"Atenção", "Nenhum dado carregado.")
            return

        try:
            self.popup_progresso()
            self.barra_de_progresso(5, "Carregando planilhas...")
        
            df_ciap = self.planilhas["ciap"].copy()
            df_fator = self.planilhas["fator"].copy()
            df_0190 = self.planilhas["reg_0190"].copy()

            log_erros = []

            # ============================
            # Separação de itens
            # ============================
            self.barra_de_progresso(10, "Separando itens...")
            df_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() == "sim"
            ]

            df_nao_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() != "sim"
            ]

            self.barra_de_progresso(20, "Processando itens não novos...")
            # ==========================================================
            # 🔵 NÃO NOVOS
            # ==========================================================

            registros_g125_nao, linhas_nao = gerar_g125(
                df_nao_novos,
                mes=self.mes,
                ano=self.ano,
                modo="nao_novo"
            )

            g110_nao = None
            if registros_g125_nao:
                g110_nao = gerar_g110(
                    registros_g125_nao,
                    df_fator,
                    df_ciap,
                    linhas_nao,
                    mes=self.mes,
                    ano=self.ano,
                    outros_creditos=0,
                    modo="nao_novo"
                )

            bloco_g_nao_novos = gerar_bloco_g_completo(
                registros_g110=g110_nao,
                registros_g125=registros_g125_nao,
                registros_g130=[],
                registros_g140=[],
                registros_g126_map={}
            )
            
            # ==========================================================
            # 🔵 NOVOS
            # ==========================================================
            self.barra_de_progresso(35, "Processando novos itens...")
            registros_g125_novo, linhas_novo = gerar_g125(
                df_novos,
                mes=self.mes,
                ano=self.ano,
                modo="novo"
            )

            registros_g126_map = {}
            registros_g126_lista = []
            total_aprop = 0
            registros_g130 = []
            registros_g140 = []
            registros_g130_map = {}
            registros_g140_map = {}
            g110_novo = None
            bloco_g_novos = []

            # 🔐 Só executa se houver registros G125 novos válidos
            if registros_g125_novo and not linhas_novo.empty and "cod_item_sped" in linhas_novo.columns:

                registros_g126_map, registros_g126_lista, total_aprop = gerar_g126(
                    df_fator,
                    df_novos,
                    linhas_novo,
                    mes=self.mes,
                    ano=self.ano
                )

                registros_g130, registros_g130_map = gerar_g130(
                    linhas_novo,
                    self.arquivos_sped,
                    log_erros=log_erros,
                    retornar_mapa=True
                )

                registros_g140, registros_g140_map = gerar_g140(
                    linhas_novo,
                    self.arquivos_sped,
                    log_erros=log_erros,
                    retornar_mapa=True
                )

                g110_novo = gerar_g110(
                    registros_g125_novo,
                    df_fator,
                    df_ciap,
                    linhas_novo,
                    mes=self.mes,
                    ano=self.ano,
                    outros_creditos=total_aprop,
                    modo="novo"
                )

                bloco_g_novos = gerar_bloco_g_completo(
                    registros_g110=g110_novo,
                    registros_g125=registros_g125_novo,
                    registros_g130=registros_g130,
                    registros_g140=registros_g140,
                    registros_g126_map=registros_g126_map,
                    registros_g130_map=registros_g130_map,
                    registros_g140_map=registros_g140_map
                )
            
            # ==========================================================
            # 🔵 CONSOLIDADO
            # ==========================================================
            self.barra_de_progresso(50, "Consolidando Bloco G...")

            if g110_nao and g110_novo:
                g110_consolidado = consolidar_g110(g110_nao, g110_novo)
            elif g110_nao:
                g110_consolidado = g110_nao
            elif g110_novo:
                g110_consolidado = g110_novo
            else:
                raise ValueError("Nenhum registro G125 encontrado para gerar o G110.")

            bloco_g_completo = gerar_bloco_g_consolidado(
                g110_consolidado=g110_consolidado,
                registros_g125_nao_novos=registros_g125_nao,
                registros_g125_novos=registros_g125_novo,
                registros_g126_map=registros_g126_map,
                registros_g130=registros_g130,
                registros_g140=registros_g140,
                linhas_novos=linhas_novo,
                registros_g130_map=registros_g130_map,
                registros_g140_map=registros_g140_map
            )
            validacao = validar_bloco_g(
                bloco_g_completo,
                self.arquivo_base
            )

            df_validacao = pd.DataFrame(validacao)

            
            # ==========================================================
            # 🔵 ACUMULADORES PARA OUTROS BLOCOS
            # ==========================================================
            self.barra_de_progresso(65, "Gerando demais registros...")

            linhas_utilizadas_total = pd.concat(
                [linhas_nao, linhas_novo],
                ignore_index=True
            )

            registros_g130_total = registros_g130
            registros_g140_total = registros_g140
            registros_g126_total = registros_g126_lista

            # ==========================================================
            # 🔵 DEMAIS BLOCOS
            # ==========================================================

            self.barra_de_progresso(65, "Gerando demais registros...")

            registros_0200, _ = gerar_0200(
                linhas_utilizadas_total,
                self.arquivos_sped,
                log_erros=log_erros
            )

            registros_0300_0305, _, _ = gerar_0300_0305(
                linhas_utilizadas_total,
                df_ciap,
                log_erros
            )

            registros_0150, _ = gerar_0150_completa(
                registros_g130_total,
                self.arquivos_sped
            )

            registros_0190 = gerar_0190(
                df_0190,
                registros_g140_total,
                self.arquivo_base
            )

            registros_0500, _ = gerar_0500(
                df_ciap,
                self.arquivos_sped,
                registros_g126_total,
                mes_atual=self.mes,
                ano_atual=self.ano,
                log_erros=log_erros
            )

            registros_0600, _ = gerar_0600(
                df_ciap,
                self.arquivos_sped,
                registros_g126_total,
                mes_atual=self.mes,
                ano_atual=self.ano
            )

            registros_9900 = gerar_9900(
                bloco_g_completo,
                registros_0200,
                registros_0300_0305,
                registros_0150,
                registros_0190,
                registros_0500,
                registros_0600,
                self.arquivos_sped,
                mes=self.mes,
                ano=self.ano
            )

            # ==========================================================
            # 🔵 EXPORTAÇÃO
            # ==========================================================
            self.barra_de_progresso(90, "Gerando Arquivo Excel...")
            registros_dict = {
                "Bloco_G_Nao_Novos": bloco_g_nao_novos,
                "Bloco_G_Novos": bloco_g_novos,
                "Bloco_G_Completo": bloco_g_completo,
                "0200": registros_0200,
                "0300_0305": registros_0300_0305,
                "0150": registros_0150,
                "0190": registros_0190,
                "0500": registros_0500,
                "0600": registros_0600,
                "9900": registros_9900,
                "Validação": df_validacao
            }

            gerar_excel_validacao("saida_validacao.xlsx", registros_dict)
            gerar_excel_erros(log_erros, nome_arquivo="saida_erros.xlsx")

            self.barra_de_progresso(100, "Finalizado...")
            self.fechar_progresso()
            self.sucesso()

            QMessageBox.information(self,"Sucesso", "Excel de validação gerado com sucesso!")

        except Exception as e:
            self.fechar_progresso()
            self.erro()
            QMessageBox.critical(self, "Erro ao gerar excel", str(e))


    def executar_txt(self):

        if not self.planilhas:
            QMessageBox.warning(self, "Atenção", "Nenhum dado carregado.")
            return


        try:
            self.popup_progresso()
            self.barra_de_progresso(5, "Carregando planilhas...")

            df_ciap = self.planilhas["ciap"].copy()
            df_fator = self.planilhas["fator"].copy()
            df_0190 = self.planilhas["reg_0190"].copy()

            log_erros = []

            # ============================
            # Separação de itens
            # ============================
            self.barra_de_progresso(10, "Separando itens...")
            df_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() == "sim"
            ]

            df_nao_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() != "sim"
            ]
            
            # ==========================================================
            # 🔵 NÃO NOVOS
            # ==========================================================

            self.barra_de_progresso(20, "Processando itens não novos...")
            registros_g125_nao, linhas_nao = gerar_g125(
                df_nao_novos,
                mes=self.mes,
                ano=self.ano,
                modo="nao_novo"
            )

            g110_nao = None
            if registros_g125_nao:
                g110_nao = gerar_g110(
                    registros_g125_nao,
                    df_fator,
                    df_ciap,
                    linhas_nao,
                    mes=self.mes,
                    ano=self.ano,
                    outros_creditos=0,
                    modo="nao_novo"
                )

            # ==========================================================
            # 🔵 NOVOS
            # ==========================================================
            self.barra_de_progresso(10, "Separando itens...")
            registros_g125_novo, linhas_novo = gerar_g125(
                df_novos,
                mes=self.mes,
                ano=self.ano,
                modo="novo"
            )

            registros_g126_map = {}
            registros_g126_lista = []
            total_aprop = 0
            registros_g130 = []
            registros_g140 = []
            registros_g130_map = {}
            registros_g140_map = {}
            g110_novo = None

            # 🔐 Só executa se houver registros G125 novos válidos
            if registros_g125_novo and not linhas_novo.empty and "cod_item_sped" in linhas_novo.columns:

                registros_g126_map, registros_g126_lista, total_aprop = gerar_g126(
                    df_fator,
                    df_novos,
                    linhas_novo,
                    mes=self.mes,
                    ano=self.ano
                )

                registros_g130, registros_g130_map = gerar_g130(
                    linhas_novo,
                    self.arquivos_sped,
                    retornar_mapa=True
                )
                registros_g140, registros_g140_map = gerar_g140(
                    linhas_novo,
                    self.arquivos_sped,
                    retornar_mapa=True
                )

                g110_novo = gerar_g110(
                    registros_g125_novo,
                    df_fator,
                    df_ciap,
                    linhas_novo,
                    mes=self.mes,
                    ano=self.ano,
                    outros_creditos=total_aprop,
                    modo="novo"
                )

            # ==========================================================
            # 🔵 CONSOLIDAÇÃO DO G110
            # ==========================================================
            self.barra_de_progresso(50, "Consolidando Bloco G...")
            if g110_nao and g110_novo:
                g110_consolidado = consolidar_g110(g110_nao, g110_novo)
            elif g110_nao:
                g110_consolidado = g110_nao
            elif g110_novo:
                g110_consolidado = g110_novo
            else:
                raise ValueError("Nenhum registro G125 encontrado para gerar o G110.")

            # ==========================================================
            # 🔵 MONTA BLOCO COMPLETO
            # ==========================================================

            bloco_g_completo = gerar_bloco_g_consolidado(
                g110_consolidado=g110_consolidado,
                registros_g125_nao_novos=registros_g125_nao,
                registros_g125_novos=registros_g125_novo,
                registros_g126_map=registros_g126_map,
                registros_g130=registros_g130,
                registros_g140=registros_g140,
                linhas_novos=linhas_novo,
                registros_g130_map=registros_g130_map,
                registros_g140_map=registros_g140_map
            )

            # ==========================================================
            # 🔵 ACUMULADORES PARA OUTROS BLOCOS
            # ==========================================================

            linhas_utilizadas_total = pd.concat(
                [linhas_nao, linhas_novo],
                ignore_index=True
            )

            registros_g130_total = registros_g130
            registros_g140_total = registros_g140
            registros_g126_total = registros_g126_lista

            # ==========================================================
            # 🔵 DEMAIS REGISTROS
            # ==========================================================
            self.barra_de_progresso(65, "Gerando demais registros...")
            registros_0200, _ = gerar_0200(
                linhas_utilizadas_total,
                self.arquivos_sped
            )

            registros_0300_0305, _, _ = gerar_0300_0305(
                linhas_utilizadas_total,
                df_ciap
            )

            registros_0150, _ = gerar_0150_completa(
                registros_g130_total,
                self.arquivos_sped
            )

            registros_0190 = gerar_0190(
                df_0190,
                registros_g140_total,
                self.arquivo_base
            )

            registros_0500, _ = gerar_0500(
                df_ciap,
                self.arquivos_sped,
                registros_g126_total,
                mes_atual=self.mes,
                ano_atual=self.ano
            )

            registros_0600, _ = gerar_0600(
                df_ciap,
                self.arquivos_sped,
                registros_g126_total,
                mes_atual=self.mes,
                ano_atual=self.ano
            )

            registros_9900 = gerar_9900(
                bloco_g_completo,
                registros_0200,
                registros_0300_0305,
                registros_0150,
                registros_0190,
                registros_0500,
                registros_0600,
                self.arquivos_sped,
                mes=self.mes,
                ano=self.ano
            )

            # ==========================================================
            # 🔵 GERA TXT FINAL
            # ==========================================================
            self.barra_de_progresso(90, "Gerando arquivo TXT...")
            nome_original = os.path.basename(self.arquivo_base)

            # Remove a extensão
            nome_sem_extensao = os.path.splitext(nome_original)[0]

            # Novo nome
            novo_nome = f"{nome_sem_extensao}_BLOCO_G.txt"   
            gerar_txt_final_com_insercao(
                nome_arquivo_txt=novo_nome,
                arquivo_sped_original=self.arquivo_base,
                registros_0150=registros_0150,
                registros_0190=registros_0190,
                registros_0200=registros_0200,
                registros_0300_0305=registros_0300_0305,
                registros_0500=registros_0500,
                registros_0600=registros_0600,
                bloco_g=bloco_g_completo,
                registros_9900=registros_9900
            )

            self.barra_de_progresso(100, "Finalizado...")
            self.fechar_progresso()
            self.sucesso()

            QMessageBox.information(self,"Sucesso", "Arquivo TXT gerado com sucesso!")

        except Exception as e:
            self.fechar_progresso()
            self.erro()
            QMessageBox.critical(self, "Erro ao gerar txt", str(e))
       

    def reprocessar(self):
        confirmar = QMessageBox.question(
            self,
            "Reprocessar",
            "Deseja iniciar uma nova execução?",
            QMessageBox.Yes | QMessageBox.No
        )

        if confirmar == QMessageBox.Yes:
            self.planilhas = None
            self.arquivos_sped = None
            self.arquivo_base = None
            self.mes = None
            self.ano = None

            if self.controller:
                self.controller.show_frame("InicioFrame")

    def voltar(self):
        if self.controller:
            self.controller.show_frame("InicioFrame")