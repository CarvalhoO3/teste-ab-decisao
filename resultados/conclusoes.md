# Conclusões (geradas pelo analise.py)

**Decisão: não lançar.** Nos 2.557 testes limpos, o título em forma de pergunta teve −10,7% de cliques em relação aos outros títulos do mesmo teste (IC 95%: −11,3% a −10,0%; p-valor menor que 0,001). A cada 1 milhão de impressões, isso dá cerca de 1.139 cliques a menos (IC 95%: 1.070 a 1.208).

- Taxa de clique somando todos os testes, sem comparar dentro de cada teste: 0,98% nas versões em pergunta, 1,05% nas outras. Essa soma mistura testes diferentes; o efeito acima vem da comparação dentro de cada teste.
- Divisão do tráfego: 3.530 de 22.741 testes reprovaram (15,5%). No período com problema conhecido, 70,1%; fora dele, 0,5%. 97,4% dos reprovados estão nesse período.
- Versões repetidas (mesmo título e imagem no mesmo teste): 15.396. Ids repetidos, impressões zero e cliques acima das impressões: nenhum.
- Amostra: para ver 5% de efeito com taxa de base 1,05% são precisos 608.220 visitantes por versão. A mediana do menor braço de um teste foi 3.606; testes com amostra suficiente sozinhos: 0. A análise combinada tem poder de mais de 99%.
- Bootstrap por teste (4.000 reamostras de testes inteiros, semente fixa): IC 95% de −12,2% a −9,1%, ou de 965 a 1.307 cliques a menos por milhão de impressões. Mais largo que o de Mantel-Haenszel, porque inclui a variação entre testes, e ainda inteiro abaixo de zero.
- Teste a teste: a versão em pergunta teve taxa de clique maior em 920 dos 2.557 testes (36,0%). Com a mesma perda em todos os testes, o acaso sozinho daria cerca de 699 (27,3%; de 656 a 743 em 95% das simulações). A maior parte dessas vitórias é ruído de testes pequenos; as cerca de 221 a mais indicam que o efeito varia entre testes.
- Sensibilidade (todos os 3.222 testes, sem limpeza): −11,0% (IC 95%: −11,5% a −10,5%). A decisão não muda.
- Segmentos (correção de Holm): 5 de 5 ficam com o intervalo inteiro abaixo de zero e significativos depois da correção. Efeito por segmento vai de −13,2% a −8,5%.
