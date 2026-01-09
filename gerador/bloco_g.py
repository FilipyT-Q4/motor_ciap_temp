from datetime import datetime, timedelta
import math
import pandas as pd
import unicodedata
from dateutil.relativedelta import relativedelta
from parser.sped_parser import extrair_c100_dados, filtrar_arquivos_relevantes, extrair_c170_dados
import re
from helpers import registrar_erro

def normalizar_chave(chave_str):
    """
    Remove todos os espaços da chave e retorna exatamente os primeiros 44 dígitos numéricos.
    Se a quantidade de dígitos for diferente de 44 após a limpeza, retorna None.
    """
    if not chave_str:
        return None

    # Remove todos os espaços e mantém apenas dígitos
    apenas_digitos = re.sub(r"\D", "", str(chave_str))

    if len(apenas_digitos) == 44:
        return apenas_digitos
    else:
        print(f"[ERRO] Chave com {len(apenas_digitos)} dígitos após limpeza: {chave_str!r}")
        return None
        
def format_valor(valor):
    """
    Converte valores mal formatados como '248,578,14', '5.178.71', etc.
    para float e retorna como string no padrão brasileiro: 248578,14
    (sem separador de milhar)
    """
    if pd.isna(valor):  # Trata NaN diretamente
        return "0,00"

    if isinstance(valor, str):
        valor = valor.strip()
        if not valor:
            return "0,00"

        # Corrige vírgulas duplicadas: '248,578,14' → '248578,14'
        if valor.count(',') > 1:
            partes = valor.split(',')
            valor = ''.join(partes[:-1]) + ',' + partes[-1]

        # Corrige pontos duplicados (sem vírgula): '5.178.71' → '5178.71'
        if valor.count('.') > 1 and ',' not in valor:
            partes = valor.split('.')
            valor = ''.join(partes[:-1]) + '.' + partes[-1]

        # Corrige formato brasileiro: '5.178,71' → '5178.71'
        valor = valor.replace('.', '').replace(',', '.')

    try:
        valor_float = float(valor)
        if math.isnan(valor_float):
            return "0,00"
    except Exception as e:
        print(f"[ERRO] Valor inválido para conversão: '{valor}' ({e})")
        return "0,00"

    return f"{valor_float:.2f}".replace('.', ',')
    
def format_decimal(valor):
    """Formata um número float para padrão brasileiro: 123456789,01 (sem milhar)."""
    if pd.isna(valor):
        return "0,00"
    
    try:
        valor_float = float(valor)
    except Exception:
        return "0,00"
    
    return f"{valor_float:.2f}".replace('.', ',')

def parse_float(valor):
    """Converte string com ponto e vírgula para float de forma segura."""
    if pd.isna(valor):
        return 0.0
    return float(str(valor).replace('.', '').replace(',', '.').strip())

def parse_data_brasileira(data_str):
    """
    Converte datas como '2082023', '9122022', '5042023' ou '2024-12-05 00:00:00' para datetime.
    """
    # Se já for datetime, retorna direto
    if isinstance(data_str, datetime):
        return data_str

    data_str = str(data_str).strip()

    # Se parecer ISO (ex: '2024-12-05 00:00:00')
    if "-" in data_str:
        try:
            return pd.to_datetime(data_str)
        except Exception:
            pass

    if not data_str.isdigit():
        raise ValueError(f"Valor não numérico: {data_str}")

    if len(data_str) == 8:
        dia = int(data_str[:2])
        mes = int(data_str[2:4])
        ano = int(data_str[4:])
    elif len(data_str) == 7:
        dia = int(data_str[0])
        mes = int(data_str[1:3])
        ano = int(data_str[3:])
    elif len(data_str) == 6:
        dia = int(data_str[0])
        mes = int(data_str[1])
        ano = int(data_str[2:])
    else:
        raise ValueError(f"Formato inválido: {data_str}")

    return datetime(ano, mes, dia)


def gerar_g110(registros_g125, df_fator, df_ciap, mes, ano, outros_creditos=0):
    # === Datas Inicial e Final ===
    data_ini = f"01{mes:02d}{ano}"
    ultimo_dia = (datetime(ano, mes % 12 + 1, 1) - timedelta(days=1)).day
    data_fim = f"{ultimo_dia:02d}{mes:02d}{ano}"

    # === Somatórios G125 ===
    saldo_inicial = 0
    soma_parcelas = 0

    for linha in registros_g125:
        partes = linha.split('|')
        if len(partes) < 11:
            continue

        tipo_mov = partes[4].strip()
        cod_parcela = partes[9].strip().zfill(3)
        parcela_valor = parse_float(partes[10])
        soma_parcelas += parcela_valor

        if tipo_mov == 'SI' and cod_parcela == '048':
            icms = parse_float(partes[5])
            frete = parse_float(partes[7])
            difal = parse_float(partes[8])
            saldo_inicial += icms + frete + difal + parcela_valor
    # === Leitura e filtro da planilha Fator CIAP ===
    df_fator["período"] = pd.to_datetime(df_fator["período"], format="%d%m%Y", errors="coerce")
    linha_fator = df_fator[
        (df_fator["período"].dt.month == mes) &
        (df_fator["período"].dt.year == ano)
    ]

    if linha_fator.empty:
        raise ValueError(f"Período {mes:02d}/{ano} não encontrado na planilha Fator CIAP")

    def to_float_br(valor):
        return float(str(valor).strip().replace(',', '.'))

    v_saida_trib = to_float_br(linha_fator.iloc[0]["valor total saídas tributadas"])
    v_saida_total = to_float_br(linha_fator.iloc[0]["valor total saídas"])
    fator_aprop = to_float_br(linha_fator.iloc[0]["fator de apropriação"])

    # === Localização da coluna de Valor Recorrente (tratando variações) ===
    def normalizar(texto):
        if pd.isna(texto):
            return ""
        texto = str(texto).replace('\n', ' ').strip()
        texto = unicodedata.normalize('NFKD', texto).encode('ASCII', 'ignore').decode('utf-8')
        return texto.lower()

    MESES_PT = {
        1: "janeiro", 2: "fevereiro", 3: "marco", 4: "abril",
        5: "maio", 6: "junho", 7: "julho", 8: "agosto",
        9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"
    }

    col_credito = f"valor recorrente ({MESES_PT[mes]}/{str(ano)[2:]})"
    col_recorrente = [
        c for c in df_ciap.columns
        if normalizar(col_credito) in normalizar(c)
    ]

    if not col_recorrente:
        raise ValueError(f"Coluna para '{col_credito}' não encontrada na Base CIAP")

    v_icms_aprop = df_ciap[col_recorrente[0]].fillna(0).sum()


    return (
        f"|G110|{data_ini}|{data_fim}|"
        f"{format_valor(saldo_inicial)}|"
        f"{format_valor(soma_parcelas)}|"
        f"{format_valor(v_saida_trib)}|"
        f"{format_valor(v_saida_total)}|"
        f"{str(fator_aprop).replace('.', ',')}|"
        f"{format_valor(v_icms_aprop)}|"
        f"{format_valor(outros_creditos)}|"
    )

def gerar_g125(df_ciap, mes, ano):
    registros = []
    linhas_utilizadas = []
    data_mov = f"01{mes:02d}{ano}"

    # Filtra apenas os itens ativados
    ativados = df_ciap[df_ciap["item ativado"].str.lower() == "sim"]

    for idx, row in ativados.iterrows():
        raw_cod_item = str(row["código item sped"]).strip()
        cod_item = str(raw_cod_item).zfill(18)
        icms_proprio = row.get("valor icms nota fiscal", 0)
        icms_st = 0  # sempre zero
        frete = row.get("valor do frete", 0)
        difal = row.get("valor do difal", 0)
        parcela_num = str(row.get("parcela número", "0")).zfill(3)
        valor_parcela = row.get("parcela 1/48", 0)

        tipo_mov = "SI" if parcela_num == "048" else "IM"

        linha_g125 = (
            f"|G125|{cod_item}|{data_mov}|{tipo_mov}|"
            f"{format_valor(icms_proprio)}|{format_valor(icms_st)}|"
            f"{format_valor(frete)}|{format_valor(difal)}|"
            f"{parcela_num}|{format_valor(valor_parcela)}|"
        )
        registros.append(linha_g125)
        row_dict = row.to_dict()
        row_dict["data_mov"] = data_mov
        row_dict["tipo_mov"] = tipo_mov
        row_dict["cod_item_sped"] = cod_item
        linhas_utilizadas.append(row_dict)

        # Se SI, gerar linha BA
        if tipo_mov == "SI":
            linha_ba = (
                f"|G125|{cod_item}|{data_mov}|BA|0|0|0|0,0|000|0|"
            )
            registros.append(linha_ba)

    df_utilizados = pd.DataFrame(linhas_utilizadas)
    print(f"[INFO] G125: {len(registros)} registros gerados para {len(df_utilizados)} linhas utilizadas.")
    return registros, df_utilizados



def gerar_g126(df_fator, df_ciap, linhas_utilizadas, mes, ano):
    registros_g126_map = {}     # idx_item -> linha G126
    registros_g126_lista = []   # lista simples (0500 / 0600)
    total_aprop = 0.0

    # Apenas itens NOVOS
    df_novos = df_ciap[
        df_ciap["item novo"].astype(str).str.lower().str.strip() == "sim"
    ]

    # Criar lookup rápido pelo código do item SPED
    lookup_item = {
        str(row["cod_item_sped"]): idx
        for idx, row in linhas_utilizadas.iterrows()
    }

    for _, linha in df_novos.iterrows():
        raw_cod_item = str(linha["código item sped"]).strip()
        cod_item = raw_cod_item.zfill(18)

        # 🔗 índice técnico do item (baseado no G125)
        if cod_item not in lookup_item:
            continue  # item novo mas não ativado → ignora com segurança

        idx_item = lookup_item[cod_item]

        try:
            mes_ativ = linha["mês ativação"]
            if isinstance(mes_ativ, str):
                dt_inicio = pd.to_datetime("01/" + mes_ativ, format="%d/%m/%Y")
            else:
                dt_inicio = pd.Timestamp(mes_ativ).replace(day=1)
        except Exception as e:
            print(f"[ERRO] Mês Ativação inválido: {mes_ativ} ({e})")
            continue

        parcela = 1
        prox_data = dt_inicio

        while prox_data < datetime(ano, mes, 1):
            data_ini = prox_data.replace(day=1)
            data_fim = (data_ini + pd.offsets.MonthEnd(0)).date()

            data_ini_str = data_ini.strftime("%d%m%Y")
            data_fim_str = data_fim.strftime("%d%m%Y")
            parcela_str = str(parcela).zfill(3)

            periodo_str = data_ini.strftime("%d%m%Y")
            df_fator["período"] = df_fator["período"].astype(str).str.zfill(8)
            linha_fator = df_fator[df_fator["período"] == periodo_str]
            if linha_fator.empty:
                raise ValueError(f"Período {periodo_str} não encontrado na Fator CIAP.")

            saidas_trib = float(linha_fator.iloc[0]["valor total saídas tributadas"])
            saidas_total = float(linha_fator.iloc[0]["valor total saídas"])
            fator_aprop = linha_fator.iloc[0]["fator de apropriação"]

            valor_parcela = str(linha["parcela 1/48"]).strip()
            col_aprop = data_ini.strftime("%m/%Y").lower()
            valor_aprop = float(linha.get(col_aprop, 0.0))

            linha_g126 = (
                f"|G126|{data_ini_str}|{data_fim_str}|{parcela_str}|"
                f"{format_decimal(valor_parcela)}|"
                f"{format_decimal(saidas_trib)}|"
                f"{format_decimal(saidas_total)}|"
                f"{fator_aprop}|"
                f"{format_decimal(valor_aprop)}|"
            )

            # 🔗 vínculo estrutural
            registros_g126_map[idx_item] = linha_g126
            registros_g126_lista.append(linha_g126)
            total_aprop += valor_aprop

            parcela += 1
            prox_data += relativedelta(months=1)

    return registros_g126_map, registros_g126_lista, total_aprop

def validar_g126_unico(bloco_g):
    vistos = {}
    erros = []

    for idx, linha in enumerate(bloco_g):
        if linha.startswith("|G126|"):
            if linha in vistos:
                erros.append(
                    f"G126 reaproveitado nas linhas {vistos[linha]} e {idx}"
                )
            else:
                vistos[linha] = idx

    if erros:
        raise ValueError(
            "ERRO ESTRUTURAL CIAP – G126 duplicado:\n" + "\n".join(erros)
        )

def gerar_g130(df_utilizados, arquivos_sped,log_erros):
    """
    Gera os registros G130 com base nas notas utilizadas no G125 e nos arquivos SPED.
    """
    registros = []
    for idx, linha in df_utilizados.iterrows():
        chave_bruta = linha.get("chave xml", "")
        chave = normalizar_chave(chave_bruta)

        if not chave:
            print(f"[AVISO] Linha {idx}: Chave NFe inválida ou ausente: '{chave_bruta}'")
            registrar_erro("G130", str(linha.to_dict()), "Desconhecido", f"Chave NFe inválida ou ausente: '{chave_bruta}'", log_erros)
            continue

        data_doc = linha.get("dtlçto")
        if pd.isna(data_doc):
            print(f"[AVISO] Linha {idx}: Data de lançamento ausente.")
            registrar_erro("G130", str(linha.to_dict()), "Desconhecido", "Data de lançamento ausente.", log_erros)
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

        c100_dict = extrair_c100_dados(arquivos_filtrados)
        if chave not in c100_dict:
            print(f"[AVISO] Linha {idx}: Chave NFe {chave} não encontrada no C100.")
            registrar_erro("G130", str(linha.to_dict()), "Desconhecido", f"Chave NFe {chave} não encontrada no C100.", log_erros)
            continue

        dados = c100_dict[chave]

        # Garantir formatação correta da data de emissão
        try:
            data_emissao = dados.get("data_emissao")
            if isinstance(data_emissao, pd.Timestamp):
                data_formatada = data_emissao.strftime("%d%m%Y")
            elif isinstance(data_emissao, str) and len(data_emissao) == 8 and data_emissao.isdigit():
        # formato ddMMyyyy já correto
                data_formatada = data_emissao
            else:
        # tenta converter com formato explícito
                data_formatada = pd.to_datetime(data_emissao, format="%d%m%Y").strftime("%d%m%Y")
        except Exception as e:
            print(f"[ERRO] Linha {idx}: Data de emissão inválida na chave {chave}: {e}")
            continue

        ind_emit = str(dados.get("ind_emit", "0"))
        cod_part = str(dados.get("cod_part", "")).strip()
        cod_mod = str(dados.get("cod_mod", "")).zfill(2)  # Ex: 55
        serie = str(dados.get("serie", "")).zfill(3)      # Ex: 001
        numero = str(dados.get("numero", "")).zfill(9)    # Ex: 000006703

        linha_g130 = (
            f"|G130|{ind_emit}|{cod_part}|{cod_mod}|{serie}|{numero}|{chave}|{data_formatada}||"
        )

        registros.append(linha_g130)

    print(f"[INFO] G130: {len(registros)} gerados a partir de {len(df_utilizados)} itens G125.")
    return registros

def gerar_g140(df_utilizados, arquivos_sped, log_erros):
    """
    Gera os registros G140 com base nos itens utilizados no G125 e dados dos arquivos SPED.
    """
    registros = []
    df_utilizados = df_utilizados.copy()
    for idx, linha in df_utilizados.iterrows():
        chave = normalizar_chave(linha.get("chave xml", ""))

        if not chave or len(chave) != 44:
            print(f"[AVISO] Linha {idx}: Chave NFe inválida ou ausente: '{linha.get('chave xml', '')}'")
            registrar_erro("G140", str(linha.to_dict()), "Desconhecido", f"Chave NFe inválida ou ausente: '{linha.get('chave xml', '')}'", log_erros)
            continue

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

        c170_dict = extrair_c170_dados(arquivos_filtrados)
        if chave not in c170_dict:
            print(f"[AVISO] Linha {idx}: Chave NFe {chave} não encontrada nos registros C170.")
            registrar_erro("G140", str(linha.to_dict()), "Desconhecido", f"Chave NFe {chave} não encontrada no C170.", log_erros)
            continue

        raw_cod_item = str(linha.get("código item sped", "")).strip()
        cod_item_sped = re.sub(r"[^\d]", "", raw_cod_item).zfill(18)
        icms_proprio = (linha.get("valor icms nota fiscal", ""))
        frete_raw = linha.get("valor do frete", 0)
        frete = "0" if pd.isna(frete_raw) else (frete_raw)
        difal_raw = linha.get("valor do difal", 0)
        difal = "0" if pd.isna(difal_raw) else (difal_raw)

        encontrou = False
        for c170 in c170_dict[chave]:
            codigo_item_c170 = str(c170.get("codigo_item", "")).zfill(18)

            if codigo_item_c170 == cod_item_sped:
                numero_item = c170.get("numero_item", "").zfill(3)
                quantidade = str(c170.get('quantidade', 0))
                unidade = c170.get("unidade", "").strip().upper()
                if unidade in ["PE#", "PÇ"]:
                    unidade = "PEC"

                linha_g140 = (
                    f"|G140|{numero_item}|{cod_item_sped}|{quantidade}|{unidade}|{format_valor(icms_proprio)}|0|{format_valor(frete)}|{format_valor(difal)}|"
                )
                registros.append(linha_g140)
                encontrou = True
                break

        if not encontrou:
            print(f"[AVISO] Linha {idx}: Código item {cod_item_sped} não encontrado nos registros C170 da chave {chave}.")

    print(f"[INFO] G140: {len(registros)} gerados a partir de {len(df_utilizados)} itens G125.")
    return registros

def gerar_bloco_g_completo(
    registros_g110,
    registros_g125,
    registros_g130,
    registros_g140,
    registros_g126
):
    bloco = []

    # 1. Início do bloco G
    bloco.append("|G001|0|")
    bloco.append(registros_g110)

    # Trackers
    g130_usados = set()
    g140_usados = set()
    idx_g130 = 0
    idx_g140 = 0

    i = 0
    while i < len(registros_g125):
        linha = registros_g125[i]
        bloco.append(linha)

        partes = linha.split("|")
        if len(partes) < 5:
            i += 1
            continue

        tipo_mov = partes[4].strip()

        # Se for SI, incluir a próxima linha BA
        if tipo_mov == "SI" and (i + 1 < len(registros_g125)) and "|BA|" in registros_g125[i + 1]:
            i += 1
            bloco.append(registros_g125[i])

        # G130 - usar por ordem
        if idx_g130 < len(registros_g130):
            g130 = registros_g130[idx_g130]
            bloco.append(g130)
            g130_usados.add(g130)
            idx_g130 += 1

        # G140 - usar por ordem (assim como G130)
        if idx_g140 < len(registros_g140):
            g140 = registros_g140[idx_g140]
            bloco.append(g140)
            g140_usados.add(g140)
            idx_g140 += 1

        i += 1

    # 2. G126 (sempre após todos os G125/G130/G140)
    bloco.extend(registros_g126)

    # 3. Adicionar último G130 e G140 se não foram usados
    if registros_g130:
        ultimo_g130 = registros_g130[-1]
        if ultimo_g130 not in g130_usados:
            bloco.append(ultimo_g130)

    if registros_g140:
        ultimo_g140 = registros_g140[-1]
        if ultimo_g140 not in g140_usados:
            bloco.append(ultimo_g140)

    # 4. Rodapé G990
    bloco.append(f"|G990|{len(bloco) + 1}|")
    print("Total G125:", sum(1 for l in bloco if l.startswith("|G125|")))
    print("Total G130:", sum(1 for l in bloco if l.startswith("|G130|")))
    print("Total G140:", sum(1 for l in bloco if l.startswith("|G140|")))
    print("Total G126:", sum(1 for l in bloco if l.startswith("|G126|")))
    return bloco