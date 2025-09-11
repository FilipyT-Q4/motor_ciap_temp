from parser.sped_parser import extrair_0200_dados, extrair_0150_dados
from parser.sped_parser import filtrar_arquivos_relevantes
import re
import pandas as pd
from gerador.bloco_g import parse_data_brasileira, format_valor
from collections import defaultdict

def limpar_valor(v):
    if str(v).strip() in ["0", "0,0", "0.0", "0,00", "0.00", "nan", "None"]:
        return ""
    return str(v).strip()

def gerar_0200(df_utilizados, arquivos_sped):
    """
    Gera os registros 0200 com base nos itens únicos presentes no G125 e nos registros 0200 dos arquivos SPED.
    Cada linha da planilha é associada a um código de item e a uma data para filtrar os arquivos relevantes.
    """
    registros_0200 = []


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
            f"{limpar_valor(cest)}|"
        )
        registros_0200.append(linha_0200)

    print(f"[INFO] Total de registros 0200 gerados: {len(registros_0200)}")
    return registros_0200

def gerar_0300_0305(df_utilizadas, df_ciap):
    """
    Gera os registros 0300 e 0305 para os itens do G125, com base na planilha 'Base dados CIAP'.

    Parâmetros:
        df_utilizadas: DataFrame com os itens do G125 (coluna 'código item sped')
        df_ciap: DataFrame da planilha 'Base dados CIAP'

    Retorna:
        Lista de strings com os registros 0300 e 0305.
    """
    registros = []

    # Garante que os códigos estejam em string e sem espaços extras
    df_utilizadas["código item sped"] = df_utilizadas["código item sped"].astype(str).str.strip().apply(lambda x: x.zfill(18))
    df_ciap["código item sped"] = df_ciap["código item sped"].astype(str).str.strip().apply(lambda x: x.zfill(18))

    for _, row in df_utilizadas.iterrows():
        cod_item = row["código item sped"]

        # Faz o match direto sem normalizar (preserva letras finais)
        linhas_ciap = df_ciap[df_ciap["código item sped"] == cod_item]

        if linhas_ciap.empty:
            print(f"[AVISO] Código item '{cod_item}' não encontrado na Base dados CIAP.")
            continue

        for _, linha in linhas_ciap.iterrows():
            ident_merc = str(linha.get("ident_merc", "")).strip()
            descr_item = str(linha.get("descr_item", "")).strip()
            cod_prnc = str(linha.get("cod_prnc", "")).strip()
            cod_cta = str(linha.get("cod_cta", "")).strip()
            cod_cccus = str(linha.get("cod_cccus", "")).strip()
            func = str(linha.get("func", "")).strip()
            vida_util = str(linha.get("vida_util", "")).strip()

            # Campo 5 do 0300 (Código principal) – só é preenchido se não for mercadoria para revenda
            cod_principal = "" if ident_merc == "1" else cod_prnc

            linha_0300 = f"|0300|{cod_item}|{ident_merc}|{descr_item}|{cod_principal}|{cod_cta}|048|"
            linha_0305 = f"|0305|{cod_cccus}|{func}|{vida_util}|"

            registros.append(linha_0300)
            registros.append(linha_0305)

    print(f"[INFO] Total de registros gerados: {len(registros)} (esperado: {len(df_utilizadas) * 2})")
    return registros

def gerar_0150(registros_g130, arquivos_sped):
    """
    Gera os registros 0150 com base nos códigos de participantes presentes nos registros G130
    e nos dados extraídos dos arquivos SPED, filtrados por mês/ano da data de lançamento.

    Parâmetros:
        registros_g130: Lista de strings com os registros G130.
        arquivos_sped: Lista de caminhos para os arquivos SPED.

    Retorna:
        Lista de strings com os registros 0150 formatados.
    """
    registros_0150 = []
    participantes_processados = set()
    participantes_por_data = defaultdict(set)

    # 1. Agrupar participantes por data de lançamento (mes/ano)
    for idx, linha in enumerate(registros_g130):
        partes = linha.strip().split("|")
        if len(partes) < 9:
            continue

        cod_participante = partes[2].strip()
        data_lancamento = partes[8].strip()

        if not cod_participante or not data_lancamento:
            continue

        try:
            data_dt = parse_data_brasileira(data_lancamento)
            chave = (data_dt.month, data_dt.year)
            participantes_por_data[chave].add(cod_participante)
        except Exception as e:
            print(f"[ERRO] Linha G130 {idx}: Erro ao interpretar data '{data_lancamento}': {e}")
            continue

    # 2. Processar por mês/ano e gerar registros
    for (mes, ano), participantes in participantes_por_data.items():
        arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes, ano)])
        if not arquivos_filtrados:
            print(f"[AVISO] Nenhum SPED encontrado para {mes:02d}/{ano}.")
            continue

        dados_0150 = extrair_0150_dados(arquivos_filtrados)

        for cod_part in participantes:
            if cod_part in participantes_processados:
                continue  # evita duplicata entre meses

            if cod_part not in dados_0150:
                print(f"[AVISO] Participante {cod_part} não encontrado em {mes:02d}/{ano}.")
                continue

            dados = dados_0150[cod_part]
            linha_0150 = (
                f"|0150|{cod_part}|"
                f"{dados.get('nome', '')}|"
                f"{dados.get('cod_pais', '')}|"
                f"{dados.get('cnpj', '')}|"
                f"{dados.get('cpf', '')}|"
                f"{dados.get('ie', '')}|"
                f"{dados.get('cod_mun', '')}|"
                f"{dados.get('suframa', '')}|"
                f"{dados.get('endereco', '')}|"
                f"{dados.get('numero', '')}|"
                f"{dados.get('complemento', '')}|"
                f"{dados.get('bairro', '')}|"
            )
            registros_0150.append(linha_0150)
            participantes_processados.add(cod_part)

    print(f"[INFO] Total de registros 0150 gerados: {len(registros_0150)}")
    return registros_0150