
def registrar_erro(origem, linha, arquivo, motivo, log_destino=None):
    if log_destino is None:
        raise ValueError("log_destino não fornecido à função registrar_erro().")
    log_destino.append({
        "Origem": origem,
        "Linha": linha,
        "Arquivo SPED": arquivo,
        "Motivo": motivo
    })

def registrar_origem(registro, fonte, id_ref, observacoes="", log_destino=None):
    if log_destino is None:
        raise ValueError("log_destino não fornecido à função registrar_origem().")
    
    log_destino.append({
        "registro": registro,
        "origem": fonte,
        "linha": id_ref,
        "detalhe": observacoes
    })

def anexar_origem_registros(registros, origem_list):
    """
    Recebe uma lista de registros e uma lista de dicionários de origem, e retorna uma lista
    de listas no formato: [registro, origem (detalhes)].
    """
    registros_formatados = []

    for reg, origem in zip(registros, origem_list):
        detalhe = origem.get("detalhe", "")
        indice = origem.get("linha", "")
        registros_formatados.append([reg, indice, detalhe])

    return registros_formatados