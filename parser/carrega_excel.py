import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
import pandas as pd
import re
import sys
import openpyxl as pxl

def normalizar_headers(df):
    df.columns = (
        df.columns.str.strip().str.lower()  # força tudo em minúsculas para consistência
    )
    return df

def identificador_cabecalho_cor(caminho):
   pass


def selecionar_e_carregar_arquivo_excel(titulo):
    """
    Retorna (DataFrame, caminho)
    """
    
    root = tk.Tk()
    root.withdraw()  # Oculta a janela principal

    # Seleção do arquivo
    caminho = filedialog.askopenfilename(
        title=titulo,
        filetypes=[("Planilhas Excel", "*.xlsx *.xls")]
    )

    if not caminho:
        print(f"Arquivo não selecionado: {titulo}")
        exit()

    # Pergunta ao usuário a linha do cabeçalho
    try:
        linha_header_usuario = simpledialog.askinteger(
            "Cabeçalho da Planilha",
            "Informe o número da linha onde estão os cabeçalhos (ex: 6):",
            minvalue=1
        )

        if linha_header_usuario is None:
            messagebox.showinfo("Cancelado", "Operação cancelada pelo usuário.")
            exit()

        header_index = linha_header_usuario - 1  # Corrige para índice zero-based

    except Exception as e:
        messagebox.showerror("Erro", f"Erro ao definir o cabeçalho: {e}")
        exit()

    try:
        df = pd.read_excel(caminho, header=header_index)
        df = normalizar_headers(df)  # Se estiver usando esta função
        print(f"{titulo} carregado com sucesso com header na linha {linha_header_usuario}.")
        return df, caminho

    except Exception as e:
        print(f"Erro ao carregar {titulo}: {e}")
        exit()

import os
import sys
import pandas as pd

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox


def selecionar_e_carregar_arquivo_excel_pyside(titulo):
    """
    Retorna (DataFrame, caminho)
    """

    app = QApplication.instance()

    if app is None:
        app = QApplication(sys.argv)

    settings = QSettings("Quantum4", "MotorCIAP")

    ultimo_diretorio = settings.value("arquivos/ultimo_diretorio", "")

    if not ultimo_diretorio or not os.path.isdir(ultimo_diretorio):
        ultimo_diretorio = os.path.expanduser("~/Documents")

    caminho, _ = QFileDialog.getOpenFileName(
        None,
        titulo,
        ultimo_diretorio,
        "Planilhas Excel (*.xlsx *.xls)"
    )

    if not caminho:
        print(f"Arquivo não selecionado: {titulo}")
        return pd.DataFrame(), ""

    settings.setValue(
        "arquivos/ultimo_diretorio",
        os.path.dirname(caminho)
    )

    try:
        df = pd.read_excel(caminho, header=None)

        print(f"{titulo} carregado com sucesso.")
        return df, caminho

    except Exception as e:
        QMessageBox.critical(
            None,
            "Erro",
            f"Erro ao carregar {titulo}:\n{e}"
        )

        print(f"Erro ao carregar {titulo}: {e}")
        return pd.DataFrame(), ""

def carregar_planilhas_auxiliares():
    df_ciap = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Base dados CIAP")
    df_fator = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Fator CIAP")
    df_0190 = selecionar_e_carregar_arquivo_excel("Selecione o arquivo: Base dados Reg 0190")

    return {
        "ciap": df_ciap,
        "fator": df_fator,
        "reg_0190": df_0190
    }

def formatar_dtlçto_padrao(df, coluna="dtlçto", nova_coluna="dt_padrao"):
    def formatar(valor):
        if pd.isna(valor):
            return None

        valor = str(valor).strip().replace("/", "").replace(" ", "").replace("\n", "").replace("\r", "")

        try:
            # Padrão 8 dígitos direto (ex: 12072025)
            if re.fullmatch(r"\d{8}", valor):
                dia = valor[:2]
                mes = valor[2:4]
                ano = valor[4:]
                return f"{dia}{mes}{ano}"

            # Padrão 7 dígitos (ex: 9122023 -> 09/12/2023)
            elif re.fullmatch(r"\d{7}", valor):
                dia = valor[:1]
                mes = valor[1:3]
                ano = valor[3:]
                return f"{dia.zfill(2)}{mes.zfill(2)}{ano}"

            # Padrão 6 dígitos (ex: 5042023 -> 05/04/2023)
            elif re.fullmatch(r"\d{6}", valor):
                dia = valor[:1]
                mes = valor[1:3]
                ano = valor[3:]
                return f"{dia.zfill(2)}{mes.zfill(2)}{ano}"

            # Padrão com barra (ex: 2/8/2023 ou 02/08/2023)
            elif re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4}", valor):
                dt = pd.to_datetime(valor, dayfirst=True)
                return dt.strftime("%d%m%Y")

        except Exception as e:
            return None

        return None

    df[nova_coluna] = df[coluna].apply(formatar)
    return df




