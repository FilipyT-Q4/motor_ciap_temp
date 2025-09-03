from datetime import datetime, timedelta
import math
import pandas as pd
import unicodedata

def format_valor(valor):
    """
    Converte valores mal formatados como '248,578,14', '5.178.71', etc.
    para float e retorna como string no padrão brasileiro: 248.578,14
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

    inteiro, decimal = f"{valor_float:.2f}".split('.')
    inteiro_formatado = "{:,}".format(int(inteiro)).replace(",", ".")
    return f"{inteiro_formatado},{decimal}"

def parse_float(valor):
    """Converte string com ponto e vírgula para float de forma segura."""
    if pd.isna(valor):
        return 0.0
    return float(str(valor).replace('.', '').replace(',', '.').strip())

def gerar_g001():
    return "|G001|0|"

from datetime import datetime, timedelta
import pandas as pd
import unicodedata

def gerar_g110(registros_g125, df_fator, df_ciap, mes, ano):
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

    # === Outros créditos ===
    outros_creditos = 0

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
    data_mov = f"01{mes:02d}{ano}"

    # Filtra apenas os itens ativados
    ativados = df_ciap[df_ciap["item ativado"].str.lower() == "sim"]

    for _, row in ativados.iterrows():
        cod_item = str(row["código item sped"]).zfill(18)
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

        # Se SI, gerar linha BA
        if tipo_mov == "SI":
            linha_ba = (
                f"|G125|{cod_item}|{data_mov}|BA|0|0|0|0,0|000|0|"
            )
            registros.append(linha_ba)

    return registros
