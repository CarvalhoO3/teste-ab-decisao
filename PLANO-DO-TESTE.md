# Plano do teste (escrito antes de abrir os dados, em 10/12/2026)

Este arquivo foi escrito antes de baixar a base e antes de rodar qualquer conta de resultado. As regras abaixo não mudaram depois de ver os números. O `analise.py` usa exatamente estes valores (constantes no topo do script).

## A pergunta de negócio

Uma redação testa títulos o tempo todo. A pergunta é se vale virar regra da casa: **escrever o título em forma de pergunta (terminando com "?") traz mais cliques?**

## Hipótese

- **Hipótese:** títulos em forma de pergunta têm taxa de clique diferente dos outros títulos do mesmo teste.
- **Hipótese nula:** a taxa de clique é a mesma; qualquer diferença vista é acaso.
- Teste dos dois lados (a pergunta pode ganhar ou perder), nível de significância de 5%.

## Métrica principal (só uma)

**Taxa de clique = cliques ÷ impressões** de cada versão de título. Métricas secundárias: nenhuma. Decidir com uma métrica só evita escolher depois a que "deu certo".

## Unidade e comparação

- Em cada teste, o site sorteava qual versão (título + imagem) cada visitante via. A comparação é feita **dentro de cada teste**: versões com título em pergunta contra as outras versões do mesmo teste. Entram só os testes que têm os dois tipos.
- Os testes são combinados com pesos pelo tamanho (método de Mantel-Haenszel), para não misturar testes de tráfego muito diferente.

## Base

Arquivo confirmatório do Upworthy Research Archive (o conjunto que os autores separaram para testar hipóteses definidas antes). O conjunto exploratório não é usado.

## Checagens de qualidade (antes do resultado)

1. **Divisão do tráfego (sample ratio mismatch):** em cada teste as versões deveriam receber impressões parecidas. Teste qui-quadrado por teste; se p < 0,001, o teste sai da análise principal.
2. **Período com problema conhecido:** os autores do arquivo avisam que a randomização falhou entre 25/06/2013 e 10/01/2014 (coluna `problem`). Esses testes saem da análise principal. A checagem 1 deve achar esse problema sozinha; isso será conferido.
3. **Duplicados:** a mesma versão (id) aparecendo mais de uma vez, ou em mais de um teste.
4. **Valores impossíveis:** impressões zero, cliques maiores que impressões.
5. **Usuário nos dois grupos:** a base só tem totais por versão, sem dado de pessoa. Essa checagem não dá para fazer, e isso será dito.

## Tamanho de amostra e poder

- Menor efeito que interessa: **5% a mais (ou a menos) de cliques, em termos relativos.**
- Poder de 80% e significância de 5%. A taxa de base vem das versões sem pergunta.
- Será mostrado quantos testes individuais teriam amostra para ver esse efeito sozinhos, e se a análise combinada tem.

## Regra de decisão (fixada agora)

Com o intervalo de confiança de 95% do efeito relativo (lift):

1. Se o intervalo inteiro estiver **abaixo de zero**: **não adotar** (pergunta piora).
2. Se o intervalo inteiro estiver **acima de zero**: **adotar** a pergunta como regra.
3. Se o intervalo cruzar o zero:
   - e couber inteiro entre -5% e +5%: **não adotar** (se existe efeito, é pequeno demais para mudar a regra);
   - se não couber: **testar de novo** com mais amostra.

## Segmentos (exploratórios, definidos agora)

- Ano do teste: 2013, 2014, 2015.
- Tipo de teste: só o título muda (todas as versões com a mesma imagem) ou título e imagem mudam.

São 5 comparações. Os p-valores são corrigidos pelo método de Holm. Segmento não muda a decisão principal; serve para dizer onde testar de novo.

## Análise de sensibilidade

O mesmo cálculo com todos os testes (sem tirar os que falharam na divisão de tráfego nem o período com problema), para mostrar quanto a limpeza muda o resultado.
