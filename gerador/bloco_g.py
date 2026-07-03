from datetime import datetime, timedelta
import math
import pandas as pd
import unicodedata
from dateutil.relativedelta import relativedelta
from parser.sped_parser import extrair_c100_dados, filtrar_arquivos_relevantes, extrair_c170_dados
import re
from helpers import (
    registrar_erro,
    normalizar_cod_item_sped,
    normalizar_cod_item_sped_sem_sufixo_ciap,
)
from decimal import Decimal, ROUND_HALF_UP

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

def format_decimal_moeda(valor):
   """Formata número para padrão brasileiro com precisão financeira."""
   if pd.isna(valor):
        return "0,00"

   try:
        valor_decimal = Decimal(str(valor)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
   except Exception:
        return "0,00"

   return str(valor_decimal).replace(".", ",")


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


def gerar_g110(
    registros_g125,
    df_fator,
    df_ciap,
    linhas_utilizadas,
    mes,
    ano,
    outros_creditos=0,
    modo="novo"
):

    from datetime import datetime, timedelta
    import pandas as pd
    import unicodedata

    # ==============================
    # 📅 Datas
    # ==============================

    data_ini = f"01{mes:02d}{ano}"
    ultimo_dia = (datetime(ano, mes % 12 + 1, 1) - timedelta(days=1)).day
    data_fim = f"{ultimo_dia:02d}{mes:02d}{ano}"

    # ==============================
    # 📊 Somatórios G125
    # ==============================

    saldo_inicial = 0
    soma_parcelas = 0

    for linha in registros_g125:
        if linha.startswith("|G125|") and "|BA|" not in linha:

            partes = linha.split("|")

            valor_icms_proprio = float(partes[5].replace(",", "."))
            valor_icms_st = float(partes[6].replace(",", "."))
            valor_frete = float(partes[7].replace(",", "."))
            valor_difal = float(partes[8].replace(",", "."))
            valor_parcela = float(partes[10].replace(",", "."))

            if modo == "nao_novo":
                saldo_inicial += (
                    valor_icms_proprio +
                    valor_icms_st +
                    valor_frete +
                    valor_difal
                )

            soma_parcelas += valor_parcela

    # ==============================
    # 📈 Fator CIAP
    # ==============================

    df_fator_local = df_fator.copy()

    df_fator_local["período"] = (
        df_fator_local["período"]
        .astype(str)
        .str.strip()
        .str.zfill(8)
    )

    df_fator_local["período"] = pd.to_datetime(
        df_fator_local["período"],
        format="%d%m%Y",
        errors="coerce"
    )

    linha_fator = df_fator_local[
        (df_fator_local["período"].dt.month == mes) &
        (df_fator_local["período"].dt.year == ano)
    ]

    if linha_fator.empty:
        raise ValueError(
            f"Período {mes:02d}/{ano} não encontrado na planilha Fator CIAP"
        )

    def to_float_br(valor):
        return float(str(valor).strip().replace(",", "."))

    v_saida_trib = to_float_br(
        linha_fator.iloc[0]["valor total saídas tributadas"]
    )

    v_saida_total = to_float_br(
        linha_fator.iloc[0]["valor total saídas"]
    )

    fator_aprop = to_float_br(
        linha_fator.iloc[0]["fator de apropriação"]
    )

    # ==============================
    # 💰 Valor ICMS apropriado
    # ==============================

    def normalizar(texto):
        if pd.isna(texto):
            return ""
        texto = str(texto).replace("\n", " ").strip()
        texto = unicodedata.normalize(
            "NFKD", texto
        ).encode("ASCII", "ignore").decode("utf-8")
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
        raise ValueError(
            f"Coluna para '{col_credito}' não encontrada na Base CIAP"
        )

    codigos_utilizados = {
        normalizar_cod_item_sped(valor)
        for valor in linhas_utilizadas["cod_item_sped"]
        if normalizar_cod_item_sped(valor)
    }

    df_filtrado = df_ciap[
        df_ciap["código item sped"]
        .apply(normalizar_cod_item_sped)
        .isin(codigos_utilizados)
    ]

    v_icms_aprop = (
        df_filtrado[col_recorrente[0]]
        .fillna(0)
        .sum()
    )

    # ==============================
    # 🧾 Retorno formatado
    # ==============================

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
def consolidar_g110(g110_nao_novo, g110_novo):

    p1 = g110_nao_novo.split("|")
    p2 = g110_novo.split("|")

    def to_float(v):
        return float(v.replace(",", "."))

    saldo_inicial = to_float(p1[4]) + to_float(p2[4])
    soma_parcelas = to_float(p1[5]) + to_float(p2[5])
    v_saida_trib = to_float(p1[6])  # igual para ambos
    v_saida_total = to_float(p1[7])
    fator = p1[8]
    v_icms_aprop = to_float(p1[9]) + to_float(p2[9])
    outros_creditos = to_float(p1[10]) + to_float(p2[10])

    return (
        f"|G110|{p1[2]}|{p1[3]}|"
        f"{format_valor(saldo_inicial)}|"
        f"{format_valor(soma_parcelas)}|"
        f"{format_valor(v_saida_trib)}|"
        f"{format_valor(v_saida_total)}|"
        f"{str(fator).replace('.', ',')}|"
        f"{format_valor(v_icms_aprop)}|"
        f"{format_valor(outros_creditos)}|"
    )


def gerar_g125(df_ciap, mes, ano, modo="novo"):
    registros = []
    linhas_utilizadas = []
    data_mov = f"01{mes:02d}{ano}"

    ativados = df_ciap[df_ciap["item ativado"].str.lower() == "sim"]

    for _, row in ativados.iterrows():

        # 🔒 regra nova: ignorar itens encerrados
        if str(row.get("parcelas restantes", "")).lower() == "encerrado":
            continue

        cod_item = normalizar_cod_item_sped(row.get("código item sped", ""))
        if not cod_item:
            print(f"[AVISO] G125: código item SPED vazio/inválido na linha: {row.to_dict()}")
            continue

        icms_proprio = row.get("valor icms nota fiscal", 0)
        frete = row.get("valor do frete", 0)
        difal = row.get("valor do difal", 0)
        parcela_num = f"{int(float(row.get('parcela número', 0))):03d}"
        valor_parcela = row.get("parcela 1/48", 0)

        # 🔵 diferença estrutural aqui
        if modo == "novo":
            tipo_mov = "IM"
            icms_st = row.get("valor do icms st", 0)
        else:
            tipo_mov = "SI"
            icms_st = row.get("valor do icms st", 0)

        linha_g125 = (
            f"|G125|{cod_item}|{data_mov}|{tipo_mov}|"
            f"{format_valor(icms_proprio)}|"
            f"{format_valor(icms_st)}|"
            f"{format_valor(frete)}|"
            f"{format_valor(difal)}|"
            f"{parcela_num}|"
            f"{format_valor(valor_parcela)}|"
        )

        registros.append(linha_g125)

        row_dict = row.to_dict()
        row_dict["data_mov"] = data_mov
        row_dict["cod_item_sped"] = cod_item
        row_dict["tipo_mov"] = tipo_mov
        row_dict["_g125_seq"] = len(linhas_utilizadas)
        linhas_utilizadas.append(row_dict)
        

        # 🔵 BA só existe no não novo quando parcela 048
        if  parcela_num == "048":
            linha_ba = (
                f"|G125|{cod_item}|{data_mov}|BA|0|0|0|0|000|0|"
            )
            registros.append(linha_ba)

    return registros, pd.DataFrame(linhas_utilizadas)



def gerar_g126(df_fator, df_ciap, linhas_utilizadas, mes, ano):
    """
    Gera os registros G126 para itens NOVOS.
    Blindado contra problemas de formatação do campo 'período'.
    """

    registros_g126_map = {}   # idx_item -> lista de G126
    registros_g126_lista = []
    total_aprop = Decimal("0.00")

    # ==============================
    # Normalização segura do período
    # ==============================
    df_fator_local = df_fator.copy()

    # Se já for datetime, não reconverte
    if not pd.api.types.is_datetime64_any_dtype(df_fator_local["período"]):
        df_fator_local["período"] = (
            df_fator_local["período"]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .str.strip()
            .str.zfill(8)
        )

        df_fator_local["período"] = pd.to_datetime(
            df_fator_local["período"],
            format="%d%m%Y",
            errors="coerce"
        )

    # Remove linhas inválidas
    df_fator_local = df_fator_local.dropna(subset=["período"])

    # ==============================
    # Filtrar apenas itens novos
    # ==============================
    df_novos = df_ciap[
        df_ciap["item novo"].astype(str).str.lower().str.strip() == "sim"
    ]

    # Mapeamento cod_item -> índice técnico do G125
    lookup_item = {
        normalizar_cod_item_sped(row["cod_item_sped"]): idx
        for idx, row in linhas_utilizadas.iterrows()
        if normalizar_cod_item_sped(row["cod_item_sped"])
    }

    for _, linha in df_novos.iterrows():

        cod_item = normalizar_cod_item_sped(linha.get("código item sped", ""))
        if not cod_item:
            continue

        if cod_item not in lookup_item:
            continue

        idx_item = lookup_item[cod_item]

        # ==============================
        # Data de ativação
        # ==============================
        try:
            mes_ativ = linha["mês ativação"]

            if isinstance(mes_ativ, str):
                dt_inicio = pd.to_datetime("01/" + mes_ativ, format="%d/%m/%Y")
            else:
                dt_inicio = pd.Timestamp(mes_ativ).replace(day=1)

        except Exception:
            continue

        prox_data = dt_inicio
        parcela = 1

        limite = datetime(ano, mes, 1)

        # ==============================
        # Geração mês a mês
        # ==============================
        while prox_data < limite:

            data_ini = prox_data.replace(day=1)
            data_fim = (data_ini + pd.offsets.MonthEnd(0)).date()

            parcela_str = str(parcela).zfill(3)

            # ==============================
            # Buscar fator CIAP por mês/ano
            # ==============================
            linha_fator = df_fator_local[
                (df_fator_local["período"].dt.month == data_ini.month) &
                (df_fator_local["período"].dt.year == data_ini.year)
            ]

            if linha_fator.empty:
                raise ValueError(
                    f"Período {data_ini.strftime('%d%m%Y')} "
                    f"não encontrado na Fator CIAP."
                )

            saidas_trib = Decimal(str(linha_fator.iloc[0]["valor total saídas tributadas"]).replace(",", "."))
            saidas_total = Decimal(str(linha_fator.iloc[0]["valor total saídas"]).replace(",", "."))
            fator_aprop = linha_fator.iloc[0]["fator de apropriação"]

            valor_parcela = Decimal(str(linha.get("parcela 1/48", 0)).replace(",", "."))

            col_aprop = data_ini.strftime("%m/%Y").lower()
            valor_aprop = Decimal(str(linha.get(col_aprop, 0)).replace(",", "."))

            linha_g126 = (
                f"|G126|{data_ini.strftime('%d%m%Y')}|"
                f"{data_fim.strftime('%d%m%Y')}|"
                f"{parcela_str}|"
                f"{format_decimal_moeda(valor_parcela)}|"
                f"{format_decimal_moeda(saidas_trib)}|"
                f"{format_decimal_moeda(saidas_total)}|"
                f"{str(fator_aprop).replace('.', ',')}|"
                f"{format_decimal_moeda(valor_aprop)}|"
            )

            registros_g126_map.setdefault(idx_item, []).append(linha_g126)
            registros_g126_lista.append(linha_g126)

            total_aprop += valor_aprop

            parcela += 1
            prox_data += relativedelta(months=1)

    return registros_g126_map, registros_g126_lista, total_aprop


def gerar_g130(df_utilizados, arquivos_sped,log_erros=None, retornar_mapa=False):
    """
    Gera os registros G130 com base nas notas utilizadas no G125 e nos arquivos SPED.
    """
    if log_erros is None:
        log_erros = []
    registros = []
    registros_map = {}
    c100_cache = {}
    for pos, (idx, linha) in enumerate(df_utilizados.iterrows()):
        if str(linha.get("tipo_mov", "")).strip().upper() != "IM":
            continue

        seq_g125 = linha.get("_g125_seq", pos)
        try:
            seq_g125 = int(seq_g125)
        except Exception:
            seq_g125 = pos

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

        cache_key = (mes, ano)
        if cache_key not in c100_cache:
            c100_cache[cache_key] = extrair_c100_dados(arquivos_filtrados)
        c100_dict = c100_cache[cache_key]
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

        ind_emit = str(dados.get("ind_emit", dados.get("emitente", "0")))
        cod_part = str(dados.get("cod_part", "")).strip()
        cod_mod = str(dados.get("cod_mod", "")).zfill(2)  # Ex: 55
        serie = str(dados.get("serie", "")).zfill(3)      # Ex: 001
        numero = str(dados.get("numero", "")).zfill(9)    # Ex: 000006703

        linha_g130 = (
            f"|G130|{ind_emit}|{cod_part}|{cod_mod}|{serie}|{numero}|{chave}|{data_formatada}||"
        )

        registros.append(linha_g130)
        registros_map.setdefault(seq_g125, []).append(linha_g130)

    print(f"[INFO] G130: {len(registros)} gerados a partir de {len(df_utilizados)} itens G125.")
    if retornar_mapa:
        return registros, registros_map
    return registros

def gerar_g140(df_utilizados, arquivos_sped, log_erros=None, retornar_mapa=False):
    """
    Gera os registros G140 com base nos itens utilizados no G125 e dados dos arquivos SPED.
    """
    registros = []
    registros_map = {}
    c170_cache = {}
    if log_erros is None:
        log_erros = []
    df_utilizados = df_utilizados.copy()
    for pos, (idx, linha) in enumerate(df_utilizados.iterrows()):
        if str(linha.get("tipo_mov", "")).strip().upper() != "IM":
            continue

        seq_g125 = linha.get("_g125_seq", pos)
        try:
            seq_g125 = int(seq_g125)
        except Exception:
            seq_g125 = pos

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

        cache_key = (mes, ano)
        if cache_key not in c170_cache:
            c170_cache[cache_key] = extrair_c170_dados(arquivos_filtrados)
        c170_dict = c170_cache[cache_key]
        if chave not in c170_dict:
            print(f"[AVISO] Linha {idx}: Chave NFe {chave} não encontrada nos registros C170.")
            registrar_erro("G140", str(linha.to_dict()), "Desconhecido", f"Chave NFe {chave} não encontrada no C170.", log_erros)
            continue

        cod_item_sped_original = normalizar_cod_item_sped(linha.get("cod_item_sped", linha.get("código item sped", "")))
        cod_item_sped_base = normalizar_cod_item_sped_sem_sufixo_ciap(cod_item_sped_original)
        if not cod_item_sped_original or not cod_item_sped_base:
            registrar_erro("G140", str(linha.to_dict()), "Desconhecido", "Código item SPED ausente ou inválido.", log_erros)
            continue
        icms_proprio = (linha.get("valor icms nota fiscal", ""))
        frete_raw = linha.get("valor do frete", 0)
        frete = "0" if pd.isna(frete_raw) else (frete_raw)
        difal_raw = linha.get("valor do difal", 0)
        difal = "0" if pd.isna(difal_raw) else (difal_raw)

        encontrou = False
        for c170 in c170_dict[chave]:
            codigo_item_c170 = normalizar_cod_item_sped_sem_sufixo_ciap(c170.get("codigo_item", ""))

            if codigo_item_c170 == cod_item_sped_base:
                numero_item = c170.get("numero_item", "").zfill(3)
                quantidade = str(c170.get('quantidade', 0))
                unidade = c170.get("unidade", "").strip().upper()
                if unidade in ["PE#", "PÇ"]:
                    unidade = "PEC"

                linha_g140 = (
                    f"|G140|{numero_item}|{cod_item_sped_original}|{quantidade}|{unidade}|{format_valor(icms_proprio)}|0|{format_valor(frete)}|{format_valor(difal)}|"
                )
                registros.append(linha_g140)
                registros_map.setdefault(seq_g125, []).append(linha_g140)
                encontrou = True
                break

        if not encontrou:
            print(f"[AVISO] Linha {idx}: Código item {cod_item_sped_original} (base {cod_item_sped_base}) não encontrado nos registros C170 da chave {chave}.")
            registrar_erro("G140", str(linha.to_dict()), "Desconhecido", f"Código item {cod_item_sped_original} (base {cod_item_sped_base}) não encontrado nos registros C170 da chave {chave}.", log_erros)

    print(f"[INFO] G140: {len(registros)} gerados a partir de {len(df_utilizados)} itens G125.")
    if retornar_mapa:
        return registros, registros_map
    return registros

def gerar_bloco_g_completo(
    registros_g110,
    registros_g125,
    registros_g130,
    registros_g140,
    registros_g126_map,
    registros_g130_map=None,
    registros_g140_map=None
):
    bloco = []

    bloco.append("|G001|0|")
    bloco.append(registros_g110)

    idx_g130 = 0
    idx_g140 = 0

    idx_item = 0

    for linha in registros_g125:

        bloco.append(linha)

        # Ignorar BA na contagem estrutural
        if "|BA|" in linha:
            continue

        # 🔵 Inserir G126 logo após o G125
        if idx_item in registros_g126_map:
            for g126 in registros_g126_map[idx_item]:
                bloco.append(g126)

        # 🔵 Inserir G130 (somente itens IM)
        partes_g125 = linha.split("|")
        tipo_mov_g125 = partes_g125[4].strip().upper() if len(partes_g125) > 4 else ""

        if tipo_mov_g125 == "IM" and registros_g130_map is not None:
            bloco.extend(registros_g130_map.get(idx_item, []))
        elif tipo_mov_g125 == "IM" and idx_g130 < len(registros_g130):
            bloco.append(registros_g130[idx_g130])
            idx_g130 += 1

        # 🔵 Inserir G140
        if tipo_mov_g125 == "IM" and registros_g140_map is not None:
            bloco.extend(registros_g140_map.get(idx_item, []))
        elif tipo_mov_g125 == "IM" and idx_g140 < len(registros_g140):
            bloco.append(registros_g140[idx_g140])
            idx_g140 += 1

        idx_item += 1

    bloco.append(f"|G990|{len(bloco) + 1}|")

    print("Total G125:", sum(1 for l in bloco if l.startswith("|G125|")))
    print("Total G126:", sum(1 for l in bloco if l.startswith("|G126|")))
    print("Total G130:", sum(1 for l in bloco if l.startswith("|G130|")))
    print("Total G140:", sum(1 for l in bloco if l.startswith("|G140|")))

    return bloco

def gerar_bloco_g_consolidado(
    g110_consolidado,
    registros_g125_nao_novos,
    registros_g125_novos,
    registros_g126_map,
    registros_g130,
    registros_g140,
    linhas_novos=None,
    registros_g130_map=None,
    registros_g140_map=None
):

    bloco = []

    bloco.append("|G001|0|")
    bloco.append(g110_consolidado)

    # ===============================
    # 1️⃣ G125 NÃO NOVOS
    # ===============================
    bloco.extend(registros_g125_nao_novos)

    # ===============================
    # 2️⃣ NOVOS COM ESTRUTURA
    # ===============================

    idx_g130 = 0
    idx_g140 = 0
    idx_item = 0

    for linha in registros_g125_novos:

        bloco.append(linha)

        # Ignorar BA na contagem estrutural
        if "|BA|" in linha:
            continue

        # 🔵 G126 correspondente
        if idx_item in registros_g126_map:
            for g126 in registros_g126_map[idx_item]:
                bloco.append(g126)

        # 🔵 G130 correspondente
        partes_g125 = linha.split("|")
        tipo_mov_g125 = partes_g125[4].strip().upper() if len(partes_g125) > 4 else ""

        if tipo_mov_g125 == "IM" and registros_g130_map is not None:
            bloco.extend(registros_g130_map.get(idx_item, []))
        elif tipo_mov_g125 == "IM" and idx_g130 < len(registros_g130):
            bloco.append(registros_g130[idx_g130])
            idx_g130 += 1

        # 🔵 G140 correspondente
        if tipo_mov_g125 == "IM" and registros_g140_map is not None:
            bloco.extend(registros_g140_map.get(idx_item, []))
        elif tipo_mov_g125 == "IM" and idx_g140 < len(registros_g140):
            bloco.append(registros_g140[idx_g140])
            idx_g140 += 1

        idx_item += 1

    # ===============================
    # 3️⃣ ENCERRAMENTO
    # ===============================

    bloco.append(f"|G990|{len(bloco) + 1}|")

    return bloco


def validar_bloco_g(bloco_g, arquivo_base):

    resultados = []

    g110 = None
    g125 = []
    g126 = []

    for linha in bloco_g:

        if linha.startswith("|G110|"):
            g110 = linha

        elif linha.startswith("|G125|") and "|BA|" not in linha:
            g125.append(linha)

        elif linha.startswith("|G126|"):
            g126.append(linha)

    if not g110:
        raise ValueError("G110 não encontrado no bloco.")

    partes_g110 = g110.split("|")


    campo2_g110 = partes_g110[2]  # Data inicial
    campo3_g110 = partes_g110[3]  # Data final
    campo4_g110 = parse_float(partes_g110[4])
    campo5_g110 = parse_float(partes_g110[5])
    campo6_g110 = parse_float(partes_g110[6])
    campo7_g110 = parse_float(partes_g110[7])
    campo8_g110 = parse_float(partes_g110[8])
    campo9_g110 = parse_float(partes_g110[9])
    campo10_g110 = parse_float(partes_g110[10])


    data_ini_0000 = None
    data_fim_0000 = None

    with open(arquivo_base, "r", encoding="ISO-8859-1") as f:
        for linha in f:
            if linha.startswith("|0000|"):
                partes_0000 = linha.strip().split("|")
                data_ini_0000 = partes_0000[4]
                data_fim_0000 = partes_0000[5]
                break

    if not data_ini_0000:
        raise ValueError("Registro 0000 não encontrado no SPED base.")

    # ===============================
    # REGRA 0 - Datas G110 x 0000
    # ===============================

    resultados.append({
        "Regra": "Campo 2 G110 = Campo 4 0000",
        "Calculado": campo2_g110,
        "Esperado": data_ini_0000,
        "Status": "OK" if campo2_g110 == data_ini_0000 else "ERRO"
    })

    resultados.append({
        "Regra": "Campo 3 G110 = Campo 5 0000",
        "Calculado": campo3_g110,
        "Esperado": data_fim_0000,
        "Status": "OK" if campo3_g110 == data_fim_0000 else "ERRO"
    })
    # ===============================
    # REGRA 1 - Soma parcelas G125
    # ===============================

    soma_parcelas = sum(
        parse_float(l.split("|")[10])
        for l in g125
    )

    resultados.append({
        "Regra": "Soma campo 10 G125 = campo 5 G110",
        "Calculado": soma_parcelas,
        "Esperado": campo5_g110,
        "Status": "OK" if round(soma_parcelas,2) == round(campo5_g110,2) else "ERRO"
    })

    # ===============================
    # REGRA 2 - Soma G126
    # ===============================

    soma_g126 = sum(
        parse_float(l.split("|")[9])
        for l in g126
    )

    resultados.append({
        "Regra": "Soma campo 9 G126 = campo 10 G110",
        "Calculado": soma_g126,
        "Esperado": campo10_g110,
        "Status": "OK" if round(soma_g126,2) == round(campo10_g110,2) else "ERRO"
    })

    # ===============================
    # REGRA 3 - Fator Apropriação
    # ===============================

    fator_calculado = round(campo6_g110 / campo7_g110, 4) if campo7_g110 != 0 else 0

    resultados.append({
        "Regra": "(campo 6 ÷ campo 7) = campo 8",
        "Calculado": fator_calculado,
        "Esperado": campo8_g110,
        "Status": "OK" if round(fator_calculado,4) == round(campo8_g110,4) else "ERRO"
    })

    return resultados

