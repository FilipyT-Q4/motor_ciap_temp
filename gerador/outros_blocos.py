from parser.sped_parser import extrair_0200_dados, extrair_0150_dados, extrair_0500_dados
from parser.sped_parser import filtrar_arquivos_relevantes
import re
import pandas as pd
from gerador.bloco_g import parse_data_brasileira, format_valor
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta
from helpers import registrar_erro, registrar_origem
import os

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
    origem_0200 = []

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
            registrar_erro("0200", idx, f"SPED_{mes:02d}_{ano}", f"Código {cod_item} não encontrado no 0200")
            continue

        info = registros_0200_dict[cod_item]
        unidade = info.get('unidade_inventario', '')
        if unidade in ["PE#", "PÇ"]:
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
        nome_arquivo_sped = os.path.basename(arquivos_filtrados[0])
        registrar_origem("0200", "SPED", idx, f"código item {cod_item} no arquivo {nome_arquivo_sped}", origem_0200)
    print(f"[INFO] Total de registros 0200 gerados: {len(registros_0200)}")

    return registros_0200, origem_0200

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
    origem_0300 = []
    origem_0305 = []
    # Garante que os códigos estejam em string e sem espaços extras
    df_utilizadas["código item sped"] = df_utilizadas["código item sped"].astype(str).str.strip().apply(lambda x: x.zfill(18))
    df_ciap["código item sped"] = df_ciap["código item sped"].astype(str).str.strip().apply(lambda x: x.zfill(18))

    for idx, row in df_utilizadas.iterrows():
        cod_item = row["código item sped"]

        # Faz o match direto sem normalizar (preserva letras finais)
        linhas_ciap = df_ciap[df_ciap["código item sped"] == cod_item]

        if linhas_ciap.empty:
            print(f"[AVISO] Código item '{cod_item}' não encontrado na Base dados CIAP.")
            registrar_erro("0300/0305", idx, "df_utilizadas", f"Código item {cod_item} não encontrado no CIAP")

            continue

        for idx_ciap, linha in linhas_ciap.iterrows():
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

            registrar_origem("0300", "df_ciap", f"linha  {idx_ciap}", f"cod_item: {cod_item}", origem_0300)
            registrar_origem("0305", "df_ciap", f"linha  {idx_ciap}", f"cod_item: {cod_item}", origem_0305)
    print(f"[INFO] Total de registros gerados: {len(registros)} (esperado: {len(df_utilizadas) * 2})")
    return registros, origem_0300, origem_0305

# def gerar_0150(registros_g130, arquivos_sped):
#     """
#     Gera os registros 0150 com base nos códigos de participantes presentes nos registros G130,
#     consultando os dados nos arquivos SPED relevantes por mês e ano de cada documento.
#     """

#     registros_0150 = []
#     participantes_processados = set()
#     participantes_por_data = defaultdict(set)
#     total_g130 = len(registros_g130)

#     print(f"\n[INFO] Total de registros G130 recebidos: {total_g130}")

#     # 1. Agrupar participantes por (mês, ano)
#     for idx, linha in enumerate(registros_g130):
#         partes = linha.strip().split("|")
#         if len(partes) < 9:
#             print(f"[AVISO] G130[{idx}]: linha malformada: '{linha}'")
#             continue

#         cod_part = partes[3].strip()
#         data_lancamento = partes[8].strip()

#         if not cod_part or not data_lancamento:
#             print(f"[AVISO] G130[{idx}]: Código participante ou data ausente.")
#             continue

#         try:
#             data_dt = parse_data_brasileira(data_lancamento)
#             chave_data = (data_dt.month, data_dt.year)
#             participantes_por_data[chave_data].add(cod_part)
#         except Exception as e:
#             print(f"[ERRO] G130[{idx}]: Falha ao interpretar data '{data_lancamento}': {e}")
#             continue

#     print(f"[INFO] Total de combinações distintas de (mês, ano): {len(participantes_por_data)}")

#     total_encontrados = 0
#     total_nao_encontrados = 0

#     # 2. Para cada grupo (mês, ano), buscar os participantes no SPED correspondente
#     for (mes, ano), participantes_mes in participantes_por_data.items():
#         arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes, ano)])
#         if not arquivos_filtrados:
#             print(f"[AVISO] Nenhum SPED encontrado para {mes:02d}/{ano}.")
#             continue

#         dados_0150 = extrair_0150_dados(arquivos_filtrados)
#         print(f"[INFO] Participantes a buscar em {mes:02d}/{ano}: {len(participantes_mes)}")

#         for cod_part in participantes_mes:
#             if cod_part in participantes_processados:
#                 continue

#             dados = dados_0150.get(cod_part)
#             if not dados:
#                 print(f"[FALHA] Participante '{cod_part}' não encontrado no SPED {mes:02d}/{ano}")
#                 total_nao_encontrados += 1
#                 continue

#             linha_0150 = (
#                 f"|0150|{cod_part}|"
#                 f"{dados.get('nome', '')}|"
#                 f"{dados.get('cod_pais', '')}|"
#                 f"{dados.get('cnpj', '')}|"
#                 f"{dados.get('cpf', '')}|"
#                 f"{dados.get('ie', '')}|"
#                 f"{dados.get('cod_mun', '')}|"
#                 f"{dados.get('suframa', '')}|"
#                 f"{dados.get('endereco', '')}|"
#                 f"{dados.get('numero', '')}|"
#                 f"{dados.get('complemento', '')}|"
#                 f"{dados.get('bairro', '')}|"
#             )

#             registros_0150.append(linha_0150)
#             participantes_processados.add(cod_part)
#             total_encontrados += 1

#     print(f"\n===== RESUMO GERAÇÃO 0150 =====")
#     print(f"[✓] Participantes únicos no G130: {len(set([linha.split('|')[3] for linha in registros_g130 if len(linha.split('|')) > 3]))}")
#     print(f"[✓] Total 0150 gerados: {total_encontrados}")
#     print(f"[✗] Participantes não encontrados: {total_nao_encontrados}")
#     print(f"[✓] Participantes com sucesso: {len(participantes_processados)}")
#     print(f"[✓] Total final de linhas 0150: {len(registros_0150)}\n")

    #return registros_0150
def gerar_0150_completa(registros_g130, arquivos_sped):
    """
    Gera os registros 0150 com base nos códigos de participantes presentes nos registros G130,
    consultando os dados em TODOS os arquivos SPED disponíveis.

    Parâmetros:
        registros_g130: Lista de strings do tipo |G130|...
        arquivos_sped: Lista de caminhos para os arquivos SPED (.txt)

    Retorna:
        Lista de registros |0150| únicos encontrados.
    """

    registros_0150 = []
    participantes_processados = set()
    total_g130 = len(registros_g130)
    origem_0150 = []
    print(f"\n[INFO] Total de registros G130 recebidos: {total_g130}")

    # 1. Extrair todos os cod_part únicos do G130
    cod_part_necessarios = set()
    for idx, linha in enumerate(registros_g130):
        partes = linha.strip().split("|")
        if len(partes) < 4:
            print(f"[AVISO] G130[{idx}]: linha malformada: '{linha}'")
            continue

        cod_part = partes[3].strip()
        if cod_part:
            cod_part_necessarios.add(cod_part)

    print(f"[INFO] Participantes únicos encontrados no G130: {len(cod_part_necessarios)}")

    total_encontrados = 0
    total_nao_encontrados = 0

    # 2. Buscar cada participante em todos os arquivos SPED disponíveis
    for cod_part in sorted(cod_part_necessarios):
        if cod_part in participantes_processados:
            continue

        encontrado = False
        for arquivo in arquivos_sped:
            dados_0150 = extrair_0150_dados([arquivo])  # carrega um por vez

            dados = dados_0150.get(cod_part)
            if dados:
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
                registrar_origem('0150','SPED', idx,  f"cod_part: {cod_part} encontrado em {os.path.basename(arquivo)}", origem_0150)
                total_encontrados += 1
                encontrado = True
                break  # achou em 1 dos arquivos, não precisa continuar

        if not encontrado:
            print(f"[✗] Participante '{cod_part}' não encontrado em nenhum SPED.")
            total_nao_encontrados += 1

    print(f"\n===== RESUMO GERAÇÃO 0150 =====")
    print(f"[✓] Participantes únicos no G130: {len(cod_part_necessarios)}")
    print(f"[✓] Total 0150 gerados: {total_encontrados}")
    print(f"[✗] Participantes não encontrados: {total_nao_encontrados}")
    print(f"[✓] Total final de linhas 0150: {len(registros_0150)}\n")

    return registros_0150, origem_0150

def gerar_0190(df_0190, registros_g140, arquivo_base):
    """
    Gera os registros 0190 com base nas unidades extraídas dos registros G140
    e descrições obtidas do DataFrame df_0190. Evita repetir unidades já existentes
    no arquivo SPED base.

    Parâmetros:
        df_0190: DataFrame com colunas ['unidade', 'descrição'] (banco fixo).
        registros_g140: Lista de strings com os registros G140.
        arquivo_base: Caminho para o arquivo SPED base.

    Retorna:
        Lista de strings no padrão |0190|Unidade|Descrição| (sem duplicatas).
    """
    unidades_g140 = set()
    registros_0190 = []

    # 1. Extrair unidades do G140
    for idx, linha in enumerate(registros_g140):
        partes = linha.strip().split("|")
        if len(partes) > 5:
            unidade = partes[5].strip().upper()
            if unidade:
                unidades_g140.add(unidade)

    # 2. Ler unidades já presentes no arquivo base
    unidades_existentes = set()
    try:
        with open(arquivo_base, "r", encoding="ISO-8859-1") as f:
            for linha in f:
                if linha.startswith("|0190|"):
                    partes = linha.strip().split("|")
                    if len(partes) >= 3:
                        unidade_existente = partes[2].strip().upper()
                        unidades_existentes.add(unidade_existente)
                        registros_0190.append(linha.strip())  # manter os originais
    except FileNotFoundError:
        print(f"[ERRO] Arquivo base '{arquivo_base}' não encontrado.")
        return []

    # 3. Gerar novos 0190 para as unidades do G140 que ainda não estão no arquivo
    novas_unidades = unidades_g140 - unidades_existentes

    for unidade in sorted(novas_unidades):
        linha_desc = df_0190[df_0190["unidade"].str.upper() == unidade]
        if linha_desc.empty:
            print(f"[AVISO] Unidade '{unidade}' não encontrada na base 0190.")
            continue

        descricao = str(linha_desc.iloc[0]["descrição"]).strip()
        registro = f"|0190|{unidade}|{descricao}|"
        registros_0190.append(registro)

    print(f"[INFO] Total de unidades G140: {len(unidades_g140)}")
    print(f"[INFO] Já existentes no SPED base: {len(unidades_existentes)}")
    print(f"[INFO] Novas unidades adicionadas: {len(novas_unidades)}")
    print(f"[✓] Total final de registros 0190: {len(registros_0190)}")

    return registros_0190

def gerar_0500(df_ciap, arquivos_sped, registros_g126, mes_atual, ano_atual):
    """
    Gera os registros 0500 com base no df_ciap ou SPED do mês anterior, conforme presença de G126.

    Parâmetros:
        df_ciap: DataFrame da 'Base dados CIAP'.
        arquivos_sped: Lista de arquivos SPED.
        registros_g126: Lista com os registros G126.
        mes_atual, ano_atual: Inteiros com o mês e ano do período atual do SPED sendo gerado.

    Retorna:
        Lista com os registros 0500 formatados.
    """
    registros = []

    colunas_necessarias = ["dt_inc", "cod_ nat_cc", "ind_cta", "nível", "cod_cta", "nome_cta"]
    origem = "df_ciap"
    origem_0500 = []
    # CASO 1 – Itens novos => gerar com base no df_ciap
    if registros_g126:
        print("[INFO] G126 encontrado: gerando 0500 com base no df_ciap.")
        for col in colunas_necessarias:
            if col not in df_ciap.columns:
                raise ValueError(f"Coluna obrigatória '{col}' ausente no df_ciap.")

        df_limpo = df_ciap[colunas_necessarias].drop_duplicates()

        for idx, row in df_limpo.iterrows():
            try:
                dt_inclusao = pd.to_datetime(str(row["dt_inc"]).strip(), dayfirst=True).strftime("%d%m%Y")
            except Exception as e:
                dt_inclusao = str(row["dt_inc"]).strip()
                registrar_erro(origem=origem, linha=idx, arquivo="N/A", motivo=f"Data inválida: {e}")

            linha = (
                f"|0500|{dt_inclusao}|01|"
                f"{str(row['cod_ nat_cc']).strip()}|"
                f"{str(row['ind_cta']).strip()}|"
                f"{str(row['nível']).strip()}|"
                f"{str(row['cod_cta']).strip()}|"
                f"{str(row['nome_cta']).strip()}|"
            )
            registros.append(linha)

            # Registrar origem
            registrar_origem("0500", origem, idx, f"cod_cta: {row['cod_cta']}", origem_0500)

        print(f"[INFO] Total de registros 0500 gerados com base no df_ciap: {len(registros)}")
        return registros, origem_0500

    # CASO 2 – Sem G126 => buscar dados no SPED do mês anterior
    print("[INFO] G126 não encontrado: tentando extrair 0500 do SPED do mês anterior.")

    data_referencia = datetime(ano_atual, mes_atual, 1) - relativedelta(months=1)
    mes_anterior, ano_anterior = data_referencia.month, data_referencia.year

    arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes_anterior, ano_anterior)])
    if not arquivos_filtrados:
        msg = f"SPED não encontrado para {mes_anterior:02d}/{ano_anterior}."
        registrar_erro("gerar_0500", "-", f"SPED_{mes_anterior:02d}_{ano_anterior}", msg)
        print(f"[AVISO] {msg}")
        return [], []

    try:
        dados_sped = extrair_0500_dados(arquivos_filtrados)
        for idx, linha in enumerate(dados_sped):
            registros.append(linha)
            registrar_origem("0500", "SPED anterior", idx, f"Arquivo: {os.path.basename(arquivos_filtrados[0])}", origem_0500)
    except Exception as e:
        registrar_erro("extrair_0500_dados", "-", arquivos_filtrados[0], str(e))
        print(f"[ERRO] Falha ao extrair dados 0500 do SPED anterior: {e}")
        return [], []
    
    print(f"[INFO] Total de registros 0500 reaproveitados do SPED anterior: {len(registros)}")
    return registros, origem_0500

def gerar_0600(df_ciap, arquivos_sped, registros_g126, mes_atual, ano_atual):
    """
    Gera os registros 0500 com base no df_ciap ou SPED do mês anterior, conforme presença de G126.

    Parâmetros:
        df_ciap: DataFrame da 'Base dados CIAP'.
        arquivos_sped: Lista de arquivos SPED.
        registros_g126: Lista com os registros G126.
        mes_atual, ano_atual: Inteiros com o mês e ano do período atual do SPED sendo gerado.
        extrair_0500_sped: Função que extrai os dados 0500 dos arquivos SPED.

    Retorna:
        Lista com os registros 0500 formatados.
    """
    registros = []
    origem_0600 = []
    colunas_necessarias = ["dt_inc", "cod_cccus", "ccus"]

    # CASO 1 – Itens novos => gerar com base no df_ciap
    if registros_g126:
        print("[INFO] G126 encontrado: gerando 0600 com base no df_ciap.")
        for col in colunas_necessarias:
            if col not in df_ciap.columns:
                raise ValueError(f"Coluna obrigatória '{col}' ausente no df_ciap.")

        df_limpo = df_ciap[colunas_necessarias].drop_duplicates()

        for idx, row in df_limpo.iterrows():
            try:
                dt_inclusao = pd.to_datetime(row["dt_inc"]).strftime("%d%m%Y")
            except Exception:
                dt_inclusao = str(row["dt_inc"]).strip()

            linha = (
                f"|0600|{dt_inclusao}|"
                f"{str(row['cod_cccus']).strip()}|"
                f"{str(row['ccus']).strip()}|"
            )
            registros.append(linha)
            registrar_origem("0600", 'df_ciap', idx, f"cod_cccus: {row['cod_cccus']}", origem_0600)
        print(f"[INFO] Total de registros 0600 gerados com base no df_ciap: {len(registros)}")
        return registros, origem_0600

    # CASO 2 – Sem G126 => buscar dados no SPED do mês anterior
    print("[INFO] G126 não encontrado: tentando extrair 0600 do SPED do mês anterior.")

    data_referencia = datetime(ano_atual, mes_atual, 1) - relativedelta(months=1)
    mes_anterior, ano_anterior = data_referencia.month, data_referencia.year

    arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes_anterior, ano_anterior)])
    if not arquivos_filtrados:
        print(f"[AVISO] Nenhum SPED localizado para {mes_anterior:02d}/{ano_anterior}. 0600 não gerado.")
        return [], []
    

def gerar_9900(
    bloco_g,
    registros_0200,
    registros_0300_0305,
    registros_0150,
    registros_0190,
    registros_0500,
    registros_0600,
    arquivos_sped,
    mes,
    ano
):
    """
    Gera os registros 9900 contabilizando todos os registros dos arquivos SPED e os registros gerados manualmente.
    """

    contador_registros = defaultdict(int)

    # 1. Filtrar apenas o SPED do mês/ano vigente
    arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes, ano)])
    if not arquivos_filtrados:
        print(f"[AVISO] Nenhum SPED encontrado para {mes:02d}/{ano}. Apenas registros gerados manualmente serão considerados.")

    # 2. Contar os registros existentes no SPED do mês/ano
    for arquivo in arquivos_filtrados:
        try:
            with open(arquivo, "r", encoding="latin1") as f:
                for linha in f:
                    if linha.startswith("|"):
                        partes = linha.strip().split("|")
                        if len(partes) > 1:
                            reg = partes[1]
                            contador_registros[reg] += 1
        except Exception as e:
            print(f"[ERRO] Ao ler arquivo SPED '{arquivo}': {e}")

    # 3. Contar os registros gerados manualmente
    def contar(lista_registros):
        for linha in lista_registros:
            partes = linha.strip().split("|")
            if len(partes) > 1:
                reg = partes[1]
                contador_registros[reg] += 1

    contar(bloco_g)
    contar(registros_0200)
    contar(registros_0300_0305)
    contar(registros_0150)
    contar(registros_0190)
    contar(registros_0500)
    contar(registros_0600)

    # 4. Gerar registros 9900 individuais
    registros_9900 = []
    for reg, qtd in sorted(contador_registros.items()):
        registros_9900.append(f"|9900|{reg}|{qtd}|")

    # 5. Adicionar o próprio 9900, depois 9990 e 9999
    total_9900 = len(registros_9900) + 3  # linha do 9900 + 9990 + 9999
    registros_9900.append(f"|9900|9900|{total_9900}|")

    total_registros = len(registros_9900) + 1  # +1 do 9999
    registros_9900.append(f"|9990|{total_registros}|")
    registros_9900.append(f"|9999|1|")

    print(f"\n===== RESUMO GERAÇÃO 9900 =====")
    print(f"[✓] SPED analisado: {mes:02d}/{ano}")
    print(f"[✓] Tipos de registros encontrados: {len(registros_9900) - 2}")
    print(f"[✓] Total de registros no bloco 9900: {len(registros_9900)}")
    print(f"[✓] Total final incluindo 9999: {total_registros + 1}")

    return registros_9900