"""Teste A/B do jeito certo: títulos em forma de pergunta trazem mais cliques?

Base: Upworthy Research Archive, conjunto confirmatório (CC BY 4.0).
Roda do zero: baixa a base (se ainda não estiver em dados/), monta um banco SQLite,
executa as consultas de sql/, faz a estatística com scipy/statsmodels e gera
resultados/, graficos/ e painel.html.

As regras do teste estão em PLANO-DO-TESTE.md e foram fixadas antes de abrir os dados.
"""

import json
import math
import os
import sqlite3
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402
from statsmodels.stats.contingency_tables import StratifiedTable  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402
from statsmodels.stats.power import NormalIndPower  # noqa: E402
from statsmodels.stats.proportion import proportion_effectsize  # noqa: E402

# ---------------------------------------------------------------- plano (fixo)
ALFA = 0.05                 # significância
PODER = 0.80                # poder desejado
MENOR_EFEITO = 0.05         # 5% relativos: menor efeito que interessa
LIMIAR_DIVISAO = 0.001      # p-valor abaixo disso = divisão do tráfego reprovada
FAIXA_SEM_EFEITO = 0.05     # intervalo inteiro entre -5% e +5% = efeito pequeno demais
REAMOSTRAS = 4000           # bootstrap por teste (conferência do intervalo, fora do plano)
SEMENTE = 20261210          # semente fixa: o bootstrap dá o mesmo número a cada execução

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
RES = PASTA / "resultados"
GRAF = PASTA / "graficos"
URL = "https://osf.io/download/vy8mj/"
ARQUIVO = DADOS / "upworthy-confirmatory.csv"
BANCO = DADOS / "upworthy.sqlite"

LINHAS_ESPERADAS = 105_551
TESTES_ESPERADOS = 22_743


def baixar():
    DADOS.mkdir(exist_ok=True)
    if ARQUIVO.exists():
        return
    temp = ARQUIVO.with_suffix(".part")
    print("Baixando a base do OSF (cerca de 66 MB)...")
    with urllib.request.urlopen(URL, timeout=300) as r, open(temp, "wb") as f:
        while bloco := r.read(1 << 20):
            f.write(bloco)
    temp.replace(ARQUIVO)


def montar_banco():
    colunas = ["Unnamed: 0", "created_at", "clickability_test_id", "headline",
               "eyecatcher_id", "impressions", "clicks"]
    d = pd.read_csv(ARQUIVO, usecols=colunas, dtype={"eyecatcher_id": "string"})
    d = d.rename(columns={"Unnamed: 0": "idx"})
    if len(d) != LINHAS_ESPERADAS or d["clickability_test_id"].nunique() != TESTES_ESPERADOS:
        raise SystemExit(f"Base diferente da esperada: {len(d)} linhas.")
    if BANCO.exists():
        BANCO.unlink()
    con = sqlite3.connect(BANCO)
    d.to_sql("bruta", con, index=False)
    return con


def rodar_sql(con, nome):
    """Executa um arquivo de sql/. Comandos separados por ';' e o último é um SELECT."""
    texto = (SQL / nome).read_text(encoding="utf-8")
    comandos = [c for c in texto.split(";") if c.strip()]
    for c in comandos[:-1]:
        con.execute(c)
    con.commit()
    return pd.read_sql_query(comandos[-1], con)


# ---------------------------------------------------------------- estatística
def mantel_haenszel(t):
    """Combina os testes comparando só dentro de cada teste (Mantel-Haenszel).

    O peso de cada teste é n1*n0/N, que cresce com o tamanho: teste maior pesa mais.

    Para cada teste: a = cliques da pergunta, n1 = impressões da pergunta,
    c = cliques das outras, n0 = impressões das outras.
    Devolve a razão das taxas (pergunta ÷ outras) com IC 95% (variância de
    Greenland-Robins), a diferença em cliques por mil impressões com IC 95%
    e o p-valor do teste de Cochran-Mantel-Haenszel (statsmodels).
    """
    a = t["cliques_pergunta"].to_numpy(float)
    n1 = t["impressoes_pergunta"].to_numpy(float)
    c = t["cliques_outras"].to_numpy(float)
    n0 = t["impressoes_outras"].to_numpy(float)
    N = n1 + n0
    R = np.sum(a * n0 / N)
    S = np.sum(c * n1 / N)
    rr = R / S
    var_log = np.sum((n1 * n0 * (a + c) - a * c * N) / N**2) / (R * S)
    ep_log = math.sqrt(var_log)
    z = stats.norm.ppf(1 - ALFA / 2)
    ic = (rr * math.exp(-z * ep_log), rr * math.exp(z * ep_log))

    # diferença absoluta: média ponderada (peso n1*n0/N) da diferença de taxas em cada teste
    w = n1 * n0 / N
    p1, p0 = a / n1, c / n0
    dif = np.sum(w * (p1 - p0)) / np.sum(w)
    var_dif = np.sum(w**2 * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)) / np.sum(w) ** 2
    ep_dif = math.sqrt(var_dif)

    tabelas = [np.array([[ai, ni - ai], [ci, mi - ci]]) for ai, ni, ci, mi in zip(a, n1, c, n0)]
    st = StratifiedTable(tabelas)
    teste = st.test_null_odds(correction=False)

    return {
        "testes": int(len(t)),
        "impressoes_pergunta": int(n1.sum()),
        "impressoes_outras": int(n0.sum()),
        "cliques_pergunta": int(a.sum()),
        "cliques_outras": int(c.sum()),
        "taxa_pergunta_pct": 100 * a.sum() / n1.sum(),
        "taxa_outras_pct": 100 * c.sum() / n0.sum(),
        "lift_pct": 100 * (rr - 1),
        "lift_ic_baixo_pct": 100 * (ic[0] - 1),
        "lift_ic_alto_pct": 100 * (ic[1] - 1),
        "ep_log_rr": ep_log,
        "dif_por_mil": 1000 * dif,
        "dif_ic_baixo_por_mil": 1000 * (dif - z * ep_dif),
        "dif_ic_alto_por_mil": 1000 * (dif + z * ep_dif),
        "p_valor": float(teste.pvalue),
        "qui_quadrado_cmh": float(teste.statistic),
        "razao_chances_statsmodels": float(st.oddsratio_pooled),
    }


def bootstrap_por_teste(t, reamostras=REAMOSTRAS, semente=SEMENTE):
    """Intervalo do efeito reamostrando testes inteiros (bootstrap percentil).

    O intervalo de Mantel-Haenszel trata cada impressão como independente e supõe um efeito
    igual em todos os testes. Sorteando testes com reposição, a variação entre testes entra
    na conta. Cada reamostra é um vetor de pesos (quantas vezes cada teste saiu), então a
    razão de Mantel-Haenszel fica R = soma(peso * a*n0/N) / soma(peso * c*n1/N).
    """
    a = t["cliques_pergunta"].to_numpy(float)
    n1 = t["impressoes_pergunta"].to_numpy(float)
    c = t["cliques_outras"].to_numpy(float)
    n0 = t["impressoes_outras"].to_numpy(float)
    N = n1 + n0
    r_i, s_i = a * n0 / N, c * n1 / N
    w = n1 * n0 / N                       # mesmo peso da diferença em mantel_haenszel
    d_i = w * (a / n1 - c / n0)
    rng = np.random.default_rng(semente)
    k = len(t)
    razoes, difs = [], []
    for _ in range(reamostras // 500):
        pesos = rng.multinomial(k, np.full(k, 1 / k), size=500)
        razoes.append((pesos @ r_i) / (pesos @ s_i))
        difs.append((pesos @ d_i) / (pesos @ w))
    lift = 100 * (np.concatenate(razoes) - 1)
    por_milhao = 1e6 * np.concatenate(difs)
    baixo, alto = np.percentile(lift, [100 * ALFA / 2, 100 * (1 - ALFA / 2)])
    m_baixo, m_alto = np.percentile(por_milhao, [100 * ALFA / 2, 100 * (1 - ALFA / 2)])
    return {
        "reamostras": int(len(lift)),
        "semente": semente,
        "testes": int(k),
        "lift_pct": 100 * (r_i.sum() / s_i.sum() - 1),
        "lift_ic_baixo_pct": float(baixo),
        "lift_ic_alto_pct": float(alto),
        "pct_reamostras_abaixo_de_zero": float(100 * np.mean(lift < 0)),
        "por_milhao": float(1e6 * d_i.sum() / w.sum()),
        "por_milhao_ic_baixo": float(m_baixo),
        "por_milhao_ic_alto": float(m_alto),
    }


def vitorias_por_acaso(t, rr, reamostras=2000, semente=SEMENTE):
    """Em quantos testes a pergunta "ganharia" só por acaso, se o efeito fosse igual em todos.

    Em cada teste, a taxa das outras versões é p0 = cliques do teste / (n1*rr + n0) e a da
    pergunta é p1 = p0*rr, com rr = razão de Mantel-Haenszel. Sorteia os cliques de cada braço
    (binomial) e conta os testes em que a taxa da pergunta sai maior.
    """
    a = t["cliques_pergunta"].to_numpy(float)
    n1 = t["impressoes_pergunta"].to_numpy(np.int64)
    c = t["cliques_outras"].to_numpy(float)
    n0 = t["impressoes_outras"].to_numpy(np.int64)
    p0 = (a + c) / (n1 * rr + n0)
    p1 = p0 * rr
    rng = np.random.default_rng(semente)
    contagens = np.array([np.sum(rng.binomial(n1, p1) / n1 > rng.binomial(n0, p0) / n0)
                          for _ in range(reamostras)])
    baixo, alto = np.percentile(contagens, [100 * ALFA / 2, 100 * (1 - ALFA / 2)])
    esperado = int(round(contagens.mean()))
    return {
        "simulacoes": reamostras,
        "esperado_por_acaso": esperado,
        "pct_esperado_por_acaso": 100 * esperado / len(t),
        "esperado_baixo": int(round(baixo)),
        "esperado_alto": int(round(alto)),
    }


def decidir(r):
    baixo, alto = r["lift_ic_baixo_pct"], r["lift_ic_alto_pct"]
    lim = 100 * FAIXA_SEM_EFEITO
    if alto < 0:
        return "não lançar", "o intervalo de confiança inteiro está abaixo de zero: a pergunta perde cliques"
    if baixo > 0:
        return "lançar", "o intervalo de confiança inteiro está acima de zero: a pergunta ganha cliques"
    if baixo > -lim and alto < lim:
        return "não lançar", "o intervalo cruza o zero e cabe entre -5% e +5%: se houver efeito, é pequeno demais"
    return "testar de novo", "o intervalo cruza o zero e é largo demais para decidir"


def amostra_por_versao(taxa_base, efeito_rel, alfa=ALFA, poder=PODER):
    """Visitantes por versão para ver o efeito com o poder pedido.

    Fórmula fechada (a mesma da calculadora do painel): n = 2·((z_alfa/2 + z_poder) / h)², com
    h = 2·asen(√p2) - 2·asen(√p1). Conferida contra o statsmodels (diferença menor que 0,01%).
    """
    h = abs(proportion_effectsize(taxa_base * (1 + efeito_rel), taxa_base))
    n = math.ceil(2 * ((stats.norm.ppf(1 - alfa / 2) + stats.norm.ppf(poder)) / h) ** 2)
    n_sm = NormalIndPower().solve_power(effect_size=h, alpha=alfa, power=poder,
                                        ratio=1.0, alternative="two-sided")
    if abs(n - n_sm) > 1e-4 * n:
        raise SystemExit(f"Cálculo de amostra divergente: {n} x {n_sm:.1f}")
    return n


def br(x, casas=1):
    """Número no formato brasileiro."""
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- textos e gráficos
# identidade deste projeto (a mesma do painel): papel creme, tinta sépia, verde-petróleo e coral
TINTA, GRAFITE, COBALTO, CORAL, PAPEL, CINZA = "#1F1B16", "#5A5246", "#0D6A64", "#EE9F7B", "#FBF8F1", "#8C8273"


def pct(x, casas=1, sinal=False):
    s = br(x, casas)
    if sinal and x > 0:
        s = "+" + s
    return s.replace("-", "−") + "%"


def textos(n):
    """Números formatados usados no painel, nas conclusões e conferidos contra o README."""
    r, p, d, s = n["resultado"], n["poder"], n["divisao_trafego"], n["sensibilidade"]
    m = n["cliques_por_milhao"]
    return {
        "decisao": n["decisao"],
        "lift": pct(r["lift_pct"]),
        "lift_abs": br(abs(r["lift_pct"])),
        "ic_baixo": pct(r["lift_ic_baixo_pct"]),
        "ic_alto": pct(r["lift_ic_alto_pct"]),
        "taxa_pergunta": br(r["taxa_pergunta_pct"], 2) + "%",
        "taxa_outras": br(r["taxa_outras_pct"], 2) + "%",
        "por_mil": br(abs(r["dif_por_mil"]), 2),
        "por_milhao": br(abs(m["centro"]), 0),
        "por_milhao_a": br(abs(m["alto"]), 0),
        "por_milhao_b": br(abs(m["baixo"]), 0),
        "testes_analise": br(r["testes"], 0),
        "impressoes_analise": br((r["impressoes_pergunta"] + r["impressoes_outras"]) / 1e6, 1),
        "testes_base": br(n["base"]["testes"], 0),
        "versoes_base": br(n["base"]["versoes"], 0),
        "pct_versoes_pergunta": br(n["base"]["pct_versoes_pergunta"]) + "%",
        "srm_reprovados": br(d["reprovados"], 0),
        "srm_checados": br(d["testes_checados"], 0),
        "srm_pct": br(d["pct_reprovados"]) + "%",
        "srm_periodo_pct": br(d["pct_reprovados_periodo_problema"]) + "%",
        "srm_fora_pct": br(d["pct_reprovados_fora_periodo"]) + "%",
        "srm_dos_reprovados_no_periodo": br(d["pct_dos_reprovados_no_periodo"]) + "%",
        "repetidas": br(n["checagens"]["versao_repetida_mesmo_titulo_e_imagem"], 0),
        "n_versao": br(p["amostra_por_versao"], 0),
        "taxa_base": br(p["taxa_base_pct"], 2) + "%",
        "taxa_base_campo": f"{p['taxa_base_pct']:.6f}",
        "mediana_braco": br(p["mediana_menor_braco"], 0),
        "testes_com_amostra": br(p["testes_com_amostra"], 0),
        "poder_combinado": ("mais de 99%" if p["poder_analise_combinada_pct"] > 99
                            else br(p["poder_analise_combinada_pct"], 0) + "%"),
        "sens_lift": pct(s["lift_pct"]),
        "sens_ic_baixo": pct(s["lift_ic_baixo_pct"]),
        "sens_ic_alto": pct(s["lift_ic_alto_pct"]),
        "sens_testes": br(s["testes"], 0),
        "p_valor": "menor que 0,001" if r["p_valor"] < 0.001 else br(r["p_valor"], 3),
        "inicio": n["base"]["inicio"], "fim": n["base"]["fim"],
        "segs_total": str(len(n["segmentos"])),
        "segs_abaixo": str(sum(1 for g in n["segmentos"]
                               if g["lift_ic_alto_pct"] < 0 and g["significativo_apos_holm"])),
        "seg_min": pct(min(g["lift_pct"] for g in n["segmentos"])),
        "seg_max": pct(max(g["lift_pct"] for g in n["segmentos"])),
        "boot_ic_baixo": pct(n["bootstrap"]["lift_ic_baixo_pct"]),
        "boot_ic_alto": pct(n["bootstrap"]["lift_ic_alto_pct"]),
        "boot_reamostras": br(n["bootstrap"]["reamostras"], 0),
        "pergunta_venceu": br(n["por_teste"]["testes_pergunta_venceu"], 0),
        "pergunta_venceu_pct": br(n["por_teste"]["pct_pergunta_venceu"]) + "%",
        "venceu_acaso": br(n["por_teste"]["esperado_por_acaso"], 0),
        "venceu_acaso_pct": br(n["por_teste"]["pct_esperado_por_acaso"]) + "%",
        "venceu_acaso_baixo": br(n["por_teste"]["esperado_baixo"], 0),
        "venceu_acaso_alto": br(n["por_teste"]["esperado_alto"], 0),
        "venceu_alem_do_acaso": br(n["por_teste"]["alem_do_acaso"], 0),
        "boot_milhao_a": br(abs(n["bootstrap"]["por_milhao_ic_alto"]), 0),
        "boot_milhao_b": br(abs(n["bootstrap"]["por_milhao_ic_baixo"]), 0),
        "mes_pico_pct": br(n["divisao_trafego"]["pct_reprovados_mes_pico"]) + "%",
        "mes_pico": n["divisao_trafego"]["mes_pico"],
    }


def estilo(ax):
    for lado in ["top", "right", "left"]:
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(GRAFITE)
    ax.tick_params(colors=GRAFITE, labelsize=9, length=0)
    ax.grid(axis="x", color="#E2D9C7", linewidth=0.8)
    ax.set_axisbelow(True)


def graficos(n, por_mes):
    plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": PAPEL, "axes.facecolor": PAPEL})
    t = textos(n)

    # 1) resultado com intervalo de confiança: principal, sensibilidade e segmentos
    linhas = [("Análise principal", n["resultado"]), ("Todos os testes (sensibilidade)", n["sensibilidade"])]
    linhas += [(f"{s['grupo']}: {s['segmento']}", s) for s in n["segmentos"]]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    estilo(ax)
    ax.axvspan(-5, 5, color="#E7DFCF", zorder=0)
    ax.axvline(0, color=TINTA, linestyle="--", linewidth=1.2)
    for i, (nome, s) in enumerate(linhas):
        y = len(linhas) - 1 - i
        cor = COBALTO if i == 0 else GRAFITE
        ax.plot([s["lift_ic_baixo_pct"], s["lift_ic_alto_pct"]], [y, y], color=cor, linewidth=4,
                solid_capstyle="round")
        ax.plot(s["lift_pct"], y, "o", color=CORAL if i == 0 else PAPEL, markeredgecolor=TINTA,
                markersize=9 if i == 0 else 6)
        ax.text(s["lift_ic_alto_pct"] + 0.6, y, pct(s["lift_pct"]), va="center", fontsize=9, color=TINTA)
    ax.set_yticks(range(len(linhas)))
    ax.set_yticklabels([nome for nome, _ in reversed(linhas)], fontsize=9, color=TINTA)
    ax.set_xlim(-20, 10)
    ax.set_xlabel("Diferença na taxa de clique do título em pergunta (%, com IC 95%)", color=GRAFITE, fontsize=9)
    ax.text(0, len(linhas) - 0.35, "faixa de −5% a +5%: efeito pequeno demais", ha="center", fontsize=8, color=GRAFITE)
    fig.suptitle(f"Título em pergunta: {t['lift']} de cliques. Decisão: {t['decisao']}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TINTA)
    fig.text(0.02, 0.9, f"{t['testes_analise']} testes A/B reais do Upworthy (2013 a 2015), "
             "comparação dentro de cada teste", fontsize=9, color=GRAFITE)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(GRAF / "resultado_ic.png", dpi=150)
    plt.close(fig)

    # 2) divisão do tráfego por mês
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=GRAFITE, labelsize=8, length=0)
    ax.grid(axis="y", color="#E2D9C7", linewidth=0.8)
    ax.set_axisbelow(True)
    cores = [CORAL if p else COBALTO for p in por_mes["periodo_com_problema"]]
    ax.bar(range(len(por_mes)), por_mes["pct_reprovados"], color=cores, edgecolor=TINTA, linewidth=0.4)
    ax.set_xticks(range(len(por_mes)))
    ax.set_xticklabels([m[5:] + ("\n" + m[:4] if m[5:] in ("01",) or i == 0 else "")
                        for i, m in enumerate(por_mes["mes"])], fontsize=7)
    ax.set_ylabel("% dos testes reprovados", color=GRAFITE, fontsize=9)
    fig.suptitle(f"A checagem de divisão do tráfego achou sozinha o período com problema",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TINTA)
    fig.text(0.02, 0.88, f"Em coral, os meses que os autores avisam ter randomização com falha: "
             f"{t['srm_periodo_pct']} dos testes reprovam, contra {t['srm_fora_pct']} fora dele",
             fontsize=9, color=GRAFITE)
    fig.tight_layout(rect=(0, 0, 1, 0.87))
    fig.savefig(GRAF / "divisao_por_mes.png", dpi=150)
    plt.close(fig)

    # 3) amostra necessária x amostra que cada teste tinha
    p = n["poder"]
    fig, ax = plt.subplots(figsize=(9, 2.8))
    estilo(ax)
    ax.barh([1, 0], [p["amostra_por_versao"], p["mediana_menor_braco"]], color=[TINTA, COBALTO], height=0.5)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["Necessário por versão\npara ver 5% de efeito", "Típico de um teste\n(mediana do menor braço)"],
                       fontsize=9, color=TINTA)
    ax.text(p["amostra_por_versao"], 1, f"  {t['n_versao']}", va="center", fontsize=9, color=TINTA)
    ax.text(p["mediana_menor_braco"], 0, f"  {t['mediana_braco']}", va="center", fontsize=9, color=TINTA)
    ax.set_xlim(0, p["amostra_por_versao"] * 1.18)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: br(v, 0)))
    fig.suptitle("Nenhum teste sozinho tinha amostra para ver um efeito de 5%",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(GRAF / "amostra_necessaria.png", dpi=150)
    plt.close(fig)


def escrever_conclusoes(n):
    t = textos(n)
    texto = f"""# Conclusões (geradas pelo analise.py)

**Decisão: {t['decisao']}.** Nos {t['testes_analise']} testes limpos, o título em forma de pergunta teve {t['lift']} de cliques em relação aos outros títulos do mesmo teste (IC 95%: {t['ic_baixo']} a {t['ic_alto']}; p-valor {t['p_valor']}). A cada 1 milhão de impressões, isso dá cerca de {t['por_milhao']} cliques a menos (IC 95%: {t['por_milhao_a']} a {t['por_milhao_b']}).

- Taxa de clique somando todos os testes, sem comparar dentro de cada teste: {t['taxa_pergunta']} nas versões em pergunta, {t['taxa_outras']} nas outras. Essa soma mistura testes diferentes; o efeito acima vem da comparação dentro de cada teste.
- Divisão do tráfego: {t['srm_reprovados']} de {t['srm_checados']} testes reprovaram ({t['srm_pct']}). No período com problema conhecido, {t['srm_periodo_pct']}; fora dele, {t['srm_fora_pct']}. {t['srm_dos_reprovados_no_periodo']} dos reprovados estão nesse período.
- Versões repetidas (mesmo título e imagem no mesmo teste): {t['repetidas']}. Ids repetidos, impressões zero e cliques acima das impressões: nenhum.
- Amostra: para ver 5% de efeito com taxa de base {t['taxa_base']} são precisos {t['n_versao']} visitantes por versão. A mediana do menor braço de um teste foi {t['mediana_braco']}; testes com amostra suficiente sozinhos: {t['testes_com_amostra']}. A análise combinada tem poder de {t['poder_combinado']}.
- Bootstrap por teste ({t['boot_reamostras']} reamostras de testes inteiros, semente fixa): IC 95% de {t['boot_ic_baixo']} a {t['boot_ic_alto']}, ou de {t['boot_milhao_a']} a {t['boot_milhao_b']} cliques a menos por milhão de impressões. Mais largo que o de Mantel-Haenszel, porque inclui a variação entre testes, e ainda inteiro abaixo de zero.
- Teste a teste: a versão em pergunta teve taxa de clique maior em {t['pergunta_venceu']} dos {t['testes_analise']} testes ({t['pergunta_venceu_pct']}). Com a mesma perda em todos os testes, o acaso sozinho daria cerca de {t['venceu_acaso']} ({t['venceu_acaso_pct']}; de {t['venceu_acaso_baixo']} a {t['venceu_acaso_alto']} em 95% das simulações). A maior parte dessas vitórias é ruído de testes pequenos; as cerca de {t['venceu_alem_do_acaso']} a mais indicam que o efeito varia entre testes.
- Sensibilidade (todos os {t['sens_testes']} testes, sem limpeza): {t['sens_lift']} (IC 95%: {t['sens_ic_baixo']} a {t['sens_ic_alto']}). A decisão não muda.
- Segmentos (correção de Holm): {t['segs_abaixo']} de {t['segs_total']} ficam com o intervalo inteiro abaixo de zero e significativos depois da correção. Efeito por segmento vai de {t['seg_min']} a {t['seg_max']}.
"""
    (RES / "conclusoes.md").write_text(texto, encoding="utf-8")


def gerar_painel(n, por_mes, principal):
    t = textos(n)
    # premissas dos textos fixos do painel e do README: se mudarem, os textos precisam ser revistos
    if (n["decisao"] != "não lançar" or n["decisao_sensibilidade"] != "não lançar"
            or t["segs_abaixo"] != t["segs_total"] or n["poder"]["testes_com_amostra"] != 0
            or n["bootstrap"]["lift_ic_alto_pct"] >= 0
            or n["por_teste"]["testes_pergunta_venceu"] <= n["por_teste"]["esperado_alto"]
            or not n["por_teste"]["esperado_por_acaso"] > n["por_teste"]["testes_pergunta_venceu"] / 2):
        raise SystemExit("O resultado mudou: revisar os textos do painel e do README.")
    dados = {
        "n": n,
        "t": t,
        "mes": por_mes.to_dict(orient="records"),
    }
    html = (PASTA / "painel_modelo.html").read_text(encoding="utf-8")
    for k, v in t.items():
        html = html.replace("{{" + k + "}}", str(v))
    html = html.replace("__DADOS__", json.dumps(dados, ensure_ascii=False, default=float).replace("</", "<\\/"))
    if "{{" in html:
        raise SystemExit("Sobrou marcador sem valor no painel.")
    (PASTA / "painel.html").write_text(html, encoding="utf-8")


def main():
    RES.mkdir(exist_ok=True)
    GRAF.mkdir(exist_ok=True)
    baixar()
    con = montar_banco()

    # 1) tabela do teste e checagens
    rodar_sql(con, "01_tabela_do_teste.sql")
    checagens = rodar_sql(con, "02_checagens_qualidade.sql")
    checagens.to_csv(RES / "02_checagens_qualidade.csv", index=False)
    chk = dict(zip(checagens["checagem"], checagens["quantidade"]))
    if chk["impressoes_zero"] or chk["cliques_maior_que_impressoes"] or chk["id_de_versao_repetido"]:
        raise SystemExit("Valores impossíveis ou ids repetidos: conferir a base antes de seguir.")

    # 2) divisão do tráfego: qui-quadrado no SQL, p-valor aqui
    srm = rodar_sql(con, "03_divisao_do_trafego.sql")
    srm["p_valor"] = stats.chi2.sf(srm["qui_quadrado"], srm["versoes"] - 1)
    srm["reprovado"] = srm["p_valor"] < LIMIAR_DIVISAO
    srm["periodo_com_problema"] = (srm["inicio"] >= "2013-06-25") & (srm["inicio"] < "2014-01-11")
    srm.to_sql("srm", con, index=False, if_exists="replace")
    srm.to_csv(RES / "03_divisao_do_trafego.csv", index=False)
    por_mes = rodar_sql(con, "04_divisao_por_mes.sql")
    por_mes.to_csv(RES / "04_divisao_por_mes.csv", index=False)

    dentro = srm[srm["periodo_com_problema"]]
    fora = srm[~srm["periodo_com_problema"]]
    srm_resumo = {
        "testes_checados": int(len(srm)),
        "reprovados": int(srm["reprovado"].sum()),
        "pct_reprovados": 100 * srm["reprovado"].mean(),
        "pct_reprovados_periodo_problema": 100 * dentro["reprovado"].mean(),
        "pct_reprovados_fora_periodo": 100 * fora["reprovado"].mean(),
        "testes_periodo_problema": int(len(dentro)),
        "reprovados_periodo_problema": int(dentro["reprovado"].sum()),
        "reprovados_fora_periodo": int(fora["reprovado"].sum()),
        "pct_dos_reprovados_no_periodo": 100 * dentro["reprovado"].sum() / srm["reprovado"].sum(),
    }
    pico = por_mes.loc[por_mes["pct_reprovados"].idxmax()]
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
             "setembro", "outubro", "novembro", "dezembro"]
    srm_resumo["mes_pico"] = f"{meses[int(pico['mes'][5:]) - 1]} de {pico['mes'][:4]}"
    srm_resumo["pct_reprovados_mes_pico"] = float(pico["pct_reprovados"])
    # premissa dos textos: a checagem acha sozinha o período com problema
    if not srm_resumo["pct_reprovados_periodo_problema"] > 5 * srm_resumo["pct_reprovados_fora_periodo"]:
        raise SystemExit("A checagem de divisão não destacou o período com problema: revisar os textos.")

    # 3) braços por teste e funil
    bracos = rodar_sql(con, "05_bracos_por_teste.sql")
    bracos.to_csv(RES / "05_bracos_por_teste.csv", index=False)
    funil = rodar_sql(con, "06_funil_da_amostra.sql")
    funil.to_csv(RES / "06_funil_da_amostra.csv", index=False)

    principal = bracos[bracos["entra_na_analise"] == 1]
    r = mantel_haenszel(principal)
    decisao, motivo = decidir(r)
    sens = mantel_haenszel(bracos)
    decisao_sens, _ = decidir(sens)
    boot = bootstrap_por_teste(principal)
    if abs(boot["lift_pct"] - r["lift_pct"]) > 1e-9:
        raise SystemExit("O bootstrap não reproduz a estimativa de Mantel-Haenszel.")
    pd.DataFrame([boot]).to_csv(RES / "10_bootstrap.csv", index=False)
    venceu = (principal["cliques_pergunta"] / principal["impressoes_pergunta"]
              > principal["cliques_outras"] / principal["impressoes_outras"])
    por_teste = {"testes": int(len(principal)), "testes_pergunta_venceu": int(venceu.sum()),
                 "pct_pergunta_venceu": float(100 * venceu.mean()),
                 **vitorias_por_acaso(principal, 1 + r["lift_pct"] / 100)}
    por_teste["alem_do_acaso"] = por_teste["testes_pergunta_venceu"] - por_teste["esperado_por_acaso"]

    # 4) tamanho de amostra e poder
    taxa_base = r["cliques_outras"] / r["impressoes_outras"]
    n_versao = amostra_por_versao(taxa_base, MENOR_EFEITO)
    braco_menor = principal[["impressoes_pergunta", "impressoes_outras"]].min(axis=1)
    testes_com_amostra = int((braco_menor >= n_versao).sum())
    z = stats.norm.ppf(1 - ALFA / 2)
    poder_combinado = stats.norm.cdf(abs(math.log(1 + MENOR_EFEITO)) / r["ep_log_rr"] - z)
    poder_tbl = pd.DataFrame({
        "teste": principal["teste"],
        "impressoes_menor_braco": braco_menor,
        "tem_amostra_para_5pct": braco_menor >= n_versao,
    })
    poder_tbl.to_csv(RES / "07_poder_por_teste.csv", index=False)
    poder = {
        "taxa_base_pct": 100 * taxa_base,
        "menor_efeito_pct": 100 * MENOR_EFEITO,
        "alfa": ALFA,
        "poder": PODER,
        "amostra_por_versao": n_versao,
        "mediana_menor_braco": float(braco_menor.median()),
        "testes_com_amostra": testes_com_amostra,
        "pct_testes_com_amostra": 100 * testes_com_amostra / len(principal),
        "poder_analise_combinada_pct": 100 * poder_combinado,
    }

    # 5) segmentos (exploratórios) com correção de Holm
    segs = []
    for coluna, nome in [("ano", "Ano"), ("tipo_de_teste", "Tipo de teste")]:
        for valor, g in principal.groupby(coluna):
            s = mantel_haenszel(g)
            segs.append({"grupo": nome, "segmento": str(valor), **s})
    segs = pd.DataFrame(segs)
    segs["p_holm"] = multipletests(segs["p_valor"], alpha=ALFA, method="holm")[1]
    segs["significativo_apos_holm"] = segs["p_holm"] < ALFA
    segs.to_csv(RES / "08_segmentos.csv", index=False)

    resultado = pd.DataFrame([
        {"analise": "principal (testes limpos)", "decisao": decisao, **r},
        {"analise": "sensibilidade (todos os testes)", "decisao": decisao_sens, **sens},
    ])
    resultado.to_csv(RES / "09_resultado.csv", index=False)

    # ganho ou perda em números: cliques a cada 1 milhão de impressões
    por_milhao = {k: v * 1000 for k, v in [("centro", r["dif_por_mil"]),
                                             ("baixo", r["dif_ic_baixo_por_mil"]),
                                             ("alto", r["dif_ic_alto_por_mil"])]}

    numeros = {
        "base": {"versoes": int(chk["versoes_na_base"]), "testes": int(chk["testes_na_base"]),
                 "versoes_pergunta": int(chk["versoes_com_titulo_pergunta"]),
                 "pct_versoes_pergunta": 100 * chk["versoes_com_titulo_pergunta"] / chk["versoes_na_base"],
                 "inicio": str(srm["inicio"].min())[:10], "fim": str(srm["inicio"].max())[:10]},
        "checagens": {k: int(v) for k, v in chk.items()},
        "divisao_trafego": srm_resumo,
        "funil": funil.astype(object).where(funil.notna(), None).to_dict(orient="records"),
        "resultado": r,
        "decisao": decisao,
        "motivo": motivo,
        "cliques_por_milhao": por_milhao,
        "bootstrap": boot,
        "por_teste": por_teste,
        "sensibilidade": sens,
        "decisao_sensibilidade": decisao_sens,
        "poder": poder,
        "segmentos": segs[["grupo", "segmento", "testes", "lift_pct", "lift_ic_baixo_pct",
                           "lift_ic_alto_pct", "p_valor", "p_holm", "significativo_apos_holm"]
                          ].to_dict(orient="records"),
    }
    with open(RES / "numeros.json", "w", encoding="utf-8") as f:
        json.dump(numeros, f, ensure_ascii=False, indent=2, default=float)

    graficos(numeros, por_mes)
    escrever_conclusoes(numeros)
    gerar_painel(numeros, por_mes, principal)
    con.close()
    print(json.dumps({k: numeros[k] for k in ["decisao", "motivo", "resultado", "poder",
                                               "divisao_trafego", "cliques_por_milhao"]},
                     ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
