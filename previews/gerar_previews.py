"""Confere o painel num navegador de verdade e gera as prévias com as telas reais dele.

1. Serve a pasta do projeto e abre painel.html em 1440, 390 e 360 px: sem erro no console,
   sem rolagem lateral, régua de decisão montada e calculadora respondendo.
2. Confere que os números do painel batem com resultados/numeros.json (para se algo mudar).
3. Tira os prints de conferência em prints/<pasta> (padrão: prints/depois).
4. Tira as telas do painel (computador e celular) e monta, a partir de previews/composicao.html:
   - linkedin-imagem.png  1080 x 1350 (post; fica fora do git)
   - og.png               1200 x 630  (prévia do link, ligada no <head> do painel)
   - img/capa.png e img/capa-en.png   (topo do README.md e do README.en.md)

Uso (depois do analise.py; precisa de playwright, que não faz parte da análise):
    ..\\.venv\\Scripts\\python.exe previews\\gerar_previews.py [pasta-dos-prints]
"""
import json
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
PREV = RAIZ / "previews"
TELAS = PREV / "telas"          # telas e composições intermediárias (fora do git)
PRINTS = RAIZ / "prints" / (sys.argv[1] if len(sys.argv) > 1 else "depois")


class Quieto(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def numero(x, casas, lingua):
    s = f"{x:,.{casas}f}"
    if lingua == "pt":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return s.replace("-", "−")


def textos(n, lingua):
    r, d, b = n["resultado"], n["divisao_trafego"], n["bootstrap"]
    pct = lambda x: numero(x, 1, lingua) + "%"  # noqa: E731
    if lingua == "pt":
        return {
            "lang": "pt-BR", "autor": "Luan Carvalho", "projeto": "Teste A/B do jeito certo",
            "pergunta": "Título em pergunta teve",
            "lift": pct(r["lift_pct"]), "sub": "de cliques", "decisao": "Decisão: " + n["decisao"],
            "ic": f"IC 95% sorteando testes: {pct(b['lift_ic_baixo_pct'])} a {pct(b['lift_ic_alto_pct'])} · "
                  f"{numero(r['testes'], 0, lingua)} testes A/B reais do Upworthy",
            "m1": f"Checagem de SRM achou {numero(d['reprovados'], 0, lingua)} testes com sorteio quebrado",
            "m1t": "Um defeito real da base, confirmado pelos autores.",
            "m2": "Calculadora de amostra e duração",
            "m2t": "Visitantes e dias que um teste precisa.",
            "m3": "SQL e Python, plano escrito antes",
            "m3t": "Hipótese e regra de decisão antes de abrir os dados.",
            "rodape": "painel e código abertos",
        }
    return {
        "lang": "en", "autor": "Luan Carvalho", "projeto": "A/B testing done right",
        "pergunta": "Question headlines got",
        "lift": pct(r["lift_pct"]), "sub": "clicks", "decisao": "Decision: don't ship",
        "ic": f"95% CI resampling tests: {pct(b['lift_ic_baixo_pct'])} to {pct(b['lift_ic_alto_pct'])} · "
              f"{numero(r['testes'], 0, lingua)} real Upworthy A/B tests",
        "m1": f"SRM check flagged {numero(d['reprovados'], 0, lingua)} tests with broken randomization",
        "m1t": "A real defect in the dataset, confirmed by its authors.",
        "m2": "Sample size and duration calculator",
        "m2t": "How many visitors and days a test needs.",
        "m3": "SQL and Python, plan written first",
        "m3t": "Hypothesis and decision rule set before opening the data.",
        "rodape": "dashboard and code are open",
    }


def conferir_numeros(n):
    """Os números do painel gerado têm de ser os mesmos do numeros.json; senão, para."""
    html = (RAIZ / "painel.html").read_text(encoding="utf-8")
    dados = json.loads(re.search(r'<script id="dados" type="application/json">(.*?)</script>', html, re.S)
                       .group(1).replace("<\\/", "</"))
    for chave in ("lift_pct", "lift_ic_baixo_pct", "lift_ic_alto_pct", "testes"):
        if dados["n"]["resultado"][chave] != n["resultado"][chave]:
            raise SystemExit(f"painel.html e numeros.json não batem em {chave}: rode o analise.py de novo.")
    t = textos(n, "pt")
    if dados["t"]["lift"] != t["lift"] or t["lift"] not in html:
        raise SystemExit("O número principal do painel mudou: revisar os textos das prévias.")
    if n["decisao"] != "não lançar":
        raise SystemExit("A decisão mudou: revisar os textos das prévias (inglês incluso).")
    return dados


def rolar_ate_o_fim(pg):
    """Desce a página aos poucos para disparar as animações de entrada antes do print inteiro."""
    altura = pg.evaluate("document.documentElement.scrollHeight")
    for y in range(0, altura, 500):
        pg.evaluate(f"window.scrollTo(0, {y})")
        pg.wait_for_timeout(60)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)


def conferir_pagina(browser, base, n, erros):
    PRINTS.mkdir(parents=True, exist_ok=True)
    for largura, altura in ((1440, 900), (390, 844), (360, 780)):
        pg = browser.new_page(viewport={"width": largura, "height": altura})
        pg.on("console", lambda m, w=largura: erros.append(f"{w}px: {m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e, w=largura: erros.append(f"{w}px: {e}"))
        pg.goto(base + "/painel.html")
        pg.wait_for_load_state("networkidle")
        pg.locator("#regua").scroll_into_view_if_needed()
        pg.wait_for_timeout(1900)
        assert pg.locator("#decisao.viva").count() == 1, f"régua não terminou de montar em {largura}px"
        assert pg.locator("#saidas li.escolhida").get_attribute("data-saida") == n["decisao"], "saída marcada errada"
        assert pg.inner_text("#regua-num") == textos(n, "pt")["lift"], "número da régua diferente"
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"rolagem lateral em {largura}px"
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(PRINTS / f"painel-{largura}-topo.png"))
        # calculadora: muda o efeito e confere que a conta acompanha
        antes = pg.inner_text("#c-n")
        pg.fill("#c-efeito", "10")
        pg.wait_for_timeout(500)
        depois = pg.inner_text("#c-n")
        assert antes != depois and pg.locator("#c-semanas i.cheia").count() >= 1, "calculadora não respondeu"
        pg.locator("#calculadora").scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(PRINTS / f"painel-{largura}-calculadora.png"))
        pg.click("#c-exemplo")
        pg.wait_for_timeout(500)
        assert pg.inner_text("#c-n") == antes, "botão 'usar os números do estudo' não voltou ao valor do estudo"
        rolar_ate_o_fim(pg)
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"rolagem lateral em {largura}px"
        pg.screenshot(path=str(PRINTS / f"painel-{largura}-inteiro.png"), full_page=True)
        pg.close()
    # reduzir movimento: tudo aparece montado, sem esperar
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(base + "/painel.html")
    pg.wait_for_load_state("networkidle")
    pg.wait_for_timeout(150)
    assert pg.locator("#decisao.viva").count() == 1, "com 'reduzir movimento' a régua deveria aparecer pronta"
    pg.screenshot(path=str(PRINTS / "painel-1440-reduzir-movimento.png"))
    ctx.close()


def tirar_telas(browser, base):
    TELAS.mkdir(parents=True, exist_ok=True)
    pg = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1.25)
    pg.goto(base + "/painel.html")
    pg.wait_for_load_state("networkidle")
    pg.wait_for_timeout(1900)
    pg.screenshot(path=str(TELAS / "desktop-topo.png"))
    # a régua inteira (o momento-assinatura) logo abaixo do cabeçalho fixo
    pg.evaluate("window.scrollTo(0, document.getElementById('decisao').getBoundingClientRect().top + scrollY - 96)")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(TELAS / "desktop-regua.png"))
    pg.close()
    pg = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg.goto(base + "/painel.html")
    pg.wait_for_load_state("networkidle")
    pg.evaluate("window.scrollTo(0, document.getElementById('calc').getBoundingClientRect().top + scrollY - 76)")
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(TELAS / "celular.png"))
    pg.close()


def compor(browser, base, modo, lingua, largura, altura, escala, destino):
    html = (PREV / "composicao.html").read_text(encoding="utf-8")
    valores = {"modo": modo, "desktop": "desktop-regua.png" if modo == "post" else "desktop-topo.png", **textos(json.loads((RAIZ / "resultados" / "numeros.json").read_text(encoding="utf-8")), lingua)}
    for k, v in valores.items():
        html = html.replace("{{" + k + "}}", v)
    assert "{{" not in html, "sobrou marcador na composição"
    arq = TELAS / f"composicao-{modo}-{lingua}.html"
    arq.write_text(html.replace('src="telas/', 'src="'), encoding="utf-8")
    pg = browser.new_page(viewport={"width": largura, "height": altura}, device_scale_factor=escala)
    pg.goto(f"{base}/previews/telas/{arq.name}")
    pg.wait_for_load_state("networkidle")
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(200)
    destino.parent.mkdir(parents=True, exist_ok=True)
    pg.screenshot(path=str(destino))
    pg.close()


def main():
    n = json.loads((RAIZ / "resultados" / "numeros.json").read_text(encoding="utf-8"))
    conferir_numeros(n)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quieto, directory=str(RAIZ)))
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    Thread(target=srv.serve_forever, daemon=True).start()
    erros = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        conferir_pagina(browser, base, n, erros)
        tirar_telas(browser, base)
        compor(browser, base, "post", "pt", 1080, 1350, 1, RAIZ / "linkedin-imagem.png")
        compor(browser, base, "og", "pt", 1200, 630, 1, RAIZ / "og.png")
        compor(browser, base, "og", "pt", 1200, 630, 1.5, RAIZ / "img" / "capa.png")
        compor(browser, base, "og", "en", 1200, 630, 1.5, RAIZ / "img" / "capa-en.png")
        browser.close()
    srv.shutdown()
    assert not erros, "erros no console: " + "; ".join(erros)
    print(f"Painel ok em 1440, 390 e 360 px (sem erro no console, sem rolagem lateral). Prints em {PRINTS}.")
    print("Prévias: linkedin-imagem.png, og.png, img/capa.png, img/capa-en.png")


if __name__ == "__main__":
    main()
