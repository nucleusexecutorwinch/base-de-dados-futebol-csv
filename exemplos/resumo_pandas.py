"""Resumo por temporada com pandas: gols por jogo, mandante x visitante e campeão.

Rodar na raiz do repositório: python3 exemplos/resumo_pandas.py
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"

jogos = pd.concat(
    (pd.read_csv(p, parse_dates=["data"]) for p in sorted(DATA.glob("brasileirao_serie_a_*.csv"))),
    ignore_index=True,
)
jogos["gols"] = jogos["gols_mandante"] + jogos["gols_visitante"]

resumo = jogos.groupby("temporada").agg(
    jogos=("rodada", "size"),
    gols_por_jogo=("gols", "mean"),
    mandante_pct=("resultado", lambda r: (r == "M").mean() * 100),
    empate_pct=("resultado", lambda r: (r == "E").mean() * 100),
    visitante_pct=("resultado", lambda r: (r == "V").mean() * 100),
)

# Pontos de cada clube: 3 por vitória, 1 por empate, como mandante e como visitante.
casa = jogos.assign(clube=jogos["mandante"], pts=jogos["resultado"].map({"M": 3, "E": 1, "V": 0}))
fora = jogos.assign(clube=jogos["visitante"], pts=jogos["resultado"].map({"V": 3, "E": 1, "M": 0}))
pontos = pd.concat([casa, fora]).groupby(["temporada", "clube"])["pts"].sum().reset_index()
lider = pontos.sort_values("pts", ascending=False).groupby("temporada").head(1).set_index("temporada")
resumo["mais_pontos"] = lider["clube"] + " (" + lider["pts"].astype(str) + ")"

pd.set_option("display.width", 120)
print(resumo.round(2).to_string())
print()
print(f"Total: {len(jogos)} jogos e {jogos['gols'].sum()} gols em {jogos['temporada'].nunique()} temporadas")
