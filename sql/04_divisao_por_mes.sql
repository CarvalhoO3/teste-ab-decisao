-- 04. Quantos testes reprovaram na divisão do tráfego, mês a mês.
-- Usa a tabela srm (resultado da consulta 03 com o p-valor do Python).
-- A janela acumula os reprovados ao longo do tempo.
WITH mes AS (
    SELECT
        substr(inicio, 1, 7)                          AS mes,
        COUNT(*)                                      AS testes,
        SUM(CASE WHEN p_valor < 0.001 THEN 1 ELSE 0 END) AS reprovados
    FROM srm
    GROUP BY substr(inicio, 1, 7)
)
SELECT
    mes,
    testes,
    reprovados,
    ROUND(100.0 * reprovados / testes, 1)                 AS pct_reprovados,
    SUM(reprovados) OVER (ORDER BY mes)                   AS reprovados_acumulados,
    CASE WHEN mes BETWEEN '2013-06' AND '2014-01' THEN 1 ELSE 0 END AS periodo_com_problema
FROM mes
ORDER BY mes
