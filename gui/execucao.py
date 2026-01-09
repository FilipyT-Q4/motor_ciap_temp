import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
from pathlib import Path
import webbrowser
from gerador.bloco_g import gerar_g110, gerar_g125, gerar_g126, gerar_g130, gerar_g140, gerar_bloco_g_completo, validar_g126_unico
from gerador.outros_blocos import gerar_0200, gerar_0300_0305, gerar_0190, gerar_0500, gerar_0600, gerar_9900, gerar_0150_completa
from saida.valida_excel import gerar_excel_validacao, gerar_excel_erros
from helpers import anexar_origem_registros
from saida.txt_entrega import gerar_txt_final_com_insercao

# Caminho para assets
ASSETS = Path(__file__).parent.parent / "assets"

class Execucao(tk.Tk):
    def __init__(self, planilhas, arquivos_sped, arquivo_base, mes, ano):
        super().__init__()
        self.title("Motor CIAP | Execução")
        self.geometry("800x600")
        self.resizable(False, False)

        self.planilhas = planilhas
        self.arquivos_sped = arquivos_sped
        self.arquivo_base = arquivo_base
        self.mes = mes
        self.ano = ano

        # ==== Layout da imagem de fundo ====
        self.canvas = tk.Canvas(self, width=800, height=600, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        bg_image = Image.open(ASSETS / "execucao.png")
        self.bg_photo = ImageTk.PhotoImage(bg_image)
        self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")

        # ==== Botão: Gerar excel de validação ====
        btn_validacao = tk.Button(
            self,
            text="📥  Gerar excel de validação",
            font=("Helvetica", 12, "bold"),
            bg="#3346a0",
            fg="white",
            relief="flat",
            padx=12,
            pady=4,
            command=self.gerar_excel_validacao,
            cursor="hand2"
        )
        self.canvas.create_window(60, 320, anchor="nw", window=btn_validacao)

        btn_txt = tk.Button(
            self,
            text="📄",
            font=("Helvetica", 12, "bold"),
            bg="#3346a0",
            fg="white",
            relief="flat",
            padx=16,
            pady=8,
            command=self.gerar_txt_final,
            cursor="hand2"
        )
        self.canvas.create_window(140, 500, anchor="nw", window=btn_txt)

        btn_ticket = tk.Button(
            self,
            text="!",
            font=("Helvetica", 12, "bold"),
            bg="#3346a0",
            fg="white",
            relief="flat",
            padx=16,
            pady=8,
           command=self.abrir_url,
            cursor="hand2"
        )
        self.canvas.create_window(500, 500, anchor="nw", window=btn_ticket)

    def abrir_url(self):
            webbrowser.open("https://forms.office.com/r/ccNqvLwsVe")

    def gerar_excel_validacao(self):
        try:
            df_ciap = self.planilhas["ciap"].copy()
            df_fator = self.planilhas["fator"].copy()
            df_0190 = self.planilhas["reg_0190"].copy()
            log_erros = []
            registros_g125, linhas_utilizadas = gerar_g125(df_ciap, mes=self.mes, ano=self.ano)
            registros_g126_map, registros_g126, total_aprop = gerar_g126(df_fator, df_ciap, linhas_utilizadas, mes=self.mes, ano=self.ano)
            linha_g110 = gerar_g110(registros_g125, df_fator, df_ciap, mes=self.mes, ano=self.ano, outros_creditos=total_aprop)
            registros_g130 = gerar_g130(linhas_utilizadas, self.arquivos_sped,log_erros=log_erros)
            registros_g140 = gerar_g140(linhas_utilizadas, self.arquivos_sped,log_erros=log_erros)

            bloco_g = gerar_bloco_g_completo(
                registros_g110=linha_g110,
                registros_g125=registros_g125,
                registros_g130=registros_g130,
                registros_g140=registros_g140,
                registros_g126=registros_g126
            )
            
            registros_0200, origem_0200 = gerar_0200(linhas_utilizadas, self.arquivos_sped, log_erros= log_erros)
            registros_0200_fmt = anexar_origem_registros(registros_0200, origem_0200)

            registros_0300_0305, origem_0300, origem_0305 = gerar_0300_0305(linhas_utilizadas, df_ciap,log_erros)
            registros_0300_fmt = anexar_origem_registros([r for r in registros_0300_0305 if r.startswith("|0300|")], origem_0300)
            registros_0305_fmt = anexar_origem_registros([r for r in registros_0300_0305 if r.startswith("|0305|")], origem_0305)
            registros_0300_0305_fmt = registros_0300_fmt + registros_0305_fmt

            registros_0150, origem_0150 = gerar_0150_completa(registros_g130, self.arquivos_sped)
            registros_0150_fmt = anexar_origem_registros(registros_0150, origem_0150)

            registros_0190 = gerar_0190(df_0190, registros_g140, self.arquivo_base)

            registros_0500, origem_0500 = gerar_0500(df_ciap, self.arquivos_sped, registros_g126, mes_atual=self.mes, ano_atual=self.ano, log_erros= log_erros)
            registros_0500_fmt = anexar_origem_registros(registros_0500, origem_0500)

            registros_0600, origem_0600 = gerar_0600(df_ciap, self.arquivos_sped, registros_g126, mes_atual=self.mes, ano_atual=self.ano)
            registros_0600_fmt = anexar_origem_registros(registros_0600, origem_0600)

            registros_9900 = gerar_9900(bloco_g, registros_0200, registros_0300_0305, registros_0150, registros_0190, registros_0500, registros_0600, self.arquivos_sped, mes=self.mes, ano=self.ano)

            registros_dict = {
                "Bloco_G": bloco_g,
                "0200": registros_0200_fmt,
                "0300_0305": registros_0300_0305_fmt,
                "0150": registros_0150_fmt,
                "0190": registros_0190,
                "0500": registros_0500_fmt,
                "0600": registros_0600_fmt,
                "9900": registros_9900,
            }

            gerar_excel_validacao("saida_validacao.xlsx", registros_dict)
            gerar_excel_erros(log_erros, nome_arquivo="saida_erros.xlsx")


            if log_erros:
                messagebox.showwarning("Aviso", f"Excel de validação gerado com {len(log_erros)} erro(s). Veja 'saida_erros.xlsx'.")
            else:
                messagebox.showinfo("Sucesso", "Excel de validação gerado sem erros!")

        except Exception as e:
            messagebox.showerror("Erro ao gerar excel", str(e))
    def gerar_txt_final(self):
        try:
            df_ciap = self.planilhas["ciap"].copy()
            df_fator = self.planilhas["fator"].copy()
            df_0190 = self.planilhas["reg_0190"].copy()

            registros_g125, linhas_utilizadas = gerar_g125(df_ciap, mes=self.mes, ano=self.ano)
            registros_g126, total_aprop = gerar_g126(df_fator, df_ciap, mes=self.mes, ano=self.ano)
            linha_g110 = gerar_g110(registros_g125, df_fator, df_ciap, mes=self.mes, ano=self.ano, outros_creditos=total_aprop)
            registros_g130 = gerar_g130(linhas_utilizadas, self.arquivos_sped, log_erros= None)
            registros_g140 = gerar_g140(linhas_utilizadas, self.arquivos_sped, log_erros= None)

            bloco_g = gerar_bloco_g_completo(
                registros_g110=linha_g110,
                registros_g125=registros_g125,
                registros_g130=registros_g130,
                registros_g140=registros_g140,
                registros_g126=registros_g126
            )
            validar_g126_unico(bloco_g=bloco_g)
            registros_0200, origem_0200 = gerar_0200(linhas_utilizadas, self.arquivos_sped, log_erros=None)
            registros_0300_0305, origem_0300, origem_0305 = gerar_0300_0305(linhas_utilizadas, df_ciap, log_erros=None)
            registros_0150, origem_0150 = gerar_0150_completa(registros_g130, self.arquivos_sped)
            registros_0190 = gerar_0190(df_0190, registros_g140, self.arquivo_base)
            registros_0500, origem_0500 = gerar_0500(df_ciap, self.arquivos_sped, registros_g126, mes_atual=self.mes, ano_atual=self.ano, log_erros=None)
            registros_0600, origem_0600 = gerar_0600(df_ciap, self.arquivos_sped, registros_g126, mes_atual=self.mes, ano_atual=self.ano)
            registros_9900 = gerar_9900(bloco_g, registros_0200, registros_0300_0305, registros_0150, registros_0190, registros_0500, registros_0600, self.arquivos_sped, mes=self.mes, ano=self.ano)


            gerar_txt_final_com_insercao(nome_arquivo_txt= f'SPED_{self.ano}_{self.mes}_P&K_ARAXA_BLOCO_G', arquivo_sped_original= self.arquivo_base, registros_0150=registros_0150,
            registros_0190=registros_0190,
            registros_0200=registros_0200,
            registros_0300_0305=registros_0300_0305,
            registros_0500=registros_0500,
            registros_0600=registros_0600,
            bloco_g=bloco_g,
            registros_9900=registros_9900
        )
            messagebox.showinfo("Sucesso", "Arquivo TXT gerado com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro ao gerar txt", str(e))