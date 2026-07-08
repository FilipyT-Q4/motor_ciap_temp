import ttkbootstrap as tb
from ttkbootstrap.constants import *
import tkinter as tk
from PIL import Image, ImageTk, ImageOps
from pathlib import Path
from tkinter import ttk
import sys
import os
from PySide6.QtWidgets import QApplication, QDialog
from gerador.bloco_g import *
from gerador.outros_blocos import *
from saida.valida_excel import *
from saida.txt_entrega import gerar_txt_final_com_insercao
from helpers import abrir_popup_qt

ASSETS = Path(__file__).parent.parent / "assets"


class ExecucaoFrame(tb.Frame):    


    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.bg_original = Image.open(ASSETS / "execucao.png")

        self.bg_photo = None
        self.bg_image_id = None

        self.bind("<Configure>", self._resize_background)

        # =============================
        # 🔵 BOTÕES (CRIADOS UMA VEZ)
        # =============================

        self.btn_excel = tb.Button(
            self,
            text="Gerar Excel",
            bootstyle="primary",
            command=self.executar_excel
        )

        self.btn_txt = tb.Button(
            self,
            text="Gerar TXT",
            bootstyle="success",
            command=self.executar_txt
        )

        self.btn_reprocessar = tb.Button(
            self,
            text="Reprocessar",
            bootstyle="warning-outline",
            command=self.reprocessar
        )

        self.btn_voltar = tb.Button(
            self,
            text="Voltar",
            bootstyle="secondary-outline",
            command=lambda: controller.show_frame("InicioFrame")
        )

        # =============================
        # 🔵 CRIAR WINDOWS UMA VEZ
        # =============================

        self.win_excel = self.canvas.create_window(0, 0, window=self.btn_excel)
        self.win_txt = self.canvas.create_window(0, 0, window=self.btn_txt)
        self.win_reprocessar = self.canvas.create_window(0, 0, window=self.btn_reprocessar)
        self.win_voltar = self.canvas.create_window(0, 0, window=self.btn_voltar)

        #barra de progresso
    def popup_progresso(self):
        self.popup = tb.Toplevel(self)
        self.popup.title("Processando Arquivo...")
        self.popup.geometry("800x200")
        self.popup.resizable(False, False)

        self.status = tb.Label(self.popup, text="Iniciando")
        self.status.pack(pady=(15, 5))

        self.percentual = tb.Label(self.popup, text="0%")
        self.percentual.pack(pady=10)

        self.progress = ttk.Progressbar(self.popup, orient="horizontal", length=400, mode="determinate", maximum=100)
        self.progress.pack(pady=10, padx=30)

        self.popup.update()
        
    def _resize_background(self, event):
        largura = event.width
        altura = event.height

        imagem_redimensionada = ImageOps.fit(
            self.bg_original,
            (largura, altura),
            Image.LANCZOS
        )

        self.bg_photo = ImageTk.PhotoImage(imagem_redimensionada)

        if self.bg_image_id is None:
            self.bg_image_id = self.canvas.create_image(
                0, 0,
                image=self.bg_photo,
                anchor="nw"
            )
        else:
            self.canvas.itemconfig(self.bg_image_id, image=self.bg_photo)

        # 🔵 POSICIONAMENTO RESPONSIVO CORRETO

        # Gerar Excel (abaixo do texto principal)
        self.canvas.coords(
            self.win_excel,
            largura * 0.28,   # mais à esquerda
            altura * 0.55     # acima do card
        )

        # 🟢 Gerar TXT (logo abaixo do card)
        self.canvas.coords(
            self.win_txt,
            largura * 0.28,
            altura * 0.88
        )

        # 🔶 Reprocessar (lado direito, centro do antigo segundo card)
        self.canvas.coords(
            self.win_reprocessar,
            largura * 0.72,
            altura * 0.65
        )

        # 🔶 Voltar (abaixo do reprocessar)
        self.canvas.coords(
            self.win_voltar,
            largura * 0.72,
            altura * 0.72
        )

    def set_dados(self, planilhas, arquivos_sped, arquivo_base, mes, ano):
        self.planilhas = planilhas
        self.arquivos_sped = arquivos_sped
        self.arquivo_base = arquivo_base
        self.mes = mes
        self.ano = ano
    
    def barra_de_progresso(self, valor_progresso, text=""):
        self.progress["value"]= valor_progresso
        self.percentual.config(text=f"{valor_progresso}%")
        self.status.config(text=text)
        
        self.update()

    def fechar_progresso(self):
        self.popup.destroy()
    
    def executar_excel(self):
        if not self.planilhas:
            abrir_popup_qt(
                title="Atenção!",
                message="Nenhum dado carregado.",
                dialog_type="warning"
            )            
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

            df_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() == "sim"
            ]

            df_nao_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() != "sim"
            ]

            self.barra_de_progresso(10, "Separando Itens...")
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
            self.barra_de_progresso(30, "Processando Novos Itens...")
            # ==========================================================
            # 🔵 NOVOS
            # ==========================================================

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
            self.barra_de_progresso(40, "Gerando Bloco G...")
            # ==========================================================
            # 🔵 CONSOLIDADO
            # ==========================================================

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

            self.barra_de_progresso(60, "Terminando validação...")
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

            self.barra_de_progresso(80, "Terminando Demais Blocos...")
            # ==========================================================
            # 🔵 DEMAIS BLOCOS
            # ==========================================================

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

            self.barra_de_progresso(90, "Exportando Excel...")
            # ==========================================================
            # 🔵 EXPORTAÇÃO
            # ==========================================================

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

            abrir_popup_qt(
                title="Sucesso!",
                message="Excel de validação gerado com sucesso.",
                dialog_type="success"
            )

        except Exception as e:
            self.fechar_progresso()
            abrir_popup_qt(
                title="Erro!",
                message=f"Erro ao gerar Excel:\n{e}",
                dialog_type="error"
            )

            '''self.status.config(text="Excel gerado com sucesso!")
            messagebox.showinfo("Sucesso", "Excel gerado com sucesso!")

        except Exception as e:
            messagebox.showerror("Erro", str(e))'''

        

    def executar_txt(self):

        if not self.planilhas:
            abrir_popup_qt(
                title="Atenção!",
                message="Nenhum dado carregado.",
                dialog_type="warning"
            )
            return


        try:
            df_ciap = self.planilhas["ciap"].copy()
            df_fator = self.planilhas["fator"].copy()
            df_0190 = self.planilhas["reg_0190"].copy()

            log_erros = []

            # ============================
            # Separação de itens
            # ============================

            df_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() == "sim"
            ]

            df_nao_novos = df_ciap[
                df_ciap["item novo"].astype(str).str.strip().str.lower() != "sim"
            ]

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

            # ==========================================================
            # 🔵 NOVOS
            # ==========================================================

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

            abrir_popup_qt(
                title="Sucesso!",
                message="Arquivo Txt gerado com sucesso.",
                dialog_type="success"
            )

        except Exception as e:
            abrir_popup_qt(
                title="Erro!",
                message=f"Erro ao gerar TXT:\n{e}",
                dialog_type="error"
            )

        #except Exception as e:
            #messagebox.showerror("Erro", str(e))


    def reprocessar(self):
        confirmar = abrir_popup_qt(
            title="Reprocessar?",
            message="Deseja iniciar uma nova execução?",
            dialog_type="question",
            confirm=True
        )

        if confirmar == QDialog.Accepted:
            self.planilhas = None
            self.arquivos_sped = None
            self.arquivo_base = None
            self.controller.show_frame("InicioFrame")

