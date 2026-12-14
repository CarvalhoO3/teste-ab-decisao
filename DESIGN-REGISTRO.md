# Registro de design

## Identidade própria (14/12/2026)
O painel deixou a identidade comum do portfólio e ganhou uma própria, de memorando de decisão impresso: papel creme (#F3EEE3), tinta sépia (#1F1B16), títulos em Spectral (serifa), texto em Atkinson Hyperlegible, verde-petróleo (#0D6A64) para ação e coral (#EE9F7B) só no dado que decide. Os gráficos do `analise.py` e as prévias usam as mesmas cores. Contraste conferido: tinta sobre papel 14,8:1, grafite (#5A5246) sobre papel 6,7:1, branco sobre verde-petróleo 6,4:1, tinta sobre coral 8,1:1. As regras abaixo sobre movimento e acessibilidade continuam valendo; onde elas citam cobalto e amarelo, leia verde-petróleo e coral.

## Prévias e topo do painel (10/12/2026)

Pedido: prévias que param o scroll e mostram que o trabalho foi bem feito; topo do painel com cara de trabalho profissional. Números e estatística não mudaram (o `analise.py` foi rodado de novo e o `numeros.json` saiu idêntico).

## Conceito
- Ponto focal: a decisão e o número (−10,7%), sempre junto da prova (intervalo de confiança e telas reais do painel).
- Momento-assinatura: a régua de decisão se monta ao aparecer (eixo, zona de "efeito pequeno demais", o ponto sai do zero e anda até a estimativa com o número correndo junto, o intervalo abre e a saída "Não lançar" é marcada).
- O que não fazer: animação em toda seção, cartões iguais por toda parte, número inventado, cor nova fora da identidade do portfólio.

## Skills usadas e o que cada uma mudou
- design-em-conjunto: ordem do trabalho (direção, sistema, movimento, qualidade, texto, crítica) e prints antes/depois em 1440, 390 e 360 px.
- top-design: um único momento-assinatura (a régua) e curva expo de saída já usada no painel; nada de animação em toda seção.
- frontend-design: o topo abre pela decisão, não por enfeite; a faixa numerada do processo só existe porque o trabalho é uma sequência real (plano, checagem, amostra, resultado).
- taste-application: é para vídeo e gradação de cor; não se aplicou a esta página. Valeu só o princípio de conferir o resultado por medição (por isso o script confere números, console e rolagem).
- refactoring-ui: hierarquia por tamanho e peso; veredito (−10,7% e carimbo amarelo) à direita da régua no computador e no topo do cartão no celular; botões do topo logo abaixo da lide (antes ficavam longe, à direita).
- web-typography: número do veredito com espaçamento negativo menor (−0,04em) para o sinal de menos não colar no 1; corpo continua em 16-17 px.
- responsive-design: no celular o veredito vem antes da explicação (order); a régua fica com overflow escondido para o ponto não criar rolagem lateral antes de animar.
- web-motion-design e entrance-animations: só transform e opacity, eixo 500 ms, ponto 800 ms com atraso de 380 ms, intervalo 450 ms, decisão marcada em 1,45 s; tudo depois que a régua entra na tela.
- microinteractions: na calculadora o número principal corre até o valor novo (320 ms), o valor que mudou acende em amarelo, uma marca por semana de teste (até 12) e o botão "Usar os números deste estudo" confirma "Números do estudo aplicados".
- make-interfaces-feel-better: transições com propriedades explícitas, sombra em duas camadas no cartão da régua e no botão principal, nada de transition: all.
- humanizar-texto: textos novos sem "não é X, é Y", sem travessão e sem palavras de anúncio.
- design-critique e accessibility-review: ver abaixo.

## Reduzir movimento
Com `prefers-reduced-motion: reduce` a régua aparece pronta, sem atraso nem número correndo, e a calculadora troca os valores sem animação. Conferido pelo script (print `prints/depois/painel-1440-reduzir-movimento.png`).

## Crítica final (design-critique) e o que foi corrigido
- Botões do topo ficavam isolados à direita no computador, longe da lide: movidos para logo abaixo dela.
- Sinal de menos colado no número grande: espaçamento ajustado no painel e nas prévias.
- Ficou: o −10,7% aparece duas vezes no topo (grifo na lide e veredito). Mantido de propósito: a lide é para ler, o veredito é para bater o olho.

## Acessibilidade (accessibility-review)
- Contraste dos textos novos: grafite sobre folha 7,5:1; cinza claro sobre tinta 10,4:1; tinta sobre amarelo 9,8:1; branco sobre cobalto 7,1:1.
- O número que corre na calculadora não é lido a cada quadro (aria-live desligado nele); um aviso só para leitor de tela diz o resultado final 0,6 s depois da última mudança. Erro de campo com role="alert".
- A régua tem role="img" com o intervalo por extenso; o veredito é texto normal.
- Links da faixa do processo e botões com área de toque de 44 px ou mais.
- Não testado com leitor de tela real (NVDA/VoiceOver).
