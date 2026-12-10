#!/usr/bin/env python3
"""Reconstrói os CSVs do Brasileirão Série A a partir do openfootball.

Uso:
    python3 scripts/reconstruir.py                 # baixa 2018..2026 e grava data/
    python3 scripts/reconstruir.py --anos 2024 2025
    python3 scripts/reconstruir.py --pasta-fontes caminho/  # usa arquivos AAAA_br1.txt locais

Só usa a biblioteca padrão. A fonte é o repositório openfootball/south-america
(arquivos brazil/AAAA_br1.txt, formato Football.TXT, domínio público CC0-1.0).
Jogos sem placar no openfootball são completados por fontes/cbf_*_complemento.csv,
com o link da súmula da CBF. Quando os dois têm placar, eles precisam coincidir.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://raw.githubusercontent.com/openfootball/south-america/master/brazil/{ano}_br1.txt"
ANOS = list(range(2018, 2027))

COLUNAS = [
    "temporada", "rodada", "data", "hora", "mandante", "visitante",
    "gols_mandante", "gols_visitante", "gols_mandante_1t", "gols_visitante_1t",
    "resultado", "fonte", "sumula",
]

MESES = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
DIAS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

RE_RODADA = re.compile(r"^▪ Matchday (\d+)\s*$")
RE_DATA = re.compile(r"^\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?\s*$")
RE_JOGO = re.compile(
    r"^\s+(?:(\d{1,2})[:.](\d{2}))?\s+(.+?)\s+v\s+(.+?)"
    r"(?:\s{2,}(?:(\d+)-(\d+)(?: \((\d+)-(\d+)\))?|\[(\w+)\]))?\s*$"
)


def carregar_clubes() -> dict[str, str]:
    """Mapa nome no openfootball -> nome curto usado nos CSVs."""
    mapa = {}
    with open(RAIZ / "data" / "clubes.csv", encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            for nome in linha["nomes_openfootball"].split("|"):
                mapa[nome] = linha["clube"]
    return mapa


def ler_txt(texto: str, ano: int, clubes: dict[str, str]) -> list[dict]:
    """Converte um arquivo Football.TXT de uma temporada em linhas de jogo."""
    jogos, rodada, data, hora = [], None, None, ""
    ano_atual = ano
    for n, linha in enumerate(texto.splitlines(), 1):
        if linha.startswith("# Date"):
            ano_atual = int(re.findall(r"\b(\d{4})\b", linha.split("(")[0])[0])
            continue
        if m := RE_RODADA.match(linha):
            rodada, data, hora = int(m.group(1)), None, ""
            continue
        if m := RE_DATA.match(linha):
            dia_semana, mes, dia, a = m.groups()
            if a:
                ano_atual = int(a)
            data = dt.date(ano_atual, MESES[mes], int(dia))
            if DIAS[data.weekday()] != dia_semana:
                raise ValueError(f"{ano} linha {n}: {data} não cai em {dia_semana}")
            hora = ""
            continue
        if " v " not in linha or linha.startswith(("#", "=")):
            continue
        m = RE_JOGO.match(linha)
        if not m or rodada is None or data is None:
            raise ValueError(f"{ano} linha {n}: não entendi {linha!r}")
        h, mi, casa, fora, g1, g2, h1, h2, nota = m.groups()
        if g1 == g2 == "0" and h1 is None:
            h1 = h2 = "0"  # o openfootball omite o 1º tempo em 0 x 0
        if h:
            hora = f"{int(h):02d}:{mi}"
        for nome in (casa, fora):
            if nome not in clubes:
                raise ValueError(f"{ano} linha {n}: clube sem nome curto em data/clubes.csv: {nome}")
        jogos.append({
            "temporada": ano, "rodada": rodada, "data": data.isoformat(), "hora": hora,
            "mandante": clubes[casa], "visitante": clubes[fora],
            "gols_mandante": g1 or "", "gols_visitante": g2 or "",
            "gols_mandante_1t": h1 or "", "gols_visitante_1t": h2 or "",
            "fonte": "openfootball" if g1 else "", "sumula": "",
        })
    return jogos


def completar(jogos: list[dict], ano: int) -> int:
    """Preenche placares ausentes com o complemento da CBF, se existir."""
    arq = RAIZ / "fontes" / f"cbf_serie_a_{ano}_complemento.csv"
    if not arq.exists():
        return 0
    por_jogo = {(j["mandante"], j["visitante"]): j for j in jogos}
    usados = 0
    with open(arq, encoding="utf-8") as f:
        for c in csv.DictReader(f):
            j = por_jogo.get((c["mandante"], c["visitante"]))
            if j is None or int(c["rodada"]) != j["rodada"]:
                raise ValueError(f"complemento {ano}: jogo não encontrado {c['mandante']} x {c['visitante']}")
            if j["gols_mandante"] != "":
                if (j["gols_mandante"], j["gols_visitante"]) != (c["gols_mandante"], c["gols_visitante"]):
                    raise ValueError(f"{ano}: placar diferente entre openfootball e CBF em "
                                     f"{c['mandante']} x {c['visitante']}")
                continue
            # A data e o placar vêm da súmula. O horário do openfootball para jogos
            # ainda não disputados é provisório, então fica em branco.
            j.update(data=c["data"], hora="",gols_mandante=c["gols_mandante"], gols_visitante=c["gols_visitante"],
                     fonte="cbf", sumula=c["sumula"])
            usados += 1
    return usados


def resultado(j: dict) -> str:
    if j["gols_mandante"] == "":
        return ""
    a, b = int(j["gols_mandante"]), int(j["gols_visitante"])
    return "M" if a > b else "V" if b > a else "E"


def gravar(jogos: list[dict], ano: int) -> Path:
    jogos.sort(key=lambda j: (j["rodada"], j["data"], j["hora"], j["mandante"]))
    for j in jogos:
        j["resultado"] = resultado(j)
    saida = RAIZ / "data" / f"brasileirao_serie_a_{ano}.csv"
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(jogos)
    return saida


def baixar(ano: int) -> str | None:
    try:
        with urllib.request.urlopen(URL.format(ano=ano), timeout=60) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--anos", type=int, nargs="+", default=ANOS)
    ap.add_argument("--pasta-fontes", type=Path, help="pasta com AAAA_br1.txt já baixados")
    a = ap.parse_args()
    clubes = carregar_clubes()
    for ano in a.anos:
        if a.pasta_fontes:
            arq = a.pasta_fontes / f"{ano}_br1.txt"
            texto = arq.read_text(encoding="utf-8") if arq.exists() else None
        else:
            texto = baixar(ano)
        if texto is None:
            print(f"{ano}: o openfootball ainda não tem {ano}_br1.txt, nada foi alterado")
            continue
        jogos = ler_txt(texto, ano, clubes)
        cbf = completar(jogos, ano)
        saida = gravar(jogos, ano)
        sem = sum(1 for j in jogos if j["gols_mandante"] == "")
        print(f"{ano}: {len(jogos)} jogos, {len(jogos) - sem - cbf} placares do openfootball, "
              f"{cbf} da CBF, {sem} sem placar -> {saida.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
