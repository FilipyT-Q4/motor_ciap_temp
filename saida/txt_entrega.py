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
    inserindo cada um no ponto estrutural correto, independente da existência
    de registros opcionais.
    """

    with open(arquivo_sped_original, "r", encoding="ISO-8859-1") as f:
        linhas_originais = f.readlines()

    # Remove blocos de fechamento antigos
    linhas_originais = [
        linha.strip()
        for linha in linhas_originais
        if not linha.startswith(("|9900|", "|9990|", "|9999|", "|9001|"))
    ]

    nova_estrutura = []

    inseriu_0150 = False
    inseriu_0190 = False
    inseriu_0200 = False
    inseriu_0500 = False
    inseriu_bloco_g = False
    inseriu_9900 = False

    i = 0
    while i < len(linhas_originais):

        linha = linhas_originais[i]
        nova_estrutura.append(linha)

        # ===============================
        # 🔵 INSERIR 0150 (Bloco 0 - participantes)
        # ===============================
        if (
            linha.startswith("|0100|")
            and not inseriu_0150
        ):
            while (
                i + 1 < len(linhas_originais)
                and linhas_originais[i + 1].startswith(("|0100|", "|0150|", "|0175|"))
            ):
                i += 1
                nova_estrutura.append(linhas_originais[i])

            nova_estrutura.extend(registros_0150)
            inseriu_0150 = True

        # ===============================
        # 🔵 INSERIR 0190
        # ===============================
        elif (
            linha.startswith("|0190|")
            and not inseriu_0190
        ):
            while (
                i + 1 < len(linhas_originais)
                and linhas_originais[i + 1].startswith("|0190|")
            ):
                i += 1
                nova_estrutura.append(linhas_originais[i])

            nova_estrutura.extend(registros_0190)
            inseriu_0190 = True

        # ===============================
        # 🔵 INSERIR 0200 + 0300 + 0305
        # ===============================
        elif (
            linha.startswith("|0221|")
            and not inseriu_0200
        ):
            while (
                i + 1 < len(linhas_originais)
                and linhas_originais[i + 1].startswith("|0221|")
            ):
                i += 1
                nova_estrutura.append(linhas_originais[i])

            nova_estrutura.extend(registros_0200)
            nova_estrutura.extend(registros_0300_0305)

            inseriu_0200 = True

        # ===============================
        # 🔵 INSERIR 0500 + 0600
        # ===============================
        elif (
            linha.startswith("|0460|")
            and not inseriu_0500
        ):
            while (
                i + 1 < len(linhas_originais)
                and linhas_originais[i + 1].startswith("|0460|")
            ):
                i += 1
                nova_estrutura.append(linhas_originais[i])

            nova_estrutura.extend(registros_0500)
            nova_estrutura.extend(registros_0600)

            inseriu_0500 = True

        # ===============================
        # 🔵 INSERIR BLOCO G
        # ===============================
        elif (
            linha.startswith("|E990|")
            and not inseriu_bloco_g
        ):
            nova_estrutura.extend(bloco_g)
            inseriu_bloco_g = True

        # ===============================
        # 🔵 INSERIR 9900 E FECHAMENTO
        # ===============================
        elif (
            linha.startswith("|1990|")
            and not inseriu_9900
        ):
            nova_estrutura.extend(registros_9900)

            total_linhas_txt = len(nova_estrutura) + 1
            nova_estrutura.append(f"|9999|{total_linhas_txt}|")

            inseriu_9900 = True

        i += 1

    # ===============================
    # 🔒 Fallbacks de segurança
    # ===============================

    if not inseriu_0150:
        nova_estrutura.extend(registros_0150)

    if not inseriu_0190:
        nova_estrutura.extend(registros_0190)

    if not inseriu_0200:
        nova_estrutura.extend(registros_0200)
        nova_estrutura.extend(registros_0300_0305)

    if not inseriu_0500:
        nova_estrutura.extend(registros_0500)
        nova_estrutura.extend(registros_0600)

    if not inseriu_bloco_g:
        nova_estrutura.extend(bloco_g)

    if not inseriu_9900:
        nova_estrutura.extend(registros_9900)
        total_linhas_txt = len(nova_estrutura) + 1
        nova_estrutura.append(f"|9999|{total_linhas_txt}|")

    # ===============================
    # Salvar arquivo
    # ===============================
    with open(nome_arquivo_txt, "w", encoding="ISO-8859-1") as f_out:
        for linha in nova_estrutura:
            f_out.write(linha + "\n")

    print(f"[✓] Arquivo SPED final gerado com sucesso: {nome_arquivo_txt}")