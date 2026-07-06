import ttkbootstrap as tb
from ttkbootstrap.constants import *
import tkinter as tk
from PIL import Image, ImageTk, ImageOps
from pathlib import Path
from tkinter import messagebox
import os

from parser.carrega_excel import carregar_planilhas_auxiliares, selecionar_e_carregar_arquivo_excel
from parser.sped_parser import selecionar_pasta_speds, selecionar_arquivo_base_sped, selecionar_arquivo_base_sped_individual

ASSETS = Path(__file__).parent.parent / "assets"


class InicioFrame(tb.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.bg_original = Image.open(ASSETS / "inicio.png")

        self.bg_photo = None
        self.bg_image_id = None

        self.bind("<Configure>", self._resize_background)

        self.info_arquivos = {}

        # Botão SPED
        # ----------------
        self.btn_selecionar_sped = tb.Button(
            self,
            text="Selecionar SPED",
            bootstyle="primary",
            command=self.carregar_sped
        )
        self.lbl_sped = tb.Label(
            self,
            text="",
            bootstyle="primary"
        )
        # ----------------

        # Botão base dados CIAP
        # ----------------
        self.btn_selecionar_bd_ciap = tb.Button(
            self,
            text="Selecionar Base CIAP",
            bootstyle="primary",
            command=self.carregar_bd_ciap
        )
        self.lbl_bd_ciap = tb.Label(
            self,
            text="",
            bootstyle="primary"
        )
        # ----------------

        # Botão fator CIAP
        # ----------------
        self.btn_selecionar_fator_ciap = tb.Button(
            self,
            text="Selecionar Fator CIAP",
            bootstyle="primary",
            command=self.carregar_fator_ciap
        )
        self.lbl_fator_ciap = tb.Label(
            self,
            text="",
            bootstyle="primary"
        )
        # ----------------

        # Botão Base dados Reg 0190
        # ----------------
        self.btn_selecionar_bd_reg = tb.Button(
            self,
            text="Selecionar Base dados Reg 0190",
            bootstyle="primary",
            command=self.carregar_bd_reg
        )
        self.lbl_bd_reg = tb.Label(
            self,
            text="",
            bootstyle="primary"
        )
        # ----------------

        self.btn_confirmar = tb.Button(
            self,
            text="Confirmar",
            bootstyle="success",
            command=self.carregar_dados
        )

        self.btn_voltar = tb.Button(
            self,
            text="Voltar",
            bootstyle="secondary-outline",
            command=lambda: controller.show_frame("HomeFrame")
        )

    def _resize_background(self, event):
        largura = event.width
        altura = event.height

        imagem_redimensionada = ImageOps.fit(
            self.bg_original,
            (larga := largura, alt := altura),
            Image.LANCZOS
        )

        self.bg_photo = ImageTk.PhotoImage(imagem_redimensionada)

        if self.bg_image_id is None:
            self.bg_image_id = self.canvas.create_image(
                0, 0,
                image=self.bg_photo,
                anchor="nw"
            )

            self.render()
        else:
            self.canvas.itemconfig(self.bg_image_id, image=self.bg_photo)


    def carregar_sped(self):
        try:
            arquivo_base, mes, ano = selecionar_arquivo_base_sped_individual()
            if not arquivo_base:
                self.lbl_sped.config(text="")
                messagebox.showerror("Erro", "Erro ao carregar arquivo base.")
                return
        except Exception as e:
            messagebox.showerror("Erro", str(e))

        pasta_arquivos_sped = os.path.dirname(arquivo_base)
        nome_arquivo = os.path.basename(arquivo_base)
        self.lbl_sped.config(text=nome_arquivo)

        messagebox.showinfo("Sucesso", f"SPED de {mes:02d}/{ano} carregado com sucesso!")
        self.info_arquivos["sped"] = (pasta_arquivos_sped, arquivo_base, mes, ano)

    def carregar_planilha(self, titulo, label):
        try:
            df_planilha, caminho = selecionar_e_carregar_arquivo_excel(f"Selecione o arquivo: '{titulo}'")
            if df_planilha.empty or not caminho:
                label.config(text="")
                messagebox.showerror("Erro", f"Erro ao carregar planilha '{titulo}'.")
                return
        except Exception as e:
            messagebox.showerror("Erro", str(e))

        nome_arquivo = os.path.basename(caminho)
        label.config(text=nome_arquivo)

        messagebox.showinfo("Sucesso", f"Arquivo '{titulo}' carregado com sucesso!")

        return df_planilha
        
    def carregar_bd_ciap(self):
        self.info_arquivos["bdciap"] = self.carregar_planilha(titulo="Base dados CIAP", label=self.lbl_bd_ciap)

    def carregar_fator_ciap(self):
        self.info_arquivos["fatorciap"] = self.carregar_planilha(titulo="Fator CIAP", label=self.lbl_fator_ciap)
        
    def carregar_bd_reg(self):
        self.info_arquivos["bdreg"] = self.carregar_planilha(titulo="Base dados Reg 0190", label=self.lbl_bd_reg)

    def render_btn_com_label(self, x, y, btn, label, espaco_vertical_label):
        self.canvas.create_window(x, y, window=btn)
        self.canvas.create_window(
            x,
            y + espaco_vertical_label,
            window=label
        )

    def render(self):
        """
        Renderiza os widgets dentro do canvas
        """
        
        espaco_horizontal = 200
        espaco_vertical = 100
        espaco_label_vertical = 40

        x_inicial = 120
        x_atual = x_inicial

        y_inicial = 350
        y_atual = y_inicial

        # Botão SPED
        # ------------------------
        x_btn_sped, y_btn_sped = x_atual, y_atual
        self.render_btn_com_label(x_btn_sped, y_btn_sped, 
                                  self.btn_selecionar_sped, 
                                  self.lbl_sped,
                                  espaco_label_vertical)
        # ------------------------

        # Botão Base Dados CIAP
        # ------------------------
        x_atual += espaco_horizontal
        x_btn_bdciap, y_btn_bdciap = x_atual, y_atual

        self.render_btn_com_label(x_btn_bdciap, y_btn_bdciap, 
                                  self.btn_selecionar_bd_ciap, 
                                  self.lbl_bd_ciap,
                                  espaco_label_vertical)
        # ------------------------

        # Botão Fator CIAP
        # ------------------------
        x_atual = x_inicial
        y_atual += espaco_vertical
        x_btn_fatorciap, y_btn_fatorciap = x_atual, y_atual

        self.render_btn_com_label(x_btn_fatorciap, y_btn_fatorciap, 
                                  self.btn_selecionar_fator_ciap, 
                                  self.lbl_fator_ciap,
                                  espaco_label_vertical)
        # ------------------------

        # Botão Base dados Reg 0190
        # ------------------------
        x_atual += espaco_horizontal
        x_btn_bdreg, y_btn_bdreg = x_atual, y_atual

        self.render_btn_com_label(x_btn_bdreg, y_btn_bdreg, 
                                  self.btn_selecionar_bd_reg, 
                                  self.lbl_bd_reg,
                                  espaco_label_vertical)
        # ------------------------

        # Botão Confirmar
        # ------------------------
        x_atual += espaco_horizontal
        self.canvas.create_window(x_atual, y_atual, window=self.btn_confirmar)
        # ------------------------

        # Botão Voltar
        # ------------------------
        x_atual += espaco_horizontal / 2
        self.canvas.create_window(x_atual, y_atual, window=self.btn_voltar)
        # ------------------------

    def carregar_dados(self):
        try:
            print("Carregando dados...")
            print(self.info_arquivos)
            # Passa dados para Execução
            # exec_frame = self.controller.frames["ExecucaoFrame"]
            # exec_frame.set_dados(planilhas, arquivos_sped, arquivo_base, mes, ano)

            # messagebox.showinfo("Sucesso", "Arquivos carregados com sucesso!")

            # self.controller.show_frame("ExecucaoFrame")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def carregar_dados_old(self):
        try:
            pasta_speds, arquivos_sped = selecionar_pasta_speds()
            if not arquivos_sped:
                messagebox.showwarning("Atenção", "Nenhum arquivo SPED encontrado.")
                return

            arquivo_base, mes, ano = selecionar_arquivo_base_sped(pasta_speds)
            if not arquivo_base:
                messagebox.showerror("Erro", "Erro ao identificar arquivo base.")
                return

            planilhas = carregar_planilhas_auxiliares()
            if not planilhas:
                messagebox.showerror("Erro", "Erro ao carregar planilhas.")
                return

            # Passa dados para Execução
            exec_frame = self.controller.frames["ExecucaoFrame"]
            exec_frame.set_dados(planilhas, arquivos_sped, arquivo_base, mes, ano)

            messagebox.showinfo("Sucesso", "Arquivos carregados com sucesso!")

            self.controller.show_frame("ExecucaoFrame")

        except Exception as e:
            messagebox.showerror("Erro", str(e))