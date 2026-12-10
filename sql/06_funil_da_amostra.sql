-- 06. De onde saem os testes da análise principal (funil da amostra).
-- A janela calcula a participação de cada etapa sobre o total de testes da base.
WITH etapas AS (
    SELECT 1 AS ordem, 'Testes na base' AS etapa, COUNT(DISTINCT teste) AS testes FROM versoes
    UNION ALL
    SELECT 2, 'Têm título em pergunta e título comum', COUNT(*) FROM bracos
    UNION ALL
    SELECT 3, 'Fora do período com problema conhecido', COUNT(*) FROM bracos WHERE periodo_com_problema = 0
    UNION ALL
    SELECT 4, 'E passam na divisão do tráfego (entram na análise)', COUNT(*) FROM bracos WHERE entra_na_analise = 1
)
SELECT
    ordem,
    etapa,
    testes,
    ROUND(100.0 * testes / FIRST_VALUE(testes) OVER (ORDER BY ordem), 1) AS pct_da_base,
    LAG(testes) OVER (ORDER BY ordem) - testes                          AS saem_nesta_etapa
FROM etapas
ORDER BY ordem
