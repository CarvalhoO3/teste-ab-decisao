-- 05. Os dois "braços" de cada teste: versões com título em pergunta x as outras.
-- Só entram testes que têm os dois tipos. Cada linha diz se o teste passa nas
-- checagens (divisão do tráfego e período sem problema) e traz os segmentos do plano.
DROP TABLE IF EXISTS bracos;
CREATE TABLE bracos AS
WITH por_teste AS (
    SELECT
        teste,
        MIN(inicio_do_teste)                                  AS inicio,
        SUM(pergunta)                                         AS versoes_pergunta,
        SUM(1 - pergunta)                                     AS versoes_outras,
        SUM(CASE WHEN pergunta = 1 THEN impressoes ELSE 0 END) AS impressoes_pergunta,
        SUM(CASE WHEN pergunta = 1 THEN cliques    ELSE 0 END) AS cliques_pergunta,
        SUM(CASE WHEN pergunta = 0 THEN impressoes ELSE 0 END) AS impressoes_outras,
        SUM(CASE WHEN pergunta = 0 THEN cliques    ELSE 0 END) AS cliques_outras,
        CASE WHEN MIN(imagem) = MAX(imagem) THEN 'Só o título muda'
             ELSE 'Título e imagem mudam' END                  AS tipo_de_teste
    FROM versoes
    GROUP BY teste
    HAVING SUM(pergunta) > 0 AND SUM(1 - pergunta) > 0
)
SELECT
    p.*,
    substr(p.inicio, 1, 4)                                             AS ano,
    s.p_valor                                                          AS p_valor_divisao,
    CASE WHEN p.inicio >= '2013-06-25' AND p.inicio < '2014-01-11' THEN 1 ELSE 0 END AS periodo_com_problema,
    CASE WHEN s.p_valor >= 0.001
          AND NOT (p.inicio >= '2013-06-25' AND p.inicio < '2014-01-11')
         THEN 1 ELSE 0 END                                             AS entra_na_analise
FROM por_teste AS p
JOIN srm AS s USING (teste);
SELECT * FROM bracos ORDER BY inicio
