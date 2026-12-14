"""Confere que todo número dos textos sai dos arquivos de resultados/.

Lê README.md, README.en.md, painel.html (texto visível, alt, aria-label e title) e, se existir,
linkedin.txt.
Cada número encontrado precisa bater, no arredondamento em que foi escrito, com algum valor
de resultados/numeros.json ou das tabelas resumidas de resultados/. Ficam de fora só os
parâmetros do plano e números que não são dados (anos, 95% de confiança, larguras de tela).
Limite: confere que o número existe em resultados/, não que está na frase certa.
Rode depois do analise.py:  .venv\\Scripts\\python.exe -I conferir_textos.py
"""
import csv
import html
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
RES = RAIZ / "resultados"
TABELAS = ["02_checagens_qualidade.csv", "04_divisao_por_mes.csv", "06_funil_da_amostra.csv",
           "08_segmentos.csv", "09_resultado.csv", "10_bootstrap.csv"]
# colunas que nenhum texto cita e que só servem para deixar número errado passar por acaso
IGNORAR = {"reprovados_acumulados"}

# parâmetros do plano e números que não são resultado (conferidos à mão uma vez)
FIXOS = {0.001, 5, 80, 90, 95, 99, 2013, 2014, 2015, 2021, 1440, 390, 360,
         25}  # 25: dia de início do período com falha, escrito por extenso no README em inglês


def valores():
    vistos = set()

    def guardar(x):
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            vistos.add(float(x))
        elif isinstance(x, dict):
            for v in x.values():
                guardar(v)
        elif isinstance(x, list):
            for v in x:
                guardar(v)
        elif isinstance(x, str):
            try:
                vistos.add(float(x))
            except ValueError:
                pass

    guardar(json.loads((RES / "numeros.json").read_text(encoding="utf-8")))
    for nome in TABELAS:
        with open(RES / nome, encoding="utf-8") as f:
            for linha in csv.DictReader(f):
                guardar([v for k, v in linha.items() if k not in IGNORAR])
    return vistos


def bate(num, casas, vistos):
    if num <= 10 and casas == 0 or num in FIXOS:
        return True
    return any(round(abs(v), casas) == num for v in vistos)


def numeros_do_texto(texto, lingua):
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)        # blocos de código
    texto = re.sub(r"`[^`]*`", " ", texto)                        # código na linha
    texto = re.sub(r"\]\([^)]*\)", "]", texto)                    # destino dos links
    texto = re.sub(r"https?://\S+", " ", texto)
    texto = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{4}-\d{2}-\d{2}\b", " ", texto)  # datas
    texto = re.sub(r"10\.1038/\S+|\b\d+, \d+\b(?=\.)", " ", texto)  # DOI e volume da revista
    texto = re.sub(r"\*The Upworthy Research Archive[^*]*\*", " ", texto)  # título do artigo
    if lingua == "pt":
        padrao, milhar, decimal = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?", ".", ","
    else:
        padrao, milhar, decimal = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", ",", "."
    for m in re.finditer(padrao, texto):
        bruto = m.group(0)
        limpo = bruto.replace(milhar, "").replace(decimal, ".")
        casas = len(limpo.split(".")[1]) if "." in limpo else 0
        yield bruto, float(limpo), casas


def texto_do_painel():
    h = (RAIZ / "painel.html").read_text(encoding="utf-8")
    h = re.sub(r"<(script|style|head)\b.*?</\1>", " ", h, flags=re.S)
    atributos = re.findall(r'\b(?:alt|aria-label|title)="([^"]*)"', h)
    return html.unescape(re.sub(r"<[^>]+>", " ", h) + " \n" + " \n".join(atributos))


def main():
    vistos = valores()
    alvos = [("README.md", "pt", (RAIZ / "README.md").read_text(encoding="utf-8")),
             ("README.en.md", "en", (RAIZ / "README.en.md").read_text(encoding="utf-8")),
             ("painel.html", "pt", texto_do_painel())]
    if (RAIZ / "linkedin.txt").exists():
        alvos.append(("linkedin.txt", "pt", (RAIZ / "linkedin.txt").read_text(encoding="utf-8")))
    falhas, total = [], 0
    for nome, lingua, texto in alvos:
        for bruto, num, casas in numeros_do_texto(texto, lingua):
            total += 1
            if not bate(num, casas, vistos):
                falhas.append(f"{nome}: {bruto}")
    if falhas:
        print("Números sem origem em resultados/:")
        print("\n".join(sorted(set(falhas))))
        sys.exit(1)
    print(f"{total} números conferidos em {len(alvos)} arquivos: todos saem de resultados/.")


if __name__ == "__main__":
    main()
