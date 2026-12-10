# Teste A/B do jeito certo: da pergunta à decisão

[English version](README.en.md)

**Pergunta de negócio:** vale virar regra da redação escrever o título em forma de pergunta para ganhar cliques?

**Decisão: não lançar.** Em 2.557 testes A/B reais de títulos, o título em pergunta teve **−10,7% de cliques** (intervalo de confiança de 95%: −11,3% a −10,0%). Adotada como regra, a pergunta custaria cerca de **1.139 cliques a cada 1 milhão de impressões**.

**[Abrir o painel com a calculadora de amostra](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)**

[![Painel do teste A/B no computador e no celular: título em pergunta teve −10,7% de cliques, decisão de não lançar](img/capa.png)](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)

O projeto segue o processo de uma equipe de experimentação: hipótese e regra de decisão escritas antes de abrir os dados ([PLANO-DO-TESTE.md](PLANO-DO-TESTE.md)), checagem de qualidade antes do resultado, tamanho de amostra, resultado com intervalo de confiança, segmentos com correção para múltiplas comparações e a decisão em uma frase.

![Efeito do título em pergunta com intervalo de confiança, na análise principal e por segmento](graficos/resultado_ic.png)

## O que achei

1. **A checagem de qualidade achou sozinha um defeito real.** Em 3.530 de 22.741 testes (15,5%) as versões não receberam tráfego parecido (sample ratio mismatch). Entre junho de 2013 e janeiro de 2014, 70,1% dos testes reprovaram; fora desse período, 0,5%. Os autores da base confirmam que a randomização do site falhou nessas datas. Esses testes saem da análise.
2. **A pergunta perde cliques.** Taxa de clique de 0,98% nas versões em pergunta, contra 1,05% nas outras versões do mesmo teste. O p-valor é menor que 0,001, mas o que decide é o intervalo: −11,3% a −10,0%, inteiro abaixo de zero.
3. **Nenhum teste sozinho tinha amostra para isso.** Com taxa de base de 1,05%, ver uma diferença de 5% pede 608.220 visitantes por versão. O teste típico tinha 3.606 no menor braço. Só juntando os testes dá para responder, e a análise combinada tem poder de mais de 99%.
4. **O resultado se repete nos segmentos.** Por ano (2013, 2014, 2015) e por tipo de teste (só o título muda, ou título e imagem), o efeito vai de −13,2% a −8,5%, todos abaixo de zero depois da correção de Holm.
5. **A limpeza não muda a decisão aqui.** Com todos os 3.222 testes, sem tirar os problemáticos, o efeito fica em −11,0% (−11,5% a −10,5%). Era preciso fazer a conta para saber.

![Testes reprovados na divisão do tráfego por mês](graficos/divisao_por_mes.png)

## O que eu faria com isso

- **Não adotar a pergunta como regra de redação.** Pela regra combinada antes, intervalo inteiro abaixo de zero significa "não lançar".
- **Não proibir a pergunta.** O número é uma média; um título específico ainda pode ser testado.
- **Checar a divisão do tráfego em todo teste, antes de olhar o resultado.** Uma checagem automática teria avisado a equipe em junho de 2013.
- **Não decidir regras com um teste só.** Com 3.606 visitantes no menor braço (o típico), um teste não vê diferenças de 5%. Para regras gerais, juntar testes parecidos.

## Dados

- **Fonte:** [Upworthy Research Archive](https://osf.io/jd64p/), arquivo de testes A/B de títulos do site Upworthy, publicado pela Cornell University. Artigo: Matias, J. N.; Munger, K.; Aubin Le Quere, M.; Ebersole, C. (2021). *The Upworthy Research Archive, a time series of 32,487 experiments in U.S. media*. Scientific Data, 8, 195. DOI [10.1038/s41597-021-00934-7](https://doi.org/10.1038/s41597-021-00934-7).
- **Licença:** [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), conforme a página do projeto no OSF e a [página do arquivo](https://upworthy.natematias.com/) (conferidas em 10/12/2026).
- **Arquivo usado:** `upworthy-archive-confirmatory-packages-03.12.2020.csv` (o conjunto que os autores separaram para testar hipóteses definidas antes). 105.551 versões de 22.743 testes, criados de 24/01/2013 a 30/04/2015.
- **Cada linha:** uma versão (título + imagem) de um teste, com impressões e cliques. O site sorteava qual versão cada visitante via.
- A base bruta (66 MB) é baixada pelo script e não vai para o repositório. Ficam só os resultados agregados.

## Como foi feito

1. **Plano antes dos dados** ([PLANO-DO-TESTE.md](PLANO-DO-TESTE.md)): hipótese, uma métrica (taxa de clique), menor efeito que importa (5%), regra de decisão com três saídas e os segmentos. As constantes ficam no topo do `analise.py`.
2. **SQL (SQLite), 6 consultas comentadas** em [`sql/`](sql/):
   - `01_tabela_do_teste.sql`: monta a tabela do teste e marca os títulos em pergunta
   - `02_checagens_qualidade.sql`: duplicados, valores impossíveis, testes no período com problema
   - `03_divisao_do_trafego.sql`: qui-quadrado da divisão do tráfego por teste
   - `04_divisao_por_mes.sql`: testes reprovados por mês, com total acumulado
   - `05_bracos_por_teste.sql`: os dois braços (pergunta x outras) de cada teste, com os segmentos
   - `06_funil_da_amostra.sql`: de onde saem os testes da análise
3. **Python (scipy e statsmodels):** p-valor da divisão do tráfego, combinação dos testes por Mantel-Haenszel, intervalo de confiança, poder, correção de Holm.
4. **Painel** (`painel.html`) gerado pelo script, com a calculadora de amostra e duração.

Trecho com função de janela (`sql/01_tabela_do_teste.sql`): cada versão recebe o contexto do seu teste sem perder a linha.

```sql
SELECT
    l.*,
    COUNT(*)        OVER (PARTITION BY teste)                AS versoes_no_teste,
    SUM(impressoes) OVER (PARTITION BY teste)                AS impressoes_do_teste,
    MIN(criada_em)  OVER (PARTITION BY teste)                AS inicio_do_teste,
    ROW_NUMBER()    OVER (PARTITION BY teste, titulo, imagem
                          ORDER BY id_versao)                AS ordem_repeticao
FROM limpa AS l;
```

Trecho com CTE (`sql/03_divisao_do_trafego.sql`): o valor esperado de cada versão e o qui-quadrado da divisão.

```sql
WITH esperado AS (
    SELECT teste, inicio_do_teste, versoes_no_teste, impressoes,
           impressoes_do_teste * 1.0 / versoes_no_teste AS impressoes_esperadas
    FROM versoes
    WHERE versoes_no_teste >= 2
)
SELECT teste,
       MAX(versoes_no_teste) AS versoes,
       SUM((impressoes - impressoes_esperadas) * (impressoes - impressoes_esperadas)
           / impressoes_esperadas) AS qui_quadrado
FROM esperado
GROUP BY teste;
```

## A estatística em português simples

- **Divisão do tráfego:** se o sorteio é justo, as versões de um teste recebem números parecidos de visitantes. O qui-quadrado mede o quanto a divisão real fugiu disso. Reprovado se p < 0,001, ou seja, se uma divisão tão torta aparecesse menos de 1 vez em 1.000 por acaso.
- **Comparação dentro de cada teste:** cada teste é comparado com ele mesmo (pergunta contra as outras versões do mesmo teste) e os testes são somados com peso pelo tamanho (Mantel-Haenszel). Assim um teste de muito tráfego, ou de um mês bom, não puxa o resultado sozinho.
- **Intervalo de confiança:** a faixa onde o efeito real deve estar. Aqui vai de −11,3% a −10,0%. Por isso dá para dizer o tamanho da perda, não só que ela existe (o que o p-valor diz).
- **Correção de Holm:** com 5 segmentos, a chance de um deles dar "significativo" por acaso cresce. A correção deixa a régua mais exigente para cada um.
- **Tamanho de amostra:** fórmula da aproximação normal, a mesma da calculadora do painel. O script confere o número com o statsmodels.

## Limitações

- A base tem só totais por versão. **Não dá para checar usuário nos dois grupos** nem separar por aparelho ou país.
- Os títulos em pergunta foram escritos por editores e diferem das outras versões em mais do que o "?". O efeito medido é o das perguntas como a equipe escrevia, não de qualquer pergunta.
- 15.396 versões repetem título e imagem dentro do mesmo teste. Para o visitante são iguais; cada uma recebeu seu próprio sorteio, então ficam.
- Os dados são de 2013 a 2015, de um site de notícias e causas. Outro público e outra época podem reagir diferente.
- A taxa de base da calculadora (1,05%) é deste estudo; para outro site, troque pelos seus números.

## Como rodar

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe analise.py
```

O script baixa a base do OSF (cerca de 66 MB) para `dados/`, monta o banco SQLite, roda as consultas e gera `resultados/`, `graficos/` e `painel.html`. Ele para com erro se a base mudar de tamanho ou se uma premissa dos textos deixar de valer (por exemplo, a decisão).

As imagens de prévia (capa deste README, `og.png` da prévia do link e a imagem do post) saem do painel de verdade: `previews/gerar_previews.py` abre o `painel.html` no navegador com Playwright, confere em 1440, 390 e 360 px (sem erro no console, sem rolagem lateral, números iguais ao `numeros.json`) e monta as imagens com as telas. Precisa do pacote `playwright`, que não faz parte da análise.

Para baixar a base à mão:

```powershell
curl.exe -L -o dados\upworthy-confirmatory.csv https://osf.io/download/vy8mj/
```

## Ferramentas

SQL (SQLite), Python, pandas, scipy, statsmodels, matplotlib, HTML, CSS e JavaScript.
