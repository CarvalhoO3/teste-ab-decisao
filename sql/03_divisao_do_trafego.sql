-- 03. Divisão do tráfego (sample ratio mismatch).
-- Num teste justo, cada versão recebe parecido: impressões do teste ÷ número de versões.
-- A janela calcula esse valor esperado por teste, e o qui-quadrado mede o quanto a
-- divisão real fugiu dele. O p-valor sai no Python (scipy), com versões - 1 graus de liberdade.
WITH esperado AS (
    SELECT
        teste,
        inicio_do_teste,
        versoes_no_teste,
        impressoes,
        impressoes_do_teste * 1.0 / versoes_no_teste AS impressoes_esperadas
    FROM versoes
    WHERE versoes_no_teste >= 2
)
SELECT
    teste,
    MIN(inicio_do_teste)                       AS inicio,
    MAX(versoes_no_teste)                      AS versoes,
    SUM(impressoes)                            AS impressoes,
    MIN(impressoes)                            AS menor_versao,
    MAX(impressoes)                            AS maior_versao,
    ROUND(MAX(impressoes) * 1.0 / MIN(impressoes), 3) AS maior_sobre_menor,
    SUM((impressoes - impressoes_esperadas) * (impressoes - impressoes_esperadas)
        / impressoes_esperadas)                AS qui_quadrado
FROM esperado
GROUP BY teste
ORDER BY inicio
