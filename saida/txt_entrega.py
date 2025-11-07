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
    Gera o arquivo .txt final mesclando o SPED original com os blocos gerados,
    inserindo cada um no ponto apropriado da estrutura.
    """

    with open(arquivo_sped_original, "r", encoding="ISO-8859-1") as f:
        linhas_originais = f.readlines()
    linhas_originais = [
    linha for linha in linhas_originais
    if not linha.startswith("|9900|")
    and not linha.startswith("|9990|")
    and not linha.startswith("|9999|")
    and not linha.startswith("|9001|")
]
    nova_estrutura = []
    i = 0
    while i < len(linhas_originais):
        linha = linhas_originais[i].strip()
        nova_estrutura.append(linha)

        # Inserir após último 0175
        if linha.startswith("|0175|"):
            while i + 1 < len(linhas_originais) and linhas_originais[i + 1].startswith("|0150|"):
                i += 1
                nova_estrutura.append(linhas_originais[i].strip())
            nova_estrutura.extend(registros_0150)
        if linha.startswith("|0190|"):
            while i + 1 < len(linhas_originais) and linhas_originais[i + 1].startswith("|0190|"):
                i += 1
                nova_estrutura.append(linhas_originais[i].strip())
            nova_estrutura.extend(registros_0190)
        # Inserir após último 0221
        elif linha.startswith("|0221|"):
            while i + 1 < len(linhas_originais) and linhas_originais[i + 1].startswith("|0221|"):
                i += 1
                nova_estrutura.append(linhas_originais[i].strip())
                nova_estrutura.extend(registros_0200)
                nova_estrutura.extend(registros_0300_0305)

        #inserir 0500 e 0600
        elif linha.startswith("|0460|"):
            while i + 1 < len(linhas_originais) and linhas_originais[i + 1].startswith("|0460|"):
                i += 1
                nova_estrutura.append(linhas_originais[i].strip())
            nova_estrutura.extend(registros_0500)
            nova_estrutura.extend(registros_0600)
            
        # Inserir bloco G após E990
        elif linha.startswith("|E990|"):
            nova_estrutura.extend(bloco_g)

        # Inserir novo 9900 após 1990
        elif linha.startswith("|1990|"):
            nova_estrutura.extend(registros_9900)
            total_linhas_txt = len(nova_estrutura) + len(registros_9900) + 1  # +1 pelo próprio 9999
            nova_estrutura.append(f"|9999|{total_linhas_txt}|")
        i += 1

    # Por fim, salvar o novo arquivo
    with open(nome_arquivo_txt, "w", encoding="ISO-8859-1") as f_out:
        for linha in nova_estrutura:
            f_out.write(linha + "\n")

    print(f"[✓] Arquivo SPED final gerado com sucesso: {nome_arquivo_txt}")