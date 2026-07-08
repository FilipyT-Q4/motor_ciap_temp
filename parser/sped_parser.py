import os
import sys
import tkinter as tk
from tkinter import filedialog
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
import re
from helpers import normalizar_cod_item_sped, deduplicar_preservando_ordem

def selecionar_pasta_speds():
    root = tk.Tk()
    root.withdraw()
    pasta_speds = filedialog.askdirectory(title="Selecione a pasta onde estão os arquivos SPED")

    if not pasta_speds:
        print("Nenhuma pasta selecionada.")
        exit()

    arquivos = [os.path.join(pasta_speds, f) for f in os.listdir(pasta_speds) if f.endswith(".txt")]

    if not arquivos:
        print("Nenhum arquivo .txt encontrado na pasta selecionada.")
        exit()

    print(f"{len(arquivos)} arquivos SPED encontrados.")
    return pasta_speds, arquivos

def selecionar_arquivo_base_sped(pasta_speds):
    """
    Permite o usuário selecionar um dos arquivos .txt da pasta SPED como base.
    Extrai mês e ano de apuração a partir do conteúdo do arquivo escolhido.
    """

    # 1. Listar os arquivos .txt da pasta
    arquivos = [f for f in os.listdir(pasta_speds) if f.endswith(".txt")]
    if not arquivos:
        print("[ERRO] Nenhum arquivo .txt encontrado na pasta SPED selecionada.")
        return None, None, None

    # 2. Janela para o usuário escolher qual arquivo SPED usar como base
    root = tk.Tk()
    root.withdraw()
    arquivo_escolhido = filedialog.askopenfilename(
        title="Selecione o arquivo SPED base (do mês atual)",
        initialdir=pasta_speds,
        filetypes=[("Arquivos SPED", "*.txt")]
    )

    if not arquivo_escolhido:
        print("[ERRO] Nenhum arquivo selecionado.")
        return None, None, None

    # 3. Tentar extrair mês e ano de apuração do conteúdo do SPED
    try:
        with open(arquivo_escolhido, "r", encoding="ISO-8859-1") as f:
            for linha in f:
                if linha.startswith("|0000|"):
                    partes = linha.strip().split("|")
                    if len(partes) >= 7:
                        data_ini = partes[4].strip()
                        match = re.match(r"(\d{2})(\d{2})(\d{4})", data_ini)
                        if match:
                            dia, mes, ano = match.groups()
                            print(f"[✓] Mês e ano extraídos do arquivo base: {mes}/{ano}")
                            return arquivo_escolhido, int(mes), int(ano)
                    break  # encontramos o 0000, não precisa continuar
    except Exception as e:
        print(f"[ERRO] Falha ao ler o arquivo base: {e}")
        return None, None, None

    print("[ERRO] Registro |0000| com data não encontrado no arquivo base.")
    return None, None, None

import os
import re
import sys

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox


def selecionar_arquivo_base_sped_individual():
    """
    Permite o usuário selecionar um arquivo .txt SPED como base.

    Extrai mês e ano de apuração a partir do conteúdo do arquivo escolhido.

    Retorna:
        (localizacao_do_arquivo, mes, ano)
    """

    app = QApplication.instance()

    if app is None:
        app = QApplication(sys.argv)

    settings = QSettings("Quantum4", "MotorCIAP")

    ultimo_diretorio = settings.value("arquivos/ultimo_diretorio", "")

    if not ultimo_diretorio or not os.path.isdir(ultimo_diretorio):
        ultimo_diretorio = os.path.expanduser("~/Documents")

    arquivo_escolhido, _ = QFileDialog.getOpenFileName(
        None,
        "Selecione o arquivo SPED base (do mês atual)",
        ultimo_diretorio,
        "Arquivos SPED (*.txt)"
    )

    if not arquivo_escolhido:
        print("[ERRO] Nenhum arquivo selecionado.")
        return None, None, None

    settings.setValue(
        "arquivos/ultimo_diretorio",
        os.path.dirname(arquivo_escolhido)
    )

    try:
        with open(arquivo_escolhido, "r", encoding="ISO-8859-1") as f:
            for linha in f:
                if linha.startswith("|0000|"):
                    partes = linha.strip().split("|")

                    if len(partes) >= 7:
                        data_ini = partes[4].strip()
                        match = re.match(r"(\d{2})(\d{2})(\d{4})", data_ini)

                        if match:
                            _dia, mes, ano = match.groups()

                            print(
                                f"[✓] Mês e ano extraídos do arquivo base: "
                                f"{mes}/{ano}"
                            )

                            return arquivo_escolhido, int(mes), int(ano)

                    break

    except Exception as e:
        print(f"[ERRO] Falha ao ler o arquivo base: {e}")

        QMessageBox.critical(
            None,
            "Erro",
            f"Falha ao ler o arquivo SPED base:\n{e}"
        )

        return None, None, None

    print("[ERRO] Registro |0000| com data não encontrado no arquivo base.")

    QMessageBox.critical(
        None,
        "Erro",
        "Registro |0000| com data não encontrado no arquivo base."
    )

    return None, None, None

def extrair_c100_dados(arquivos_sped):
    """
    Extrai dados do registro C100 dos arquivos SPED fornecidos.
    Retorna um dicionário com chave da NFe como chave e os dados relevantes como valor.
    """
    c100_dict = {}

    for caminho in arquivos_sped:
        try:
            with open(caminho, 'r', encoding='latin1') as f:
                for linha in f:
                    if not linha.startswith("|C100|"):
                        continue

                    partes = linha.strip().split("|")

                    if len(partes) < 12:
                        continue  # Linha incompleta

                    try:
                        situacao = partes[1].strip()
                        emitente = partes[2].strip()
                        cod_part = partes[4].strip()
                        cod_mod = partes[5].strip()
                        serie = partes[7].strip()
                        numero = partes[8].strip()
                        chave = re.sub(r"\D", "", partes[9].strip())
                        data_emissao = partes[10].strip()
                    except Exception as e:
                        print(f"[ERRO] Parsing da linha C100 falhou: {e}")
                        continue

                    # Validação mínima da chave NFe
                    if len(chave) == 44 and chave.isdigit():
                        c100_dict[chave] = {
                            "situacao": situacao,
                            "emitente": emitente,
                            "cod_part": cod_part,
                            "cod_mod": cod_mod,
                            "serie": serie,
                            "numero": numero,
                            "data_emissao": data_emissao,
                            "arquivo_origem": os.path.basename(caminho)
                        }
                    else:
                        print(f"[AVISO] Chave NFe inválida: {chave} (arquivo: {caminho})")

        except Exception as e:
            print(f"[ERRO] Falha ao abrir {caminho}: {e}")

    print(f"[INFO] Total de registros C100 extraídos: {len(c100_dict)}")
    return c100_dict

def extrair_c170_dados(arquivos_sped):
    """
    Extrai registros C170 dos arquivos SPED e os organiza por chave da NFe.
    Retorna: {chave_nfe: [lista de dicts com campos relevantes]}
    """
    c170_dict = {}
    for arquivo in arquivos_sped:
        with open(arquivo, "r", encoding="latin1") as f:
            linhas = f.readlines()

        chave_atual = None
        for linha in linhas:
            if linha.startswith("|C100|"):
                campos = linha.strip().split("|")
                chave_atual = re.sub(r"\D", "", campos[9].strip())  # campo da chave NFe
            if linha.startswith("|C170|"):
                campos = linha.strip().split("|")
                try:
                    numero_item = campos[2].zfill(3)
                    codigo_item = normalizar_cod_item_sped(campos[3])
                    if not codigo_item:
                        continue
                    quantidade = str(campos[5])
                    unidade = campos[6].strip()

                    registro = {
                        "numero_item": numero_item,
                        "codigo_item": codigo_item,
                        "quantidade": quantidade,
                        "unidade": unidade,
                    }

                    c170_dict.setdefault(chave_atual, []).append(registro)
                except Exception as e:
                    print(f"[ERRO] Ignorando linha C170 inválida: {e}")
    print(f"[INFO] Total de chaves extraídas do C170: {len(c170_dict)}")
    return c170_dict

def extrair_0200_dados(arquivos_sped):
    """
    Extrai os registros 0200 dos arquivos SPED e retorna um dicionário estruturado por COD_ITEM.
    """
    registros_0200 = {}
    for caminho in arquivos_sped:
        try:
            with open(caminho, 'r', encoding='latin1') as linhas:

                for linha in linhas:
                    if not linha.startswith("|0200|"):
                        continue

                    partes = linha.strip().split("|")
                # Verifica se tem campos suficientes (13 esperados)
                    if len(partes) < 14:
                        print(f"[AVISO] Registro 0200 incompleto em {caminho}: {linha}")
                        continue

                    cod_item_raw = partes[2].strip()
                    cod_item = normalizar_cod_item_sped(cod_item_raw)
                    if not cod_item:
                        continue

                    registros_0200[cod_item] = {
                        "descricao_item": partes[3].strip(),
                        "codigo_barra": partes[4].strip(),
                        "unidade_inventario": partes[6].strip(),
                        "cod_ncm": partes[8].strip(),
                        "ex_ipi": partes[9].strip(),
                        "cod_gen": partes[10].strip(),
                        "cod_lst": partes[11].strip(),
                        "aliq_icms": partes[12].strip(),
                        "cest": partes[13].strip()
                    }
        except Exception as e:
            print(f"[ERRO] Falha ao abrir {caminho}: {e}")

    print(f"[INFO] Total de registros 0200 extraídos: {len(registros_0200)}")
    return registros_0200
def extrair_0150_dados(arquivos_sped):
    """
    Extrai os dados dos registros 0150 dos arquivos sped e retorna um dicionario com as informações pertinentes estruturado por codigo participante
    """
    registros_0150 = {}
    for arquivo in arquivos_sped:
        try:
            with open(arquivo, 'r', encoding='latin1') as f:
                for linha in f:
                    if linha.startswith("|0150|"):
                        partes = linha.strip().split("|")

                        # Segurança para evitar erro de índice
                        if len(partes) < 14:
                            continue

                        cod_part = partes[2].strip()
                        registros_0150[cod_part] = {
                            "nome": partes[3].strip(),
                            "cod_pais": partes[4].strip(),
                            "cnpj": partes[5].strip(),
                            "cpf": partes[6].strip(),
                            "ie": partes[7].strip(),
                            "cod_mun": partes[8].strip(),
                            "suframa": partes[9].strip(),
                            "endereco": partes[10].strip(),
                            "numero": partes[11].strip(),
                            "complemento": partes[12].strip(),
                            "bairro": partes[13].strip()
                        }

        except Exception as e:
            print(f"[ERRO] Falha ao ler o arquivo {arquivo}: {e}")

    print(f"[INFO] Total de participantes extraídos do 0150: {len(registros_0150)}")
    return registros_0150

def extrair_0500_dados(arquivos_sped):
    """
    Extrai os registros 0500 dos arquivos SPED informados e organiza todos os registros encontrados,
    permitindo códigos de conta repetidos, mas removendo duplicatas exatas.

    Parâmetros:
        arquivos_sped: Lista de caminhos para os arquivos SPED.

    Retorna:
        Lista de linhas completas do registro 0500 (sem duplicatas idênticas).
    """
    registros_0500 = []
    padrao_0500 = re.compile(
        r"\|0500\|(\d{8})\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|"
    )

    for arquivo in arquivos_sped:
        try:
            with open(arquivo, "r", encoding="latin1") as f:
                for linha in f:
                    if linha.startswith("|0500|"):
                        match = padrao_0500.match(linha.strip())
                        if match:
                            # monta a linha completa padronizada
                            linha_formatada = "|0500|" + "|".join(match.groups()) + "|"
                            registros_0500.append(linha_formatada)
        except Exception as e:
            print(f"[ERRO] Falha ao ler {arquivo}: {e}")

    registros_0500 = deduplicar_preservando_ordem(registros_0500)
    print(f"[INFO] Total de registros 0500 extraídos (únicos): {len(registros_0500)}")
    return registros_0500


def extrair_0600_dados(arquivos_sped):
    """
    Extrai os registros 0600 dos arquivos SPED informados e organiza por código do centro de custo.

    Parâmetros:
        arquivos_sped: Lista de caminhos para os arquivos SPED.

    Retorna:
        Lista com os registros 0600 únicos formatados.
    """
    registros_0600 = []
    padrao_0600 = re.compile(r"\|0600\|(\d{8})\|([^|]*)\|([^|]*)\|")

    for arquivo in arquivos_sped:
        try:
            with open(arquivo, "r", encoding="latin1") as f:
                for linha in f:
                    if linha.startswith("|0600|"):
                        match = padrao_0600.match(linha.strip())
                        if match:
                            linha_formatada = "|0600|" + "|".join(match.groups()) + "|"
                            registros_0600.append(linha_formatada)


        except Exception as e:
            print(f"[ERRO] Falha ao ler {arquivo}: {e}")
    
    registros_0600 = deduplicar_preservando_ordem(registros_0600)
    print(f"[INFO] Total de registros 0600 extraídos: {len(registros_0600)}")
    return registros_0600



def filtrar_arquivos_relevantes(arquivos_sped, lista_meses_ano):
    arquivos_filtrados = []

    for caminho in arquivos_sped:
        nome_arquivo = os.path.basename(caminho).lower()

        for mes, ano in lista_meses_ano:
            # Novos padrões baseados em "SPED_YYYY_MM"
            padrao1 = f"{ano}_{mes:02d}"     # Ex: '2025_07'
            padrao2 = f"{ano}{mes:02d}"      # Ex: '202507'
            padrao3 = f"{mes:02d}_{ano}"     # Ex: '07_2025'
            padrao4 = f"{mes:02d}{ano}"      # Ex: '072025'

            if padrao1 in nome_arquivo or padrao2 in nome_arquivo or padrao3 in nome_arquivo or padrao4 in nome_arquivo:
                arquivos_filtrados.append(caminho)
                break  # já achou um match
    print(f"[DEBUG] Arquivos SPED filtrados ({len(arquivos_filtrados)}):")
    for f in arquivos_filtrados:
        print("  -", os.path.basename(f))
    return arquivos_filtrados


