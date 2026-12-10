-- 01. Tabela do teste: uma linha por versão (título + imagem) de cada teste.
-- Marca se o título é pergunta e traz, com funções de janela, o contexto do teste
-- de cada versão: quantas versões ele tem, o total de impressões e a data de início.
-- ROW_NUMBER numera versões repetidas (mesmo título e mesma imagem no mesmo teste).
DROP TABLE IF EXISTS versoes;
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
SELECT COUNT(*) AS versoes, COUNT(DISTINCT teste) AS testes FROM versoes
