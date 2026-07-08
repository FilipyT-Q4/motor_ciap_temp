import math
import re
from collections import Counter
from pathlib import Path
import sys
from PySide6.QtWidgets import QApplication
from gui.dialogs import CustomDialog


def eh_valor_vazio(valor):
    if valor is None:
        return True

    try:
        if isinstance(valor, float) and math.isnan(valor):
            return True
    except Exception:
        pass

    texto = str(valor).strip()
    return texto.lower() in {"", "nan", "none", "null", "<na>"}


def normalizar_cod_item_sped(valor, tamanho=18, preservar_letras=True):
    if eh_valor_vazio(valor):
        return ""

    texto = str(valor).strip()

    if re.fullmatch(r"\d+\.0+", texto):
        texto = texto.split(".", 1)[0]

    if preservar_letras and re.search(r"[A-Za-z]", texto):
        return texto

    if preservar_letras:
        digitos = re.sub(r"\D", "", texto)
        return digitos.zfill(tamanho) if digitos else ""

    digitos = re.sub(r"\D", "", texto)
    return digitos.zfill(tamanho) if digitos else ""


def normalizar_cod_item_sped_sem_sufixo_ciap(valor):
    cod_item = normalizar_cod_item_sped(valor)
    if not cod_item:
        return ""

    base = re.sub(r"[A-Za-z]+$", "", cod_item)
    if base != cod_item and re.search(r"\d", base):
        return normalizar_cod_item_sped(base)

    return cod_item


def deduplicar_preservando_ordem(lista):
    vistos = set()
    resultado = []
    for item in lista:
        if item in vistos:
            continue
        vistos.add(item)
        resultado.append(item)
    return resultado


def obter_registro_sped(linha):
    partes = str(linha).strip().split("|")
    return partes[1] if len(partes) > 1 and partes[1] else ""


def contar_registros_txt(linhas):
    contador = Counter()
    for linha in linhas:
        registro = obter_registro_sped(linha)
        if registro:
            contador[registro] += 1
    return contador


def gerar_registros_9900_finais(linhas_sem_bloco_9):
    contador = contar_registros_txt(linhas_sem_bloco_9)
    contador["9001"] = 1
    contador["9990"] = 1
    contador["9999"] = 1
    contador["9900"] = len(contador) + 1

    registros_9900 = ["|9001|0|"]
    registros_9900.extend(
        f"|9900|{registro}|{contador[registro]}|"
        for registro in sorted(contador)
    )

    total_9990 = len(registros_9900) + 1
    registros_9900.append(f"|9990|{total_9990}|")

    total_9999 = len(linhas_sem_bloco_9) + len(registros_9900) + 1
    registros_9900.append(f"|9999|{total_9999}|")
    return registros_9900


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

def get_arquivos_dir(dir, ext):
    dir = Path(dir)

    if not ext.startswith("."):
        ext = f".{ext}"

    return list(dir.glob(f"*{ext}"))

def abrir_popup_qt(title, message, dialog_type="success", confirm=False):
    app_qt = QApplication.instance()

    if app_qt is None:
        app_qt = QApplication(sys.argv)

    dialog = CustomDialog(
        title=title,
        message=message,
        dialog_type=dialog_type,
        confirm=confirm,
        parent=None
    )

    return dialog.exec()