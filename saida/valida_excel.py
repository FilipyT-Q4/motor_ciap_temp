import pandas as pd
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows

def gerar_excel_validacao(nome_arquivo, registros_dict):
    """
    Gera uma planilha Excel com cada bloco/registros em uma aba separada.

    Parâmetros:
        nome_arquivo: Caminho para salvar o arquivo .xlsx
        registros_dict: dicionário com o nome do bloco como chave (ex: 'G125') e lista de strings ou listas como valor
    """
    wb = Workbook()
    wb.remove(wb.active)  # Remove aba padrão

    for nome_bloco, registros in registros_dict.items():
        ws = wb.create_sheet(title=nome_bloco)
        for linha in registros:
            if isinstance(linha, list):
                # Linha com colunas extras (ex: origem)
                ws.append(linha)
            else:
                # Linha simples (registro puro)
                ws.append([linha])

    wb.save(nome_arquivo)
    print(f"[✓] Planilha de validação salva em: {nome_arquivo}")
