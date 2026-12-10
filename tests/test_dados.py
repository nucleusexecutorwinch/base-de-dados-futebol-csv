"""Testes da base. Rodar na raiz do repositório: python3 -m unittest -v"""
import csv
import sys
import unittest
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import reconstruir  # noqa: E402

ANOS = range(2018, 2027)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def temporada(ano):
    return ler(RAIZ / "data" / f"brasileirao_serie_a_{ano}.csv")


def classificacao(jogos):
    t = {}
    for j in jogos:
        a, b = int(j["gols_mandante"]), int(j["gols_visitante"])
        for clube, gp, gc in ((j["mandante"], a, b), (j["visitante"], b, a)):
            s = t.setdefault(clube, Counter())
            s["jogos"] += 1
            s["gols_pro"] += gp
            s["gols_contra"] += gc
            s["vitorias"] += gp > gc
            s["empates"] += gp == gc
            s["derrotas"] += gp < gc
    for s in t.values():
        s["pontos"] = 3 * s["vitorias"] + s["empates"]
    return t


class TestEstrutura(unittest.TestCase):
    def test_cabecalho_igual_ao_esquema(self):
        for ano in ANOS:
            with open(RAIZ / "data" / f"brasileirao_serie_a_{ano}.csv", encoding="utf-8") as f:
                self.assertEqual(next(csv.reader(f)), reconstruir.COLUNAS, ano)

    def test_turno_e_returno_completos(self):
        for ano in ANOS:
            jogos = temporada(ano)
            self.assertEqual(len(jogos), 380, ano)
            self.assertEqual(Counter(int(j["rodada"]) for j in jogos), {r: 10 for r in range(1, 39)}, ano)
            pares = Counter((j["mandante"], j["visitante"]) for j in jogos)
            self.assertEqual(set(pares.values()), {1}, ano)
            clubes = {j["mandante"] for j in jogos}
            self.assertEqual(len(clubes), 20, ano)
            for c in clubes:
                self.assertEqual(sum(1 for j in jogos if j["mandante"] == c), 19, (ano, c))
                self.assertTrue((c, c) not in pares)

    def test_placares_e_resultado(self):
        for ano in ANOS:
            for j in temporada(ano):
                a, b = int(j["gols_mandante"]), int(j["gols_visitante"])
                self.assertEqual(j["resultado"], "M" if a > b else "V" if b > a else "E")
                if j["fonte"] == "openfootball":
                    self.assertNotEqual(j["gols_mandante_1t"], "", (ano, j["mandante"], j["visitante"]))
                if j["gols_mandante_1t"]:
                    self.assertLessEqual(int(j["gols_mandante_1t"]), a)
                    self.assertLessEqual(int(j["gols_visitante_1t"]), b)
                self.assertIn(j["fonte"], {"openfootball", "cbf"})

    def test_clubes_csv_cobre_todos_os_nomes(self):
        nomes = {c["clube"] for c in ler(RAIZ / "data" / "clubes.csv")}
        for ano in ANOS:
            for j in temporada(ano):
                self.assertIn(j["mandante"], nomes)
                self.assertIn(j["visitante"], nomes)


class TestFontes(unittest.TestCase):
    def test_2026_tem_277_do_openfootball_e_103_da_cbf(self):
        fontes = Counter(j["fonte"] for j in temporada(2026))
        self.assertEqual(fontes, {"openfootball": 277, "cbf": 103})
        for j in temporada(2026):
            if j["fonte"] == "cbf":
                self.assertTrue(j["sumula"].startswith("https://conteudo.cbf.com.br/sumulas/2026/"))

    def test_classificacao_calculada_igual_a_da_cbf(self):
        for ano in (2025, 2026):
            calc = classificacao(temporada(ano))
            for linha in ler(RAIZ / "fontes" / f"cbf_classificacao_final_{ano}.csv"):
                s = calc[linha["clube"]]
                for campo in ("pontos", "jogos", "vitorias", "empates", "derrotas", "gols_pro", "gols_contra"):
                    self.assertEqual(s[campo], int(linha[campo]), (ano, linha["clube"], campo))


class TestLeitor(unittest.TestCase):
    TXT = """= Teste
# Date       Sat Dec 5 2020 - Thu Feb 25 2021 (82d)

▪ Matchday 1
  Sat Dec 5 2020
    16:00  Flamengo RJ             v Santos FC                2-1 (1-1)
           Palmeiras               v Grêmio Porto Alegre      0-0
  Sun Jan 3 2021
    20:30  Internacional           v Sport Recife PE          [postponed]
  Mon Jan 4
           Ceará CE                v Bahia BA                 3-2
"""

    def test_hora_herdada_virada_de_ano_e_adiado(self):
        jogos = reconstruir.ler_txt(self.TXT, 2020, reconstruir.carregar_clubes())
        self.assertEqual([j["data"] for j in jogos], ["2020-12-05", "2020-12-05", "2021-01-03", "2021-01-04"])
        self.assertEqual(jogos[1]["hora"], "16:00")
        self.assertEqual(jogos[3]["hora"], "")
        self.assertEqual((jogos[0]["gols_mandante_1t"], jogos[0]["gols_visitante_1t"]), ("1", "1"))
        self.assertEqual(jogos[2]["gols_mandante"], "")
        self.assertEqual(jogos[1]["visitante"], "Grêmio")
        self.assertEqual((jogos[1]["gols_mandante_1t"], jogos[1]["gols_visitante_1t"]), ("0", "0"))

    def test_dia_da_semana_errado_e_recusado(self):
        ruim = self.TXT.replace("Sat Dec 5 2020", "Fri Dec 5 2020")
        with self.assertRaises(ValueError):
            reconstruir.ler_txt(ruim, 2020, reconstruir.carregar_clubes())


if __name__ == "__main__":
    unittest.main()
