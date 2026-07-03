from parser.sped_parser import selecionar_pasta_speds, selecionar_arquivo_base_sped
from parser.carrega_excel import carregar_planilhas_auxiliares
from gerador.bloco_g import gerar_g110, gerar_g125, gerar_g126, gerar_g130, gerar_g140, gerar_bloco_g_completo
from gerador.outros_blocos import gerar_0200, gerar_0300_0305, gerar_0190, gerar_0500,gerar_0600, gerar_9900, gerar_0150_completa
from saida.valida_excel import gerar_excel_validacao
from saida.txt_entrega import gerar_txt_final_com_insercao
from helpers import anexar_origem_registros

def main():
    print("Automação CIAP - Iniciando...\n")

    # Etapa 1: Seleciona pasta com SPEDs, carrega dicionários dos blocos auxiliares
    pasta_speds, arquivos_sped = selecionar_pasta_speds()
    arquivo_base, mes, ano = selecionar_arquivo_base_sped(pasta_speds)
    if not arquivo_base or not mes or not ano:
        print("[ERRO] Não foi possível continuar sem selecionar corretamente o arquivo base.")
        return
    # Etapa 2: Seleciona manualmente os arquivos auxiliares
    planilhas = carregar_planilhas_auxiliares()
    
    df_ciap = planilhas["ciap"]
    df_fator = planilhas["fator"]
    df_0190 = planilhas["reg_0190"]
    # Etapa 3: Passar para os módulos de geração de blocos (Bloco G etc.)
    registros_g125, linhas_utilizadas = gerar_g125(df_ciap, mes=mes, ano=ano)
    registros_g126_map, registros_g126_lista, total_aprop = gerar_g126(df_fator, df_ciap, linhas_utilizadas, mes=mes, ano=ano)
    linha_g110 = gerar_g110(registros_g125, df_fator, df_ciap, linhas_utilizadas, mes=mes, ano=ano, outros_creditos=total_aprop)
    registros_g130, registros_g130_map = gerar_g130(linhas_utilizadas, arquivos_sped, retornar_mapa=True)
    registros_g140, registros_g140_map = gerar_g140(linhas_utilizadas, arquivos_sped, retornar_mapa=True)
    bloco_g = gerar_bloco_g_completo(
    registros_g110=linha_g110,
    registros_g125=registros_g125,
    registros_g130=registros_g130,
    registros_g140=registros_g140,
    registros_g126_map=registros_g126_map,
    registros_g130_map=registros_g130_map,
    registros_g140_map=registros_g140_map
)
    #for linha in bloco_g:
        #print(linha)
    registros_0200, origem_0200 = gerar_0200(linhas_utilizadas, arquivos_sped)
    registros_0200_fmt = anexar_origem_registros(registros_0200,origem_0200)
    #for linha in registros_0200:
        #print(linha)
    registros_0300_0305, origem_0300, origem_0305 = gerar_0300_0305(linhas_utilizadas, df_ciap)

    origem_0300_iter = iter(origem_0300)
    origem_0305_iter = iter(origem_0305)
    registros_0300_0305_fmt = []

    for registro in registros_0300_0305:
        if registro.startswith("|0300|"):
            origem = next(origem_0300_iter, {})
        elif registro.startswith("|0305|"):
            origem = next(origem_0305_iter, {})
        else:
            origem = {}

        registros_0300_0305_fmt.append([
            registro,
            origem.get("linha", ""),
            origem.get("detalhe", "")
        ])

    #for linha in registros_0300_0305:
        #print(linha)
    registros_0150, origem_0150 = gerar_0150_completa(registros_g130, arquivos_sped)
    registros_0150_fmt = anexar_origem_registros(registros_0150, origem_0150)
    # for linha in registros_0150:
        #print(linha)
    registros_0190 = gerar_0190(df_0190, registros_g140,arquivo_base)
    #for linha in registros_0190:
        #print(linha)
    registros_0500, origem_0500 = gerar_0500(df_ciap, arquivos_sped, registros_g126_lista, mes_atual=mes, ano_atual=ano)
    registros_0500_fmt = anexar_origem_registros(registros_0500,origem_0500)
    #for linha in registros_0500:
        #print(linha)
    registros_0600, origem_0600 = gerar_0600(df_ciap, arquivos_sped, registros_g126_lista, mes_atual=mes, ano_atual=ano)
    registros_0600_fmt = anexar_origem_registros(registros_0600, origem_0600)
    #for linha in registros_0600:
        #print(linha)
    registros_9900 =gerar_9900(bloco_g,registros_0200,registros_0300_0305,registros_0150,registros_0190,registros_0500,registros_0600,arquivos_sped,mes=mes,ano=ano)

    registros_dict = {
    "Bloco_G": bloco_g,
    "0200": registros_0200_fmt,
    "0300_0305": registros_0300_0305_fmt,
    "0150": registros_0150_fmt,
    "0190": registros_0190,
    "0500": registros_0500_fmt,
    "0600": registros_0600_fmt,
    "9900": registros_9900,
}
    
    gerar_excel_validacao("saida_validacao.xlsx",registros_dict)
    gerar_txt_final_com_insercao(nome_arquivo_txt= f'SPED_{ano}_{mes}_P&K_ARAXA_BLOCO_G', arquivo_sped_original= arquivo_base, registros_0150=registros_0150,
    registros_0190=registros_0190,
    registros_0200=registros_0200,
    registros_0300_0305=registros_0300_0305,
    registros_0500=registros_0500,
    registros_0600=registros_0600,
    bloco_g=bloco_g,
    registros_9900=registros_9900
)
if __name__ == "__main__":
    main()
