from parser.sped_parser import extrair_0200_dados, extrair_0150_dados, extrair_0500_dados, extrair_0600_dados
from parser.sped_parser import filtrar_arquivos_relevantes
import re
import pandas as pd
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta
from helpers import (
    eh_valor_vazio,
    registrar_erro,
    registrar_origem,
    normalizar_cod_item_sped,
    normalizar_cod_item_sped_sem_sufixo_ciap,
    deduplicar_preservando_ordem,
)
import os

def limpar_valor(v):
    if str(v).strip() in ["0", "0,0", "0.0", "0,00", "0.00", "nan", "None"]:
        return ""
    return str(v).strip()

def normalizar_cod_cta(valor):
    try:
        return str(int(float(valor))).zfill(5)
    except:
        return "00000"

def converter_data_excel_segura(valor):
    """
    Converte:
    - datetime
    - número serial Excel
    - string brasileira
    """
    if pd.isna(valor):
        return None

    # Se já for datetime
    if isinstance(valor, pd.Timestamp):
        return valor

    # Se for número (Excel serial)
    if isinstance(valor, (int, float)):
        try:
            return pd.to_datetime(valor, unit="D", origin="1899-12-30")
        except Exception:
            return None

    # Se for string
    try:
        return pd.to_datetime(str(valor).strip(), dayfirst=True)
    except Exception:
        return None

def gerar_0200(df_utilizados, arquivos_sped, log_erros=None):
    registros_0200 = []
    origem_0200 = []

    if log_erros is None:
        log_erros = []

    df_utilizados = df_utilizados[df_utilizados["tipo_mov"] == "IM"]

    if df_utilizados.empty:
        return [], []

    # 🔵 Dicionário:
    # chave = código base (sem letra)
    # valor = lista de códigos originais (com letra)
    cod_map = {}

    for idx, linha in df_utilizados.iterrows():
        raw_cod_item = linha.get("código item sped", linha.get("cod_item_sped", ""))
        cod_item_0200 = normalizar_cod_item_sped_sem_sufixo_ciap(raw_cod_item)

        if not cod_item_0200:
            continue

        cod_base = cod_item_0200

        cod_map.setdefault(cod_base, []).append(cod_item_0200)

    print(f"[INFO] Total códigos base únicos: {len(cod_map)}")

    # 🔎 Carregar todos os 0200 do SPED
    registros_dict = {}
    for arquivo in arquivos_sped:
        dados_arquivo = extrair_0200_dados([arquivo])
        registros_dict.update(dados_arquivo)

    encontrados = 0
    nao_encontrados = 0

    # 🔁 Para cada código base
    for cod_base, cod_originais in cod_map.items():

        if cod_base not in registros_dict:
            registrar_erro(
                "0200",
                cod_base,
                "TODOS_SPEDs",
                f"Código {cod_base} não encontrado no 0200",
                log_destino=log_erros
            )
            nao_encontrados += 1
            continue

        info = registros_dict[cod_base]

        unidade = info.get('unidade_inventario', '')
        if unidade in ["PE#", "PÇ"]:
            unidade = "PEC"

        cest = info.get('cest', '')

        # 🔵 Gerar um 0200 para cada código ORIGINAL (com letra)
        for cod_original in deduplicar_preservando_ordem(cod_originais):

            linha_0200 = (
                f"|0200|{cod_original}|"
                f"{info.get('descricao_item', '')}|"
                f"{info.get('codigo_barra', '')}|"
                f"|"
                f"{unidade}|"
                f"08|"
                f"{info.get('cod_ncm', '')}|"
                f"{info.get('ex_ipi', '')}|"
                f"{info.get('cod_gen', '')}|"
                f"{info.get('cod_lst', '')}|"
                f"{info.get('aliq_icms', '')}|"
                f"{limpar_valor(cest)}|"
            )

            registros_0200.append(linha_0200)
            registrar_origem("0200", "SPED", "-", f"código item {cod_original}", origem_0200)
            encontrados += 1

    print(f"[OK] Itens encontrados: {encontrados}")
    print(f"[AVISO] Itens não encontrados: {nao_encontrados}")

    # 🔒 Remove duplicados mantendo ordem
    registros_0200 = deduplicar_preservando_ordem(registros_0200)

    return registros_0200, origem_0200

def gerar_0300_0305(df_utilizadas, df_ciap, log_erros=None):
    """
    Gera os registros 0300 e 0305 para os itens do G125,
    com base na planilha 'Base dados CIAP'.

    Gera um par 0300/0305 para cada código de item SPED único usado no G125.
    """

    registros = []
    origem_0300 = []
    origem_0305 = []

    if log_erros is None:
        log_erros = []

    # ===============================
    # 🔒 Normalização segura
    # ===============================

    df_utilizadas = df_utilizadas.copy()
    df_ciap = df_ciap.copy()

    df_utilizadas["código item sped"] = df_utilizadas["código item sped"].apply(normalizar_cod_item_sped)
    df_ciap["código item sped"] = df_ciap["código item sped"].apply(normalizar_cod_item_sped)
    df_utilizadas = df_utilizadas[df_utilizadas["código item sped"] != ""]

    # ===============================
    # 🔵 Trabalhar apenas com itens únicos
    # ===============================

    itens_unicos = deduplicar_preservando_ordem(
        df_utilizadas["código item sped"].tolist()
    )

    print(f"[INFO] Total de itens únicos para 0300/0305: {len(itens_unicos)}")

    # ===============================
    # 🔁 Loop por item único
    # ===============================

    for cod_item in itens_unicos:

        linhas_ciap = df_ciap[df_ciap["código item sped"] == cod_item]

        if linhas_ciap.empty:
            print(f"[AVISO] Código item '{cod_item}' não encontrado na Base dados CIAP.")
            registrar_erro(
                "0300/0305",
                cod_item,
                "df_utilizadas",
                f"Código item {cod_item} não encontrado no CIAP",
                log_destino=log_erros
            )
            continue

        if len(linhas_ciap) > 1:
            print(f"[AVISO] Código item '{cod_item}' duplicado na Base dados CIAP. Usando a primeira ocorrência.")
            registrar_erro(
                "0300/0305",
                cod_item,
                "df_ciap",
                f"Código item {cod_item} duplicado no CIAP; usada a primeira ocorrência",
                log_destino=log_erros
            )

        idx_ciap = linhas_ciap.index[0]
        linha = linhas_ciap.iloc[0]

        def campo_ciap(nome_coluna):
            valor = linha.get(nome_coluna, "")
            if eh_valor_vazio(valor):
                return ""
            if isinstance(valor, float) and valor.is_integer():
                return str(int(valor))
            return str(valor).strip()

        ident_merc = campo_ciap("ident_merc")
        descr_item = campo_ciap("descr_item")
        cod_prnc = campo_ciap("cod_prnc")
        cod_cta = campo_ciap("cod_cta")
        cod_cccus = campo_ciap("cod_cccus")
        func = campo_ciap("func")
        vida_util = campo_ciap("vida_util")

        if ident_merc == "1":
            cod_principal = ""
        elif ident_merc == "2":
            cod_principal = cod_prnc
        else:
            cod_principal = ""
            print(f"[AVISO] IDENT_MERC inválido para código item '{cod_item}': '{ident_merc}'. Campo COD_PRNC será deixado vazio.")
            registrar_erro(
                "0300/0305",
                cod_item,
                "df_ciap",
                f"IDENT_MERC inválido para o código item {cod_item}: {ident_merc}",
                log_destino=log_erros
            )

        linha_0300 = (
            f"|0300|{cod_item}|{ident_merc}|"
            f"{descr_item}|{cod_principal}|{cod_cta}|048|"
        )

        linha_0305 = (
            f"|0305|{cod_cccus}|{func}|{vida_util}|"
        )

        registros.append(linha_0300)
        registros.append(linha_0305)

        registrar_origem(
            "0300",
            "df_ciap",
            idx_ciap,
            f"cod_item: {cod_item}",
            origem_0300
        )

        registrar_origem(
            "0305",
            "df_ciap",
            idx_ciap,
            f"cod_item: {cod_item}",
            origem_0305
        )

    print(f"[INFO] Total final de registros 0300/0305 gerados: {len(registros)}")

    return registros, origem_0300, origem_0305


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

    Retorna:
        Lista de strings no padrão |0190|Unidade|Descrição| (somente novas unidades).
    """
    unidades_g140 = set()
    registros_0190 = []

    # 1. Extrair unidades do G140
    for linha in registros_g140:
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
        print(f"[INFO] Unidades 0190 já presentes no SPED base: {len(unidades_existentes)}")
    except FileNotFoundError:
        print(f"[ERRO] Arquivo base '{arquivo_base}' não encontrado.")

    # 3. Gerar apenas os novos 0190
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
    print(f"[✓] Novas unidades adicionadas: {len(novas_unidades)}")
    print(f"[✓] Total final de registros 0190 (somente novos): {len(registros_0190)}")

    return registros_0190

def gerar_0500(df_ciap, arquivos_sped, registros_g126, mes_atual, ano_atual, log_erros=None):
    """
    Gera os registros 0500 com base no df_ciap ou SPED do mês anterior, conforme presença de G126.

    Parâmetros:
        df_ciap: DataFrame da 'Base dados CIAP'.
        arquivos_sped: Lista de arquivos SPED.
        registros_g126: Lista com os registros G126.
        mes_atual, ano_atual: Inteiros com o mês e ano do período atual do SPED sendo gerado.

    Retorna:
        Lista com os registros 0500 formatados e lista de origem.
    """
    registros = []
    origem_0500 = []
    origem = "df_ciap"

    if log_erros is None:
        log_erros = []

    colunas_necessarias = ["dt_inc", "cod_ nat_cc", "ind_cta", "nível", "cod_cta", "nome_cta"]

    # CASO 1 – G126 existe: gerar com base no df_ciap
    if all(col in df_ciap.columns for col in colunas_necessarias):
        print("[INFO] Tentando gerar 0500 com base no df_ciap.")

        for col in colunas_necessarias:
            if col not in df_ciap.columns:
                raise ValueError(f"Coluna obrigatória '{col}' ausente no df_ciap.")

        # Filtra apenas itens ativados quando a coluna existir.
        if "item ativado" in df_ciap.columns:
            df_filtrado = df_ciap[df_ciap["item ativado"].astype(str).str.lower().str.strip() == "sim"].copy()
        else:
            df_filtrado = df_ciap.copy()
        df_filtrado["cod_cta"] = df_filtrado["cod_cta"].apply(normalizar_cod_cta)
        # Gera todas as linhas com base nos itens
        for idx, row in df_filtrado.iterrows():
            
            data_convertida = converter_data_excel_segura(row["dt_inc"])

            if data_convertida is None:
                registrar_erro(origem, idx, "N/A", "Data inválida", log_destino=log_erros)
                continue

            dt_inclusao = data_convertida.strftime("%d%m%Y")


            linha = (
                f"|0500|{dt_inclusao}|"
                f"{str(row['cod_ nat_cc']).strip().zfill(2)}|"
                f"{str(row['ind_cta']).strip()}|"
                f"{str(row['nível']).strip()}|"
                f"{str(row['cod_cta']).strip()}|"
                f"{str(row['nome_cta']).strip()}|"
            )
            registros.append(linha)
            registrar_origem("0500", origem, idx, f"cod_cta: {row['cod_cta']}", origem_0500)

        # Remove duplicadas
        registros = deduplicar_preservando_ordem(registros)
        print(f"[INFO] Total de registros 0500 gerados com base no df_ciap (deduplicado): {len(registros)}")
        if registros:
            return registros, origem_0500

    # CASO 2 – Sem G126 => buscar dados no SPED do mês anterior
    print("[INFO] 0500 não gerado pelo df_ciap: tentando extrair do SPED do mês anterior.")

    data_referencia = datetime(ano_atual, mes_atual, 1) - relativedelta(months=1)
    mes_anterior, ano_anterior = data_referencia.month, data_referencia.year

    arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes_anterior, ano_anterior)])
    if not arquivos_filtrados:
        msg = f"SPED não encontrado para {mes_anterior:02d}/{ano_anterior}."
        registrar_erro("gerar_0500", "-", f"SPED_{mes_anterior:02d}_{ano_anterior}", msg, log_destino=log_erros)
        print(f"[AVISO] {msg}")
        return [], []

    try:
        dados_sped_dict = extrair_0500_dados(arquivos_filtrados)
        for idx, linha_0500 in enumerate(dados_sped_dict):
            registros.append(linha_0500)
            registrar_origem("0500", "SPED anterior", idx, f"Arquivo: {os.path.basename(arquivos_filtrados[0])}", origem_0500)
    except Exception as e:
        registrar_erro("extrair_0500_dados", "-", arquivos_filtrados[0], str(e), log_destino=log_erros)
        print(f"[ERRO] Falha ao extrair dados 0500 do SPED anterior: {e}")
        return [], []

    print(f"[INFO] Total de registros 0500 reaproveitados do SPED anterior: {len(registros)}")
    return registros, origem_0500

def gerar_0600(df_ciap, arquivos_sped, registros_g126, mes_atual, ano_atual, log_erros=None):
    registros = []
    origem_0600 = []
    colunas_necessarias = ["dt_inc", "cod_cccus", "ccus"]

    if all(col in df_ciap.columns for col in colunas_necessarias):
        print("[INFO] Tentando gerar 0600 com base no df_ciap.")
        for col in colunas_necessarias:
            if col not in df_ciap.columns:
                raise ValueError(f"Coluna obrigatória '{col}' ausente no df_ciap.")

        df_novos = df_ciap

        df_limpo = df_novos[colunas_necessarias].drop_duplicates()

        for idx, row in df_limpo.iterrows():
            data_convertida = converter_data_excel_segura(row["dt_inc"])

            if data_convertida is None:
                if log_erros is not None:
                    registrar_erro("0600", idx, "N/A", "Data inválida", log_destino=log_erros)
                continue

            dt_inclusao = data_convertida.strftime("%d%m%Y")
            linha = (
                f"|0600|{dt_inclusao}|"
                f"{str(row['cod_cccus']).strip()}|"
                f"{str(row['ccus']).strip()}|"
            )
            registros.append(linha)
            registrar_origem("0600", 'df_ciap', idx, f"cod_cccus: {row['cod_cccus']}", origem_0600)
        registros = deduplicar_preservando_ordem(registros)
        print(f"[INFO] Total de registros 0600 gerados com base no df_ciap: {len(registros)}")
        if registros:
            return registros, origem_0600

    # Sem G126, tentar buscar do SPED do mês anterior
    print("[INFO] 0600 não gerado pelo df_ciap: tentando extrair do SPED do mês anterior.")
    data_referencia = datetime(ano_atual, mes_atual, 1) - relativedelta(months=1)
    mes_anterior, ano_anterior = data_referencia.month, data_referencia.year

    arquivos_filtrados = filtrar_arquivos_relevantes(arquivos_sped, [(mes_anterior, ano_anterior)])
    if not arquivos_filtrados:
        print(f"[AVISO] Nenhum SPED localizado para {mes_anterior:02d}/{ano_anterior}. 0600 não gerado.")
        return [], []

    try:
        dados_0600 = extrair_0600_dados(arquivos_filtrados)
        for idx, linha in enumerate(dados_0600):
            registros.append(linha)
            registrar_origem("0600", "SPED anterior", idx, f"Arquivo: {os.path.basename(arquivos_filtrados[0])}", origem_0600)
        print(f"[INFO] Total de registros 0600 reaproveitados: {len(registros)}")
        return registros, origem_0600
    except Exception as e:
        print(f"[ERRO] Falha ao extrair dados 0600: {e}")
        if log_erros is not None:
            registrar_erro("extrair_0600_dados", "-", arquivos_filtrados[0], str(e), log_destino=log_erros)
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

