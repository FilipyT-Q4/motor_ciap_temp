from parser.sped_parser import selecionar_pasta_speds, extrair_c100_dados, filtrar_arquivos_relevantes
from parser.carrega_excel import carregar_planilhas_auxiliares
import os
from gerador.bloco_g import gerar_g110, gerar_g125, gerar_g126, gerar_g130

def main():
    print("Automação CIAP - Iniciando...\n")

    # Etapa 1: Seleciona pasta com SPEDs, carrega dicionários dos blocos auxiliares
    pasta_speds, arquivos_sped = selecionar_pasta_speds()

    # Etapa 2: Seleciona manualmente os arquivos auxiliares
    planilhas = carregar_planilhas_auxiliares()
    
    df_ciap = planilhas["ciap"]
    df_fator = planilhas["fator"]
    # Etapa 3: Passar para os módulos de geração de blocos (Bloco G etc.)
    registros_g125, linhas_utilizadas = gerar_g125(df_ciap, mes=7, ano=2025)
    for linha in registros_g125:
        print(linha)
    registros_g126, total_aprop = gerar_g126(df_fator, df_ciap, mes=7, ano=2025)
    for linha in registros_g126:
        print(linha)
    linha_g110 = gerar_g110(registros_g125, df_fator, df_ciap, mes=7, ano=2025, outros_creditos=total_aprop)
    print(linha_g110)
    registros_g130 = gerar_g130(linhas_utilizadas, arquivos_sped)
    for linha in registros_g130:
        print(linha)
if __name__ == "__main__":
    main()