import os
from pathlib import Path

import tkinter as tk
import ttkbootstrap as tb
from PIL import Image, ImageTk, ImageOps

from helpers import abrir_popup_qt, get_arquivos_dir
from parser.carrega_excel import selecionar_e_carregar_arquivo_excel
from parser.sped_parser import selecionar_arquivo_base_sped_individual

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
        self.btn_selecionar_sped = tb.Button(
            self,
            text="Selecionar SPED",
            bootstyle="primary",
            command=self.carregar_sped
        )
        self.lbl_sped = tb.Label(self, text="", bootstyle="primary")

        # Botão base dados CIAP
        self.btn_selecionar_bd_ciap = tb.Button(
            self,
            text="Selecionar Base CIAP",
            bootstyle="primary",
            command=self.carregar_bd_ciap
        )
        self.lbl_bd_ciap = tb.Label(self, text="", bootstyle="primary")

        # Botão fator CIAP
        self.btn_selecionar_fator_ciap = tb.Button(
            self,
            text="Selecionar Fator CIAP",
            bootstyle="primary",
            command=self.carregar_fator_ciap
        )
        self.lbl_fator_ciap = tb.Label(self, text="", bootstyle="primary")

        # Botão Base dados Reg 0190
        self.btn_selecionar_bd_reg = tb.Button(
            self,
            text="Selecionar Base dados Reg 0190",
            bootstyle="primary",
            command=self.carregar_bd_reg
        )
        self.lbl_bd_reg = tb.Label(self, text="", bootstyle="primary")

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
            self.render()
        else:
            self.canvas.itemconfig(self.bg_image_id, image=self.bg_photo)

    def carregar_sped(self):
        try:
            arquivo_base, mes, ano = selecionar_arquivo_base_sped_individual()

            if not arquivo_base:
                self.lbl_sped.config(text="")
                self.info_arquivos.pop("sped", None)
                abrir_popup_qt(
                    title="Erro!",
                    message="Nenhum arquivo SPED foi selecionado.",
                    dialog_type="error"
                )
                return

            pasta_arquivos_sped = os.path.dirname(arquivo_base)
            arquivos_sped = get_arquivos_dir(pasta_arquivos_sped, "txt")

            if not arquivos_sped:
                self.lbl_sped.config(text="")
                self.info_arquivos.pop("sped", None)
                abrir_popup_qt(
                    title="Erro!",
                    message="Nenhum arquivo .txt foi encontrado na pasta do SPED selecionado.",
                    dialog_type="error"
                )
                return

            nome_arquivo = os.path.basename(arquivo_base)
            self.lbl_sped.config(text=nome_arquivo)
            self.info_arquivos["sped"] = (arquivos_sped, arquivo_base, mes, ano)

            print(f"[OK] SPED de {mes:02d}/{ano} carregado com sucesso: {nome_arquivo}")

        except Exception as e:
            self.lbl_sped.config(text="")
            self.info_arquivos.pop("sped", None)
            abrir_popup_qt(
                title="Erro!",
                message=f"Erro ao carregar SPED:\n{e}",
                dialog_type="error"
            )

    def carregar_planilha(self, titulo, label):
        try:
            df_planilha, caminho = selecionar_e_carregar_arquivo_excel(
                f"Selecione o arquivo: '{titulo}'"
            )

            if caminho is None or df_planilha is None or df_planilha.empty:
                label.config(text="")
                abrir_popup_qt(
                    title="Erro!",
                    message=f"Erro ao carregar planilha '{titulo}'.",
                    dialog_type="error"
                )
                return None

            nome_arquivo = os.path.basename(caminho)
            label.config(text=nome_arquivo)

            print(f"[OK] Arquivo '{titulo}' carregado com sucesso: {nome_arquivo}")

            return df_planilha

        except Exception as e:
            label.config(text="")
            abrir_popup_qt(
                title="Erro!",
                message=f"Erro ao carregar '{titulo}':\n{e}",
                dialog_type="error"
            )
            return None

    def carregar_bd_ciap(self):
        planilha = self.carregar_planilha(
            titulo="Base dados CIAP",
            label=self.lbl_bd_ciap
        )
        if planilha is not None:
            self.info_arquivos["bdciap"] = planilha
        else:
            self.info_arquivos.pop("bdciap", None)

    def carregar_fator_ciap(self):
        planilha = self.carregar_planilha(
            titulo="Fator CIAP",
            label=self.lbl_fator_ciap
        )
        if planilha is not None:
            self.info_arquivos["fatorciap"] = planilha
        else:
            self.info_arquivos.pop("fatorciap", None)

    def carregar_bd_reg(self):
        planilha = self.carregar_planilha(
            titulo="Base dados Reg 0190",
            label=self.lbl_bd_reg
        )
        if planilha is not None:
            self.info_arquivos["bdreg"] = planilha
        else:
            self.info_arquivos.pop("bdreg", None)

    def render_btn_com_label(self, x, y, btn, label, espaco_vertical_label):
        self.canvas.create_window(x, y, window=btn)
        self.canvas.create_window(
            x,
            y + espaco_vertical_label,
            window=label
        )

    def render(self):
        """
        Renderiza os widgets dentro do canvas.
        """
        espaco_horizontal = 200
        espaco_vertical = 100
        espaco_label_vertical = 40

        x_inicial = 120
        x_atual = x_inicial

        y_inicial = 350
        y_atual = y_inicial

        # Botão SPED
        self.render_btn_com_label(
            x_atual,
            y_atual,
            self.btn_selecionar_sped,
            self.lbl_sped,
            espaco_label_vertical
        )

        # Botão Base Dados CIAP
        x_atual += espaco_horizontal
        self.render_btn_com_label(
            x_atual,
            y_atual,
            self.btn_selecionar_bd_ciap,
            self.lbl_bd_ciap,
            espaco_label_vertical
        )

        # Botão Fator CIAP
        x_atual = x_inicial
        y_atual += espaco_vertical
        self.render_btn_com_label(
            x_atual,
            y_atual,
            self.btn_selecionar_fator_ciap,
            self.lbl_fator_ciap,
            espaco_label_vertical
        )

        # Botão Base dados Reg 0190
        x_atual += espaco_horizontal
        self.render_btn_com_label(
            x_atual,
            y_atual,
            self.btn_selecionar_bd_reg,
            self.lbl_bd_reg,
            espaco_label_vertical
        )

        # Botão Confirmar
        x_atual += espaco_horizontal
        self.canvas.create_window(x_atual, y_atual, window=self.btn_confirmar)

        # Botão Voltar
        x_atual += espaco_horizontal / 2
        self.canvas.create_window(x_atual, y_atual, window=self.btn_voltar)

    def carregar_dados(self):
        try:
            campos_obrigatorios = {
                "sped": "SPED",
                "bdciap": "Base dados CIAP",
                "fatorciap": "Fator CIAP",
                "bdreg": "Base dados Reg 0190",
            }

            faltando = [
                nome
                for chave, nome in campos_obrigatorios.items()
                if chave not in self.info_arquivos or self.info_arquivos[chave] is None
            ]

            if faltando:
                abrir_popup_qt(
                    title="Atenção!",
                    message="Selecione os arquivos obrigatórios antes de continuar:\n"
                    + "\n".join(f"- {item}" for item in faltando),
                    dialog_type="warning"
                )
                return

            print("[OK] Carregando dados para a tela de execução...")

            arquivos_sped, arquivo_base, mes, ano = self.info_arquivos["sped"]
            planilhas = {
                "ciap": self.info_arquivos["bdciap"],
                "fator": self.info_arquivos["fatorciap"],
                "reg_0190": self.info_arquivos["bdreg"],
            }

            exec_frame = self.controller.frames["ExecucaoFrame"]
            exec_frame.set_dados(planilhas, arquivos_sped, arquivo_base, mes, ano)

            abrir_popup_qt(
                title="Sucesso!",
                message="Todos os arquivos foram carregados com sucesso!",
                dialog_type="success"
            )

            self.controller.show_frame("ExecucaoFrame")

        except Exception as e:
            abrir_popup_qt(
                title="Erro!",
                message=f"Erro ao carregar dados:\n{e}",
                dialog_type="error"
            )
