import os
import tempfile
import unittest

import pandas as pd

from gerador.outros_blocos import gerar_0200, gerar_0300_0305
from gerador.bloco_g import gerar_bloco_g_completo, gerar_g130, gerar_g140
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


class BlocoGAssociacaoTests(unittest.TestCase):
    def _chave(self, numero):
        return str(numero).zfill(44)

    def _linha_c100(self, chave, participante, numero):
        return (
            f"|C100|0|1|{participante}|55|00|001|{numero}|"
            f"{chave}|01012026|01012026|100|"
        )

    def _linha_c170(self, cod_item, quantidade="1", unidade="UN"):
        return f"|C170|1|{cod_item}|Item teste|{quantidade}|{unidade}|100|"

    def _df_g125(self, linhas):
        dados = []
        for seq, (cod_item, chave) in enumerate(linhas):
            dados.append({
                "cod_item_sped": cod_item,
                "tipo_mov": "IM",
                "_g125_seq": seq,
                "chave xml": chave,
                "dtlçto": "01012026",
                "valor icms nota fiscal": "10,00",
                "valor do frete": "0",
                "valor do difal": "0",
            })
        return pd.DataFrame(dados)

    def _registros_g125(self, codigos):
        return [
            f"|G125|{cod_item}|01012026|IM|10,00|0,00|0,00|0,00|001|10,00|"
            for cod_item in codigos
        ]

    def test_falha_no_meio_nao_desloca_g130_g140_seguintes(self):
        codigos = [
            "000000000000000001",
            "000000000000000002",
            "000000000000000003",
        ]
        chave1 = self._chave(1)
        chave2 = self._chave(2)
        chave3 = self._chave(3)

        with tempfile.TemporaryDirectory() as tmpdir:
            sped = os.path.join(tmpdir, "SPED_2026_01.txt")
            with open(sped, "w", encoding="ISO-8859-1") as arquivo:
                arquivo.write("\n".join([
                    self._linha_c100(chave1, "P1", "101"),
                    self._linha_c170(codigos[0], "5"),
                    self._linha_c100(chave3, "P3", "103"),
                    self._linha_c170(codigos[2], "7"),
                ]) + "\n")

            df = self._df_g125([
                (codigos[0], chave1),
                (codigos[1], chave2),
                (codigos[2], chave3),
            ])
            registros_g130, mapa_g130 = gerar_g130(df, [sped], log_erros=[], retornar_mapa=True)
            registros_g140, mapa_g140 = gerar_g140(df, [sped], log_erros=[], retornar_mapa=True)

        bloco = gerar_bloco_g_completo(
            registros_g110="|G110|01012026|31012026|0|0|0|0|0|0|0|",
            registros_g125=self._registros_g125(codigos),
            registros_g130=registros_g130,
            registros_g140=registros_g140,
            registros_g126_map={},
            registros_g130_map=mapa_g130,
            registros_g140_map=mapa_g140,
        )

        idx_g125_2 = bloco.index(self._registros_g125(codigos)[1])
        idx_g125_3 = bloco.index(self._registros_g125(codigos)[2])
        self.assertNotIn("|G130|", "\n".join(bloco[idx_g125_2 + 1:idx_g125_3]))
        self.assertTrue(bloco[idx_g125_3 + 1].startswith("|G130|0|P3|55|001|000000103|"))
        self.assertTrue(bloco[idx_g125_3 + 2].startswith(f"|G140|001|{codigos[2]}|7|UN|"))

    def test_cod_item_repetido_nao_agrupa_filhos_no_primeiro_g125(self):
        cod_item = "000000000000000001"
        chave1 = self._chave(11)
        chave2 = self._chave(12)

        with tempfile.TemporaryDirectory() as tmpdir:
            sped = os.path.join(tmpdir, "SPED_2026_01.txt")
            with open(sped, "w", encoding="ISO-8859-1") as arquivo:
                arquivo.write("\n".join([
                    self._linha_c100(chave1, "P1", "201"),
                    self._linha_c170(cod_item, "2"),
                    self._linha_c100(chave2, "P2", "202"),
                    self._linha_c170(cod_item, "9"),
                ]) + "\n")

            df = self._df_g125([(cod_item, chave1), (cod_item, chave2)])
            registros_g130, mapa_g130 = gerar_g130(df, [sped], log_erros=[], retornar_mapa=True)
            registros_g140, mapa_g140 = gerar_g140(df, [sped], log_erros=[], retornar_mapa=True)

        bloco = gerar_bloco_g_completo(
            registros_g110="|G110|01012026|31012026|0|0|0|0|0|0|0|",
            registros_g125=self._registros_g125([cod_item, cod_item]),
            registros_g130=registros_g130,
            registros_g140=registros_g140,
            registros_g126_map={},
            registros_g130_map=mapa_g130,
            registros_g140_map=mapa_g140,
        )

        g125_indices = [i for i, linha in enumerate(bloco) if linha.startswith("|G125|")]
        self.assertTrue(bloco[g125_indices[0] + 1].startswith("|G130|0|P1|55|001|000000201|"))
        self.assertTrue(bloco[g125_indices[0] + 2].startswith(f"|G140|001|{cod_item}|2|UN|"))
        self.assertTrue(bloco[g125_indices[1] + 1].startswith("|G130|0|P2|55|001|000000202|"))
        self.assertTrue(bloco[g125_indices[1] + 2].startswith(f"|G140|001|{cod_item}|9|UN|"))

    def test_g130_permanece_quando_g140_falha(self):
        cod_item = "000000000000000001"
        chave = self._chave(21)
        log_erros = []

        with tempfile.TemporaryDirectory() as tmpdir:
            sped = os.path.join(tmpdir, "SPED_2026_01.txt")
            with open(sped, "w", encoding="ISO-8859-1") as arquivo:
                arquivo.write("\n".join([
                    self._linha_c100(chave, "P1", "301"),
                    self._linha_c170("000000000000000999", "4"),
                ]) + "\n")

            df = self._df_g125([(cod_item, chave)])
            registros_g130, mapa_g130 = gerar_g130(df, [sped], log_erros=log_erros, retornar_mapa=True)
            registros_g140, mapa_g140 = gerar_g140(df, [sped], log_erros=log_erros, retornar_mapa=True)

        bloco = gerar_bloco_g_completo(
            registros_g110="|G110|01012026|31012026|0|0|0|0|0|0|0|",
            registros_g125=self._registros_g125([cod_item]),
            registros_g130=registros_g130,
            registros_g140=registros_g140,
            registros_g126_map={},
            registros_g130_map=mapa_g130,
            registros_g140_map=mapa_g140,
        )

        self.assertEqual(len([linha for linha in bloco if linha.startswith("|G130|")]), 1)
        self.assertEqual(len([linha for linha in bloco if linha.startswith("|G140|")]), 0)
        self.assertTrue(any(erro["Origem"] == "G140" for erro in log_erros))

    def test_g140_busca_c170_sem_sufixo_mas_preserva_codigo_g125(self):
        cod_item_g125 = "000000000000000123A"
        cod_item_c170 = "000000000000000123"
        chave = self._chave(31)

        with tempfile.TemporaryDirectory() as tmpdir:
            sped = os.path.join(tmpdir, "SPED_2026_01.txt")
            with open(sped, "w", encoding="ISO-8859-1") as arquivo:
                arquivo.write("\n".join([
                    self._linha_c100(chave, "P1", "401"),
                    self._linha_c170(cod_item_c170, "3", "UN"),
                ]) + "\n")

            df = self._df_g125([(cod_item_g125, chave)])
            registros_g140, mapa_g140 = gerar_g140(df, [sped], log_erros=[], retornar_mapa=True)

        self.assertEqual(registros_g140, [
            f"|G140|001|{cod_item_g125}|3|UN|10,00|0|0,00|0,00|"
        ])
        self.assertEqual(mapa_g140, {0: registros_g140})


if __name__ == "__main__":
    unittest.main()
