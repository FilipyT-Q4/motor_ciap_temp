from parser.sped_parser import processa_speds
from parser.carrega_excel import carregar_planilhas_auxiliares
import os

def main():
    print("Iniciando automação CIAP...")

    # Etapa 1: Seleção da pasta com SPEDs
    pasta_speds, arquivos_sped = processa_speds()

    # Etapa 2: Seleciona pasta pai (onde estão as planilhas) — assume que planilhas estão no mesmo nível da pasta SPED
    pasta_base = os.path.dirname(pasta_speds)
    planilhas = carregar_planilhas_auxiliares(pasta_base)

    # Etapa 3: Chamada aos módulos geradores (ex: gerar_bloco_g)
    # ...

if __name__ == "__main__":
    main()