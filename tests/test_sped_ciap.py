import os
import tempfile
import unittest

import pandas as pd

from gerador.outros_blocos import gerar_0200, gerar_0300_0305
from helpers import (
    normalizar_cod_item_sped,
    normalizar_cod_item_sped_sem_sufixo_ciap,
    obter_registro_sped,
)
from saida.txt_entrega import gerar_txt_final_com_insercao


class NormalizacaoCodItemTests(unittest.TestCase):
    def test_preserva_codigo_alfanumerico(self):
        self.assertEqual(normalizar_cod_item_sped("AB123"), "AB123")

    def test_valores_vazios_nao_viram_nan_preenchido(self):
        self.assertEqual(normalizar_cod_item_sped(None), "")
        self.assertEqual(normalizar_cod_item_sped("nan"), "")
        self.assertEqual(normalizar_cod_item_sped(""), "")

    def test_codigo_numerico_recebe_zfill(self):
        self.assertEqual(normalizar_cod_item_sped("123"), "000000000000000123")

    def test_remove_sufixo_ciap_para_cruzamento_0200(self):
        self.assertEqual(
            normalizar_cod_item_sped_sem_sufixo_ciap("123A"),
            "000000000000000123",
        )


class OutrosBlocosTests(unittest.TestCase):
    def test_0200_cruza_codigo_ciap_com_letra_final_usando_codigo_sped_sem_letra(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sped = os.path.join(tmpdir, "SPED_2026_01.txt")
            with open(sped, "w", encoding="ISO-8859-1") as arquivo:
                arquivo.write(
                    "|0200|000000000000000123|Item base|| |UN|08| |01010101|||18,00||\n"
                )

            df = pd.DataFrame([
                {
                    "tipo_mov": "IM",
                    "código item sped": "000000000000000123A",
                }
            ])

            registros, _ = gerar_0200(df, [sped], log_erros=[])

        self.assertEqual(len(registros), 1)
        self.assertTrue(registros[0].startswith("|0200|000000000000000123|"))
        self.assertNotIn("000000000000000123A", registros[0])

    def test_0300_0305_gera_par_por_item_sem_deduplicar_0305_repetido(self):
        df_utilizadas = pd.DataFrame([
            {"código item sped": "1"},
            {"código item sped": "2"},
            {"código item sped": "2"},
        ])

        df_ciap = pd.DataFrame([
            {
                "código item sped": "1",
                "ident_merc": "1",
                "descr_item": "Item A",
                "cod_prnc": pd.NA,
                "cod_cta": "161300",
                "cod_cccus": "571111",
                "func": "Uso",
                "vida_util": "120",
            },
            {
                "código item sped": "2",
                "ident_merc": "2",
                "descr_item": "Item B",
                "cod_prnc": "PRNC2",
                "cod_cta": "161300",
                "cod_cccus": "571111",
                "func": "Uso",
                "vida_util": "120",
            },
        ])

        registros, origem_0300, origem_0305 = gerar_0300_0305(
            df_utilizadas,
            df_ciap,
            log_erros=[]
        )

        self.assertEqual(registros, [
            "|0300|000000000000000001|1|Item A||161300|048|",
            "|0305|571111|Uso|120|",
            "|0300|000000000000000002|2|Item B|PRNC2|161300|048|",
            "|0305|571111|Uso|120|",
        ])
        self.assertEqual(len(origem_0300), 2)
        self.assertEqual(len(origem_0305), 2)
        self.assertNotIn("nan", "\n".join(registros).lower())


class TxtEntregaTests(unittest.TestCase):
    def test_monta_txt_final_com_ordem_e_contadores_recalculados(self):
        linhas_base = [
            "|0000|0|0|0|01012026|31012026|",
            "|0100|CONTADOR|",
            "|0190|UN|UNIDADE|",
            "|0200|000000000000000001|ITEM|",
            "|0400|123|NATUREZA|",
            "|E001|0|",
            "|E990|2|",
            "|G001|0|",
            "|G990|2|",
            "|9001|0|",
            "|9900|0000|1|",
            "|9990|3|",
            "|9999|13|",
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            origem = os.path.join(tmpdir, "origem.txt")
            destino = os.path.join(tmpdir, "destino.txt")

            with open(origem, "w", encoding="ISO-8859-1") as arquivo:
                arquivo.write("\n".join(linhas_base) + "\n")

            gerar_txt_final_com_insercao(
                nome_arquivo_txt=destino,
                arquivo_sped_original=origem,
                registros_0150=["|0150|P1|Fornecedor|1058|||||||"],
                registros_0190=["|0190|PC|PECA|"],
                registros_0200=["|0200|AB123|Item alfanumerico|||PC|08||||||"],
                registros_0300_0305=[
                    "|0300|AB123|1|Bem alfanumerico||00001|048|",
                    "|0305|CC1|Uso|48|",
                ],
                registros_0500=["|0500|01012026|01|A|1|00001|Conta|"],
                registros_0600=["|0600|01012026|CC1|Centro|"],
                bloco_g=[
                    "|G001|0|",
                    "|G110|01012026|31012026|0,00|0,00|0,00|0,00|0|0,00|0,00|",
                    "|G125|AB123|01012026|IM|1,00|0,00|0,00|0,00|001|1,00|",
                    "|G990|999|",
                ],
                registros_9900=["|9900|OLD|1|"],
            )

            with open(destino, "r", encoding="ISO-8859-1") as arquivo:
                linhas = [linha.strip() for linha in arquivo if linha.strip()]

        self.assertEqual(sum(1 for linha in linhas if linha.startswith("|9999|")), 1)
        self.assertEqual(sum(1 for linha in linhas if linha.startswith("|G001|")), 1)

        idx_0300 = next(i for i, linha in enumerate(linhas) if linha.startswith("|0300|"))
        idx_0400 = next(i for i, linha in enumerate(linhas) if linha.startswith("|0400|"))
        self.assertLess(idx_0300, idx_0400)

        idx_g001 = next(i for i, linha in enumerate(linhas) if linha.startswith("|G001|"))
        idx_g990 = next(i for i, linha in enumerate(linhas) if linha.startswith("|G990|"))
        self.assertEqual(linhas[idx_g990], f"|G990|{idx_g990 - idx_g001 + 1}|")

        qtd_bloco_0 = sum(1 for linha in linhas if obter_registro_sped(linha).startswith("0"))
        self.assertIn(f"|0900|{qtd_bloco_0}|", linhas)
        self.assertIn(f"|0990|{qtd_bloco_0}|", linhas)

        total_arquivo = int(linhas[-1].split("|")[2])
        self.assertEqual(total_arquivo, len(linhas))

        idx_9001 = next(i for i, linha in enumerate(linhas) if linha.startswith("|9001|"))
        idx_9990 = next(i for i, linha in enumerate(linhas) if linha.startswith("|9990|"))
        self.assertEqual(linhas[idx_9990], f"|9990|{idx_9990 - idx_9001 + 1}|")

        contagem_real = {}
        for linha in linhas:
            registro = obter_registro_sped(linha)
            contagem_real[registro] = contagem_real.get(registro, 0) + 1

        contagem_9900 = {}
        for linha in linhas:
            if linha.startswith("|9900|"):
                partes = linha.split("|")
                contagem_9900[partes[2]] = int(partes[3])

        for registro, quantidade in contagem_real.items():
            self.assertEqual(contagem_9900[registro], quantidade)


if __name__ == "__main__":
    unittest.main()
