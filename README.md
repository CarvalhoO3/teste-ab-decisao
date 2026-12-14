# Título em pergunta perde cliques: memorando de um teste A/B

[English version](README.en.md) · [Painel com a régua de decisão e a calculadora de amostra](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)

```text
Para:     editoria de uma redação que testa títulos
De:       Luan Carvalho
Assunto:  vale virar regra escrever o título em forma de pergunta?
Base:     2.557 testes A/B reais de títulos do Upworthy, 2013 a 2015
```

## Decisão: não lançar

Nos 2.557 testes que passaram nas checagens, o título em forma de pergunta teve **−10,7% de cliques** em relação às outras versões do mesmo teste. O intervalo de 95% que uso para decidir sorteia testes inteiros (bootstrap com 4.000 reamostras) e vai de −12,2% a −9,1%, inteiro abaixo de zero. O intervalo de Mantel-Haenszel previsto no plano dá −11,3% a −10,0%; ele é estreito demais (explico abaixo), e a decisão é a mesma pelos dois. Como regra da casa, a pergunta custaria cerca de 1.139 cliques a cada 1 milhão de impressões (entre 965 e 1.307, também sorteando testes).

A regra de decisão foi escrita antes de eu abrir os dados, em [PLANO-DO-TESTE.md](PLANO-DO-TESTE.md): intervalo inteiro abaixo de zero significa não lançar.

[![Painel no computador e no celular: título em pergunta teve −10,7% de cliques, decisão de não lançar](img/capa.png)](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)

## Por que confio no número

Antes de olhar o resultado, conferi se cada teste dividiu o tráfego de forma justa (a checagem de *sample ratio mismatch*). 3.530 de 22.741 testes reprovaram (15,5%). Quase todos caíram num período só: entre 25/06/2013 e 10/01/2014 reprovaram 70,1% dos testes, e fora dele 0,5%. Os autores da base avisam que a randomização do site falhou nessas datas. A checagem achou o defeito sem eu dizer onde procurar, e esses testes saíram da análise.

![Testes reprovados na divisão do tráfego por mês](graficos/divisao_por_mes.png)

A comparação é feita dentro de cada teste: versões em pergunta contra as outras versões do mesmo teste, sorteadas para o mesmo público no mesmo período. Os testes são combinados pelo método de Mantel-Haenszel, que só compara versões dentro do mesmo teste e nunca mistura um teste com outro. Cada teste pesa conforme o tamanho, então teste maior pesa mais. Somar todas as impressões e cliques de uma vez misturaria testes de públicos e épocas diferentes e daria uma comparação injusta.

Se eu não tivesse limpado nada, usando todos os 3.222 testes que têm os dois tipos de título, o efeito seria −11,0% (−11,5% a −10,5%). A decisão seria a mesma, e só deu para saber disso fazendo a conta.

Por ano (2013, 2014, 2015) e por tipo de teste (só o título muda, ou título e imagem mudam), o efeito vai de −13,2% a −8,5%. Os 5 segmentos ficam abaixo de zero depois da correção de Holm para comparações múltiplas.

![Efeito do título em pergunta com intervalo de confiança, na análise principal e por segmento](graficos/resultado_ic.png)

## A consulta que monta cada teste

Tudo começa em [`sql/01_tabela_do_teste.sql`](sql/01_tabela_do_teste.sql), que roda no SQLite dentro do `analise.py`. A CTE limpa os nomes e marca os títulos em pergunta. As funções de janela trazem para cada versão o contexto do teste dela (quantas versões, total de impressões, data de início) sem agrupar as linhas, e o `ROW_NUMBER` acha versões repetidas e ids duplicados.

```sql
CREATE TABLE versoes AS
WITH limpa AS (
    SELECT
        idx                                   AS id_versao,
        clickability_test_id                  AS teste,
        created_at                            AS criada_em,
        headline                              AS titulo,
        COALESCE(eyecatcher_id, '(sem id)')   AS imagem,
        impressions                           AS impressoes,
        clicks                                AS cliques,
        -- pergunta = o título termina com "?" (ignorando aspas e espaços no fim)
        CASE WHEN substr(rtrim(trim(headline), '"''’” '), -1) = '?' THEN 1 ELSE 0 END AS pergunta
    FROM bruta
)
SELECT
    l.*,
    COUNT(*)        OVER (PARTITION BY teste)                AS versoes_no_teste,
    SUM(impressoes) OVER (PARTITION BY teste)                AS impressoes_do_teste,
    MIN(criada_em)  OVER (PARTITION BY teste)                AS inicio_do_teste,
    ROW_NUMBER()    OVER (PARTITION BY teste, titulo, imagem
                          ORDER BY id_versao)                AS ordem_repeticao,
    ROW_NUMBER()    OVER (PARTITION BY id_versao
                          ORDER BY teste)                    AS ordem_id
FROM limpa AS l;
```

As outras cinco consultas usam essa tabela: checagens de qualidade (`02`), qui-quadrado da divisão do tráfego por teste (`03`), reprovados por mês com total acumulado em janela (`04`), os dois braços de cada teste (`05`) e o funil da amostra com `FIRST_VALUE` e `LAG` (`06`).

## A estatística, passo a passo

1. Divisão do tráfego: qui-quadrado por teste (a soma sai do SQL, o p-valor do scipy). Reprovado se p < 0,001.
2. Efeito: razão de taxas de Mantel-Haenszel entre os testes, intervalo de 95% pela variância de Greenland-Robins, p-valor pelo teste de Cochran-Mantel-Haenszel do statsmodels (menor que 0,001).
3. Conferência do intervalo: bootstrap percentil que sorteia testes inteiros com reposição, 4.000 vezes, com semente fixa. Ele inclui a variação de um teste para outro, que o intervalo de Mantel-Haenszel ignora.
4. Tamanho de amostra: com taxa de base de 1,05%, ver 5% de diferença com poder de 80% pede 608.220 visitantes por versão. O menor braço de um teste típico tinha 3.606, e nenhum teste tinha amostra suficiente sozinho. Somados, os testes dão à análise poder de mais de 99%.
5. Segmentos: 5 comparações exploratórias com correção de Holm.

## Decisões que tomei no caminho

Escrevi o plano antes de baixar a base porque, com milhares de testes e várias métricas possíveis, eu acharia algum "vencedor" se procurasse depois. Fixei uma métrica (taxa de clique), um menor efeito que importa (5%) e três saídas possíveis.

Usei só o conjunto confirmatório do arquivo. Os autores separaram esse conjunto para quem chega com a hipótese pronta, e deixei o exploratório de fora para não cair na tentação de ajustar a hipótese depois.

Mantive as 15.396 versões que repetem título e imagem dentro do mesmo teste. Para o visitante elas são iguais, mas cada uma recebeu seu próprio sorteio, e tirá-las mudaria a divisão do tráfego que eu estava checando.

Uma checagem do plano não deu para fazer: ver se algum visitante caiu nos dois grupos. A base tem só totais por versão, sem dado de pessoa. Deixei isso escrito no plano e no painel em vez de fingir que foi checado.

O intervalo que eu publiquei primeiro (−11,3% a −10,0%, o de Mantel-Haenszel previsto no plano) era estreito demais para o que ele pretendia dizer. Ele trata cada impressão como independente e supõe o mesmo efeito em todos os testes. Quando refiz a conta sorteando testes inteiros, a largura mais que dobrou. A decisão continuou a mesma; agora o intervalo que decide é o do bootstrap, e o de Mantel-Haenszel aparece ao lado.

Eu também não proibiria a pergunta. Em 920 dos 2.557 testes (36,0%) a versão em pergunta teve taxa de clique maior, mas boa parte disso é ruído: com braços desse tamanho, se a perda fosse a mesma em todos os testes, o acaso sozinho daria cerca de 699 testes (27,3%; de 656 a 743 em 95% das 2.000 simulações). As cerca de 221 vitórias a mais indicam que o efeito varia de um teste para outro, sem dizer em quais títulos a pergunta vai bem.

## Onde este memorando pode estar errado

- "Pergunta" aqui é o título que termina com "?". Os editores escreveram essas versões, que mudam em mais coisas além do ponto de interrogação. O efeito vale para as perguntas como aquela equipe escrevia.
- Os dados são de 2013 a 2015, de um site de notícias e causas sociais nos Estados Unidos. Outro público e outra época podem reagir de outro jeito.
- A métrica é clique. Não há dado de tempo de leitura nem de compartilhamento, então um título que perde clique pode ganhar em algo que esta base não mede.
- A taxa de base da calculadora do painel (1,05%) é deste estudo. Para outro site, troque pelos seus números.

## O que eu faria a seguir

Rodaria a mesma análise no conjunto de reserva do arquivo, que os autores guardaram para replicação. Depois mediria a variação entre testes com um modelo de efeitos aleatórios, para saber em que tipo de título a pergunta perde mais. Numa redação de verdade, a primeira coisa seria colocar a checagem de divisão do tráfego como alarme automático em todo teste novo.

## Reproduzir

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -I analise.py
```

O script baixa a base do OSF para `dados/` (fora do Git), monta o banco SQLite, roda as 6 consultas de `sql/`, faz a estatística e gera `resultados/`, `graficos/` e `painel.html`. Rodado duas vezes, ele dá arquivos idênticos (o bootstrap usa semente fixa). Ele também para com erro se a base mudar de tamanho ou se o resultado mudar a ponto de deixar os textos do painel errados.

`conferir_textos.py` procura cada número deste README, da versão em inglês e do painel (texto visível, `alt` e `aria-label`) em `numeros.json` e nas tabelas resumidas de `resultados/`, no arredondamento em que foi escrito. Ele pega número que não sai de lugar nenhum, mas não confere se o número está na frase certa, e deixa passar inteiros até 10 e uma lista curta de valores fixos (parâmetros do plano, anos, larguras de tela). `previews/gerar_previews.py` abre o painel com Playwright em 1440, 390 e 360 px, confere console e rolagem lateral e gera as imagens de prévia.

## Fonte e licenças

Dados: [Upworthy Research Archive](https://osf.io/jd64p/), arquivo `upworthy-archive-confirmatory-packages-03.12.2020.csv`. Matias, J. N.; Munger, K.; Aubin Le Quere, M.; Ebersole, C. (2021). *The Upworthy Research Archive, a time series of 32,487 experiments in U.S. media*. Scientific Data, 8, 195. DOI [10.1038/s41597-021-00934-7](https://doi.org/10.1038/s41597-021-00934-7). Licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), conferida na API do OSF em 14/12/2026. A análise usa dados históricos públicos e não tem relação com a Upworthy.

Código: licença [MIT](LICENSE).

Ferramentas: SQL (SQLite), Python, pandas, scipy, statsmodels, matplotlib, HTML, CSS e JavaScript.
