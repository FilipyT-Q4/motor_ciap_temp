import os
import tkinter as tk
from tkinter import filedialog

def selecionar_pasta_speds():
    root = tk.Tk()
    root.withdraw()
    pasta_speds = filedialog.askdirectory(title="Selecione a pasta onde estão os arquivos SPED")

    if not pasta_speds:
        print("Nenhuma pasta selecionada.")
        exit()

    arquivos = [os.path.join(pasta_speds, f) for f in os.listdir(pasta_speds) if f.endswith(".txt")]

    if not arquivos:
        print("Nenhum arquivo .txt encontrado na pasta selecionada.")
        exit()

    print(f"{len(arquivos)} arquivos SPED encontrados.")
    return pasta_speds, arquivos

selecionar_pasta_speds()