from parser.sped_parser import selecionar_pasta_speds
from parser.carrega_excel import carregar_planilhas_auxiliares
import os
from gerador.bloco_g import gerar_g110, gerar_g125, gerar_g126, gerar_g130, gerar_g140, gerar_bloco_g_completo
from gerador.outros_blocos import gerar_0200, gerar_0300_0305, gerar_0190, gerar_0500,gerar_0600, gerar_9900, gerar_0150_completa
from saida.valida_excel import gerar_excel_validacao
from saida.txt_entrega import gerar_txt_final_com_insercao
def main():
    print("Automação CIAP - Iniciando...\n")

    # Etapa 1: Seleciona pasta com SPEDs, carrega dicionários dos blocos auxiliares
    pasta_speds, arquivos_sped = selecionar_pasta_speds()

    # Etapa 2: Seleciona manualmente os arquivos auxiliares
    planilhas = carregar_planilhas_auxiliares()
    
    df_ciap = planilhas["ciap"]
    df_fator = planilhas["fator"]
    df_0190 = planilhas["reg_0190"]
    # Etapa 3: Passar para os módulos de geração de blocos (Bloco G etc.)
    registros_g125, linhas_utilizadas = gerar_g125(df_ciap, mes=7, ano=2025)
    registros_g126, total_aprop = gerar_g126(df_fator, df_ciap, mes=7, ano=2025)
    linha_g110 = gerar_g110(registros_g125, df_fator, df_ciap, mes=7, ano=2025, outros_creditos=total_aprop)
    registros_g130 = gerar_g130(linhas_utilizadas, arquivos_sped)
    registros_g140 = gerar_g140(linhas_utilizadas,arquivos_sped)
    bloco_g = gerar_bloco_g_completo(
    registros_g110=linha_g110,
    registros_g125=registros_g125,
    registros_g130=registros_g130,
    registros_g140=registros_g140,
    registros_g126=registros_g126
)
    for linha in bloco_g:
        print(linha)
    registros_0200 = gerar_0200(linhas_utilizadas, arquivos_sped)
    #for linha in registros_0200:
        #print(linha)
    registros_0300_0305 = gerar_0300_0305(linhas_utilizadas, df_ciap)
    #for linha in registros_0300_0305:
        #print(linha)
    registros_0150 = gerar_0150_completa(registros_g130, arquivos_sped)
    for linha in registros_0150:
        print(linha)
    registros_0190 = gerar_0190(df_0190, registros_g140)
    #for linha in registros_0190:
        #print(linha)
    registros_0500 = gerar_0500(df_ciap, arquivos_sped, registros_g126, mes_atual=7, ano_atual=2025)
    #for linha in registros_0500:
        #print(linha)
    registros_0600 = gerar_0600(df_ciap, arquivos_sped, registros_g126, mes_atual=7, ano_atual=2025)
    #for linha in registros_0600:
        #print(linha)
    registros_9900 =gerar_9900(bloco_g,registros_0200,registros_0300_0305,registros_0150,registros_0190,registros_0500,registros_0600,arquivos_sped,mes=7,ano=2025)

    registros_dict = {
    "Bloco_G": bloco_g,
    "0150": registros_0150,
    "0190": registros_0190,
    "0500": registros_0500,
    "0600": registros_0600,
    "0300_0305": registros_0300_0305,
    "0200": registros_0200,
    "9900": registros_9900,
}

    gerar_excel_validacao("saida_validacao.xlsx",registros_dict)
    
if __name__ == "__main__":
    main()