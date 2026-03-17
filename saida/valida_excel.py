from openpyxl import Workbook
import pandas as pd


def gerar_excel_validacao(nome_arquivo, registros_dict):
    """
    Gera planilha Excel separando automaticamente campos SPED por "|".
    Compatível com:
        - lista de strings (registros SPED)
        - lista de listas
        - DataFrame
    """

    wb = Workbook()
    wb.remove(wb.active)

    for nome_bloco, registros in registros_dict.items():

        ws = wb.create_sheet(title=nome_bloco)

        # =====================================================
        # 🔵 CASO 1 - DataFrame
        # =====================================================
        if isinstance(registros, pd.DataFrame):

            if registros.empty:
                continue

            ws.append(list(registros.columns))

            for _, row in registros.iterrows():
                ws.append(list(row))

            continue

        # =====================================================
        # 🔵 CASO 2 - Lista vazia
        # =====================================================
        if not registros:
            continue

        # =====================================================
        # 🔵 CASO 3 - Lista de listas
        # =====================================================
        if isinstance(registros[0], list):

            for linha in registros:
                ws.append(linha)

        # =====================================================
        # 🔵 CASO 4 - Lista de strings (SPED)
        # =====================================================
        else:

            for linha in registros:

                if isinstance(linha, str) and "|" in linha:
                    campos = linha.strip().split("|")

                    # Remove primeiro e último vazio se existirem
                    if campos[0] == "":
                        campos = campos[1:]
                    if campos and campos[-1] == "":
                        campos = campos[:-1]

                    ws.append(campos)

                else:
                    ws.append([linha])

    wb.save(nome_arquivo)
    print(f"[✓] Planilha de validação salva em: {nome_arquivo}")


def gerar_excel_erros(lista_erros, nome_arquivo="saida_erros.xlsx"):
    if not lista_erros:
        print("Nenhum erro registrado.")
        return

    df = pd.DataFrame(lista_erros)
    df.to_excel(nome_arquivo, index=False)
    print(f"[LOG] Excel de erros salvo em {nome_arquivo}")