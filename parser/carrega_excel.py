import tkinter as tk
from tkinter import filedialog
import pandas as pd

def normalizar_headers(df):
    df.columns = (
        df.columns.str.strip().str.lower()  # força tudo em minúsculas para consistência
    )
    return df

def selecionar_e_carregar_arquivo_excel(titulo, header):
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
        df = pd.read_excel(caminho, header= header)
        df = normalizar_headers(df)
        print(f"{titulo} carregado com sucesso.")
        return df
    except Exception as e:
        print(f"Erro ao carregar {titulo}: {e}")
        exit()

def carregar_planilhas_auxiliares():
    df_ciap = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Base dados CIAP", header = 5)
    df_fator = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Fator CIAP", header = 0)
    df_0190 = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Base dados Reg 0190", header = 1)

    return {
        "ciap": df_ciap,
        "fator": df_fator,
        "reg_0190": df_0190
    }

