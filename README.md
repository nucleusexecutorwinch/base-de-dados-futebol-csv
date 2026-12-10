# Base de dados futebol CSV: Brasileirão Série A

Esta base de dados de futebol em CSV traz todos os 3.420 jogos da Série A do Brasileirão de 2018 a 2026, um arquivo por temporada, com rodada, data, mandante, visitante, placar final e placar do primeiro tempo. Quase todos os placares vêm do openfootball, em domínio público (CC0), e podem ser usados, alterados e redistribuídos sem pedir licença.

![Base de dados futebol CSV: quadrados amarelos e brancos, um por rodada do Brasileirão de 2018 a 2026, maiores nas rodadas com mais gols](assets/banner.webp)

Cada temporada tem 380 linhas, 38 rodadas de 10 jogos, e cada confronto aparece uma vez com cada clube como mandante. A temporada de 2026, encerrada em 2 de dezembro, está completa. O openfootball parou de atualizar o arquivo de 2026 depois da rodada 28, e os 103 placares que faltavam foram completados com as súmulas da CBF, com o link de cada súmula na linha do jogo.

## Arquivos e colunas

| Arquivo | Conteúdo |
|---|---|
| `data/brasileirao_serie_a_2018.csv` … `data/brasileirao_serie_a_2026.csv` | Um arquivo por temporada, 380 jogos cada |
| `data/clubes.csv` | Os 32 clubes que jogaram a Série A no período, com UF e os nomes usados no openfootball |
| `fontes/cbf_serie_a_2026_complemento.csv` | Os 103 placares de 2026 tirados das súmulas da CBF |
| `fontes/cbf_classificacao_final_2025.csv`, `..._2026.csv` | Classificação final publicada pela CBF, usada nos testes |
| `scripts/reconstruir.py` | Baixa o openfootball e gera os CSVs de novo |

Todos os CSVs usam UTF-8, vírgula como separador e ponto como separador decimal. As colunas dos arquivos de temporada:

| Coluna | Tipo | Exemplo | Observação |
|---|---|---|---|
| `temporada` | inteiro | `2026` | Ano do campeonato. A edição de 2020 terminou em 25/02/2021 e continua como 2020 |
| `rodada` | inteiro | `21` | Rodada da tabela, de 1 a 38. Jogo adiado fica na rodada original |
| `data` | data ISO | `2026-10-02` | Dia em que o jogo foi disputado |
| `hora` | texto `HH:MM` | `19:00` | Horário como está no openfootball. Vazio nos 103 jogos vindos da CBF |
| `mandante`, `visitante` | texto | `São Paulo`, `Santos` | Nome curto, igual em todas as temporadas (veja `data/clubes.csv`) |
| `gols_mandante`, `gols_visitante` | inteiro | `1`, `2` | Placar final |
| `gols_mandante_1t`, `gols_visitante_1t` | inteiro | `0`, `1` | Placar do intervalo. Preenchido nos 3.317 jogos do openfootball |
| `resultado` | `M`, `E` ou `V` | `V` | Vitória do mandante, empate ou vitória do visitante |
| `fonte` | `openfootball` ou `cbf` | `cbf` | De onde veio o placar |
| `sumula` | URL | `https://conteudo.cbf.com.br/sumulas/2026/142203se.pdf` | Só nos jogos com `fonte = cbf` |

O openfootball muda a grafia dos clubes ao longo dos anos. O Flamengo aparece como `Flamengo RJ` até 2022 e como `CR Flamengo` depois, o Bragantino como `Red Bull Bragantino` ou `RB Bragantino`, e o Sport de 2025 como `SC Recife`. A base troca tudo por um nome curto (`Flamengo`, `Bragantino`, `Sport`), assim um `groupby("mandante")` junta as nove temporadas sem tratamento extra. A lista completa de equivalências está em `data/clubes.csv`, e o script para com erro se aparecer um nome que não está nela.

## Como baixar

O caminho mais curto é baixar o ZIP do repositório (botão **Code → Download ZIP**) ou clonar:

```bash
git clone https://github.com/nucleusexecutorwinch/base-de-dados-futebol-csv.git
cd base-de-dados-futebol-csv
```

Para uma temporada só, o pandas lê direto do endereço bruto do GitHub:

```python
import pandas as pd

url = ("https://raw.githubusercontent.com/nucleusexecutorwinch/"
       "base-de-dados-futebol-csv/main/data/brasileirao_serie_a_2026.csv")
jogos = pd.read_csv(url, parse_dates=["data"])
```

No Excel ou no LibreOffice, abra o arquivo pela importação de texto e escolha UTF-8 e vírgula. Abrir com dois cliques no Excel em português costuma quebrar os acentos e juntar as colunas, porque ele espera ponto e vírgula.

### Gerar os arquivos de novo

O script usa só a biblioteca padrão do Python 3.9+:

```bash
python3 scripts/reconstruir.py
```

```text
2018: 380 jogos, 380 placares do openfootball, 0 da CBF, 0 sem placar -> data/brasileirao_serie_a_2018.csv
...
2025: 380 jogos, 380 placares do openfootball, 0 da CBF, 0 sem placar -> data/brasileirao_serie_a_2025.csv
2026: 380 jogos, 277 placares do openfootball, 103 da CBF, 0 sem placar -> data/brasileirao_serie_a_2026.csv
```

Ele lê os arquivos `brazil/AAAA_br1.txt` do openfootball, confere se o dia da semana de cada data bate com o calendário e completa os placares ausentes com `fontes/cbf_serie_a_AAAA_complemento.csv`. Quando o openfootball e a CBF têm placar para o mesmo jogo, os dois precisam coincidir, senão o script para. Para a temporada de 2027, `python3 scripts/reconstruir.py --anos 2027` gera o arquivo assim que o openfootball publicar a tabela. Hoje ele responde que o arquivo ainda não existe e não altera nada.

## Exemplo em pandas

`exemplos/resumo_pandas.py` junta as nove temporadas e calcula, por ano, a média de gols, a divisão entre vitória do mandante, empate e vitória do visitante e o clube com mais pontos:

```python
import pandas as pd
from pathlib import Path

jogos = pd.concat(
    (pd.read_csv(p, parse_dates=["data"]) for p in sorted(Path("data").glob("brasileirao_serie_a_*.csv"))),
    ignore_index=True,
)
jogos["gols"] = jogos["gols_mandante"] + jogos["gols_visitante"]
resumo = jogos.groupby("temporada").agg(
    gols_por_jogo=("gols", "mean"),
    mandante_pct=("resultado", lambda r: (r == "M").mean() * 100),
)
```

Saída do script completo (`pip install pandas`, depois `python3 exemplos/resumo_pandas.py`):

```text
           jogos  gols_por_jogo  mandante_pct  empate_pct  visitante_pct       mais_pontos
temporada
2018         380           2.18         53.16       28.95          17.89    Palmeiras (80)
2019         380           2.31         48.42       25.79          25.79     Flamengo (90)
2020         380           2.48         45.00       28.42          26.58     Flamengo (71)
2021         380           2.22         45.79       29.74          24.47  Atlético-MG (84)
2022         380           2.38         44.21       28.42          27.37    Palmeiras (81)
2023         380           2.49         46.84       25.79          27.37    Palmeiras (70)
2024         380           2.44         47.37       26.58          26.05     Botafogo (79)
2025         380           2.52         50.26       26.05          23.68     Flamengo (79)
2026         380           2.66         48.68       26.32          25.00     Flamengo (82)

Total: 3420 jogos e 8239 gols em 9 temporadas
```

A média de gols de 2026, 2,66 por jogo (1.011 gols em 380 partidas), é a maior das nove temporadas, e a de 2018, 2,18, a menor. Em 2018 o visitante venceu só 17,89% dos jogos. Nas temporadas seguintes esse número ficou entre 23% e 28%. A coluna `mais_pontos` soma 3 pontos por vitória e 1 por empate. Para a classificação oficial com os critérios de desempate, a referência é a tabela da CBF.

Médias de gols, escanteios e cartões já calculadas, sem montar DataFrame, estão na página de [estatísticas de futebol da Série A 2026 e de outras ligas](https://nucleusexecutorwinch.github.io/api-futebol-gratis/estatisticas-futebol/?utm_source=github&utm_medium=readme&utm_campaign=nucleusexecutorwinch). A tabela da Série A em JSON, para ler de um programa, está na [API de futebol grátis com jogos e classificação do Brasileirão](https://nucleusexecutorwinch.github.io/api-futebol-gratis/api-futebol/?utm_source=github&utm_medium=readme&utm_campaign=nucleusexecutorwinch).

## Como a base é conferida

Os testes rodam sem internet e sem dependências:

```bash
python3 -m unittest -v
```

São 8 testes. Eles conferem que cada temporada tem 380 jogos, 38 rodadas de 10 partidas, 20 clubes com 19 jogos em casa cada e nenhum confronto repetido. Também checam que `resultado` bate com o placar, que o placar do intervalo nunca passa do final e que 2026 tem exatamente 277 placares do openfootball e 103 da CBF. Para 2025 e 2026, a classificação calculada a partir dos jogos é comparada com a tabela final da CBF, clube por clube, em pontos, jogos, vitórias, empates, derrotas, gols pró e gols contra. As 20 linhas coincidem nos dois anos.

O openfootball publica 2019, 2020, 2025 e 2026 também em JSON. Nessas quatro temporadas, todos os jogos com placar do openfootball têm o mesmo placar, a mesma data e o mesmo intervalo no TXT e no JSON.

## Fonte e licença

Os placares de 2018 a 2026 vêm do repositório [openfootball/south-america](https://github.com/openfootball/south-america), pasta `brazil`, publicado em domínio público sob a licença CC0-1.0. Os 103 placares de 2026 que faltavam no openfootball (rodadas 29 a 38 e três jogos adiados da rodada 21) e as classificações finais de 2025 e 2026 vêm da [tabela da Série A no site da CBF](https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2026), com o link da súmula oficial em cada jogo. A origem de cada linha fica registrada na coluna `fonte`.

O código (`scripts/`, `tests/`, `exemplos/`) está sob a licença MIT, no arquivo `LICENSE`. As linhas com `fonte = openfootball` seguem a licença CC0, sem exigência de crédito. Citar o openfootball e este repositório ajuda quem vier depois a achar a origem dos dados.

## FAQ

### Onde baixar a base de dados do Brasileirão em CSV?

Na pasta `data/` deste repositório, um arquivo por temporada de 2018 a 2026. Dá para baixar o ZIP, clonar ou ler cada arquivo pelo endereço `raw.githubusercontent.com` direto no pandas.

### Posso usar estes dados em um projeto comercial?

Os 3.317 placares do openfootball estão em domínio público (CC0-1.0) e o código é MIT. Os 103 resultados de 2026 tirados das súmulas da CBF não têm licença declarada pela CBF. Se o seu uso pede cautela jurídica, filtre `fonte == "openfootball"` ou espere o openfootball completar 2026.

### A base tem estatísticas como chutes, escanteios e cartões?

Não. Cada linha tem placar final, placar do intervalo, data e horário. Escanteios, cartões e posse não existem no openfootball.

### Por que começa em 2018?

É a primeira temporada da Série A no repositório `south-america` do openfootball. Temporadas mais antigas só entrariam vindas de outra fonte, com outra licença.

### Quando entra o Brasileirão 2027?

Quando o openfootball publicar `brazil/2027_br1.txt`. Basta rodar `python3 scripts/reconstruir.py --anos 2027`, e jogos ainda sem placar entram com as colunas de gols vazias.

---

Atualizado em 10 de dezembro de 2026, com a Série A 2026 encerrada.
