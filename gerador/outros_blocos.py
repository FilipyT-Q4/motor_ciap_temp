from parser.sped_parser import extrair_0200_dados
from parser.sped_parser import filtrar_arquivos_relevantes
import re
import pandas as pd
from gerador.bloco_g import parse_data_brasileira, format_valor
def gerar_0200(df_utilizados, arquivos_sped):
    """
    Gera os registros 0200 com base nos itens únicos presentes no G125 e nos registros 0200 dos arquivos SPED.
    Cada linha da planilha é associada a um código de item e a uma data para filtrar os arquivos relevantes.
    """
    registros_0200 = []
    codigos_utilizados = set()

    for idx, linha in df_utilizados.iterrows():
        data_doc = linha.get("dtlçto")

        if pd.isna(data_doc):
            print(f"[AVISO] Linha {idx}: Data de lançamento ausente.")
            continue

        try:
            data_dt = parse_data_brasileira(data_doc)
            mes, ano = data_dt.month, data_dt.year
        except Exception as e:
            print(f"[ERRO] Linha {idx}: Falha ao interpretar data '{data_doc}': {e}")
            continue

        arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes, ano)])
        if not arquivos_filtrados:
            print(f"[AVISO] Linha {idx}: Nenhum SPED encontrado para {mes:02d}/{ano}.")
            continue

        registros_0200_dict = extrair_0200_dados(arquivos_filtrados)

        raw_cod_item = str(linha.get("código item sped", "")).strip()
        cod_item = re.sub(r"[^\d]", "", raw_cod_item).zfill(18)


        if cod_item not in registros_0200_dict:
            print(f"[AVISO] Código item {cod_item} não encontrado no registro 0200 dos SPEDs.")
            continue

        info = registros_0200_dict[cod_item]
        unidade = info.get('unidade_inventario', '')
        if unidade in ["PE#", "PÇ", "PEÇ"]:
                    unidade = "PEC"
        cest = info.get('cest', '')
        linha_0200 = (
            f"|0200|{cod_item}|"
            f"{info.get('descricao_item', '')}|"
            f"{info.get('codigo_barra', '')}|"
            f"" "|"  # COD_ANT_ITEM vazio
            f"{unidade}|"
            f"08|"  # TIPO_ITEM fixo
            f"{info.get('cod_ncm', '')}|"
            f"{info.get('ex_ipi', '')}|"
            f"{info.get('cod_gen', '')}|"
            f"{info.get('cod_lst', '')}|"
            f"{info.get('aliq_icms', '')}|"
            f"{format_valor(cest)}|"
        )
        registros_0200.append(linha_0200)
        codigos_utilizados.add(cod_item)

    print(f"[INFO] Total de registros 0200 gerados: {len(registros_0200)}")
    return registros_0200