from helpers import (
    deduplicar_preservando_ordem,
    gerar_registros_9900_finais,
    obter_registro_sped,
)


def _normalizar_lista(registros):
    return deduplicar_preservando_ordem(
        str(registro).strip()
        for registro in registros
        if str(registro).strip()
    )


def _remover_registros_antigos(linhas):
    resultado = []
    for linha in linhas:
        registro = obter_registro_sped(linha)

        if registro in {"0900", "0990", "9001", "9900", "9990", "9999"}:
            continue

        if registro.startswith("G"):
            continue

        resultado.append(linha)

    return resultado


def _indice_primeiro(linhas, registros):
    registros = set(registros)
    for idx, linha in enumerate(linhas):
        if obter_registro_sped(linha) in registros:
            return idx
    return None


def _indice_primeiro_fora_bloco_0(linhas):
    for idx, linha in enumerate(linhas):
        registro = obter_registro_sped(linha)
        if registro and not registro.startswith("0"):
            return idx
    return len(linhas)


def _inserir_apos_grupo(linhas, novos, grupo, fallback_antes=None):
    novos = [linha for linha in _normalizar_lista(novos) if linha not in set(linhas)]
    if not novos:
        return linhas

    grupo = set(grupo)
    indice = None
    for idx, linha in enumerate(linhas):
        if obter_registro_sped(linha) in grupo:
            indice = idx

    if indice is not None:
        return linhas[: indice + 1] + novos + linhas[indice + 1 :]

    if fallback_antes:
        indice = _indice_primeiro(linhas, fallback_antes)
        if indice is not None:
            return linhas[:indice] + novos + linhas[indice:]

    indice = _indice_primeiro_fora_bloco_0(linhas)
    return linhas[:indice] + novos + linhas[indice:]


def _recalcular_fechamento_bloco_0(linhas):
    indice_fim_bloco_0 = _indice_primeiro_fora_bloco_0(linhas)
    qtd_bloco_0 = sum(
        1
        for linha in linhas[:indice_fim_bloco_0]
        if obter_registro_sped(linha).startswith("0")
    ) + 2

    fechamentos = [f"|0900|{qtd_bloco_0}|", f"|0990|{qtd_bloco_0}|"]
    return linhas[:indice_fim_bloco_0] + fechamentos + linhas[indice_fim_bloco_0:]


def _recalcular_fechamento_bloco_g(bloco_g):
    bloco = [
        linha
        for linha in _normalizar_lista(bloco_g)
        if obter_registro_sped(linha) != "G990"
    ]

    if not bloco:
        return []

    bloco.append(f"|G990|{len(bloco) + 1}|")
    return bloco


def _inserir_bloco_g(linhas, bloco_g):
    bloco_g = _recalcular_fechamento_bloco_g(bloco_g)
    if not bloco_g:
        return linhas

    for idx, linha in enumerate(linhas):
        if obter_registro_sped(linha) == "E990":
            return linhas[: idx + 1] + bloco_g + linhas[idx + 1 :]

    for idx, linha in enumerate(linhas):
        registro = obter_registro_sped(linha)
        if registro and registro[0] in {"H", "K", "1"}:
            return linhas[:idx] + bloco_g + linhas[idx:]

    return linhas + bloco_g


def gerar_txt_final_com_insercao(
    nome_arquivo_txt,
    arquivo_sped_original,
    registros_0150,
    registros_0190,
    registros_0200,
    registros_0300_0305,
    registros_0500,
    registros_0600,
    bloco_g,
    registros_9900
):
    """
    Gera o TXT final recalculando fechamentos e contadores a partir do arquivo real.
    O parametro registros_9900 permanece por compatibilidade, mas nao e usado.
    """

    with open(arquivo_sped_original, "r", encoding="ISO-8859-1") as f:
        linhas = [linha.rstrip("\r\n") for linha in f if linha.strip()]

    linhas = _remover_registros_antigos(linhas)

    linhas = _inserir_apos_grupo(
        linhas,
        registros_0150,
        grupo={"0100", "0150", "0175"},
        fallback_antes={"0190", "0200", "0300", "0400", "0450", "0460", "0500", "0600"},
    )

    linhas = _inserir_apos_grupo(
        linhas,
        registros_0190,
        grupo={"0190"},
        fallback_antes={"0200", "0300", "0400", "0450", "0460", "0500", "0600"},
    )

    linhas = _inserir_apos_grupo(
        linhas,
        registros_0200,
        grupo={"0200", "0205", "0206", "0210", "0220", "0221"},
        fallback_antes={"0300", "0400", "0450", "0460", "0500", "0600"},
    )

    linhas = _inserir_apos_grupo(
        linhas,
        registros_0300_0305,
        grupo={"0300", "0305"},
        fallback_antes={"0400", "0450", "0460", "0500", "0600"},
    )

    linhas = _inserir_apos_grupo(
        linhas,
        registros_0500 + registros_0600,
        grupo={"0400", "0450", "0460", "0500", "0600"},
        fallback_antes=None,
    )

    linhas = _recalcular_fechamento_bloco_0(linhas)
    linhas = _inserir_bloco_g(linhas, bloco_g)
    linhas.extend(gerar_registros_9900_finais(linhas))

    with open(nome_arquivo_txt, "w", encoding="ISO-8859-1") as f_out:
        for linha in linhas:
            f_out.write(linha + "\n")

    print(f"[OK] Arquivo SPED final gerado com sucesso: {nome_arquivo_txt}")
