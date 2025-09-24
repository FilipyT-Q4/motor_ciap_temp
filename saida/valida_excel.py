from openpyxl import Workbook
import pandas as pd

def gerar_excel_validacao(nome_arquivo, registros_dict):
    """
    Gera uma planilha Excel com cada bloco/registros em uma aba separada.
    Se o conteúdo de uma aba for uma lista de listas, adiciona cabeçalhos automaticamente:
        ['Registro', 'Linha Origem', 'Detalhes da Origem']
    """
    wb = Workbook()
    wb.remove(wb.active)  # Remove aba padrão

    for nome_bloco, registros in registros_dict.items():
        ws = wb.create_sheet(title=nome_bloco)

        if registros and isinstance(registros[0], list):
            # É uma lista de listas => adiciona cabeçalhos automáticos
            num_colunas = len(registros[0])
            if num_colunas == 2:
                ws.append(["Registro", "Detalhes da Origem"])
            elif num_colunas == 3:
                ws.append(["Registro", "Linha Origem", "Detalhes da Origem"])
            else:
                ws.append([f"Coluna_{i+1}" for i in range(num_colunas)])

        for linha in registros:
            if isinstance(linha, list):
                ws.append(linha)
            else:
                ws.append([linha])  # Caso seja string simples

    wb.save(nome_arquivo)
    print(f"[✓] Planilha de validação salva em: {nome_arquivo}")


def gerar_excel_erros(lista_erros, nome_arquivo="saida_erros.xlsx"):
    if not lista_erros:
        print("Nenhum erro registrado.")
        return

    df = pd.DataFrame(lista_erros)
    df.to_excel(nome_arquivo, index=False)
    print(f"[LOG] Excel de erros salvo em {nome_arquivo}")