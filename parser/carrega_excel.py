import tkinter as tk
from tkinter import filedialog
import pandas as pd

def selecionar_e_carregar_arquivo_excel(titulo):
    root = tk.Tk()
    root.withdraw()
    caminho = filedialog.askopenfilename(
        title=titulo,
        filetypes=[("Planilhas Excel", "*.xlsx *.xls")]
    )
    if not caminho:
        print(f"Arquivo não selecionado: {titulo}")
        exit()

    try:
        df = pd.read_excel(caminho)
        print(f"{titulo} carregado com sucesso.")
        return df
    except Exception as e:
        print(f"Erro ao carregar {titulo}: {e}")
        exit()

def carregar_planilhas_auxiliares():
    df_ciap = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Base dados CIAP")
    df_fator = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Fator CIAP")
    df_0190 = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Base dados Reg 0190")

    return {
        "ciap": df_ciap,
        "fator": df_fator,
        "reg_0190": df_0190
    }

