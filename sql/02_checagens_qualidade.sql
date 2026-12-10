-- 02. Checagens de qualidade antes de olhar o resultado.
-- Cada linha é uma checagem, com quantas versões (ou testes) caem nela.
WITH por_teste AS (
    SELECT teste, MAX(versoes_no_teste) AS versoes, MIN(inicio_do_teste) AS inicio
    FROM versoes
    GROUP BY teste
)
SELECT 'versoes_na_base'                 AS checagem, COUNT(*) AS quantidade FROM versoes
UNION ALL SELECT 'testes_na_base',                   COUNT(*) FROM por_teste
UNION ALL SELECT 'id_de_versao_repetido',            COUNT(*) FROM versoes WHERE ordem_id > 1
UNION ALL SELECT 'versao_repetida_mesmo_titulo_e_imagem', COUNT(*) FROM versoes WHERE ordem_repeticao > 1
UNION ALL SELECT 'impressoes_zero',                  COUNT(*) FROM versoes WHERE impressoes <= 0
UNION ALL SELECT 'cliques_maior_que_impressoes',     COUNT(*) FROM versoes WHERE cliques > impressoes
UNION ALL SELECT 'versao_sem_id_de_imagem',          COUNT(*) FROM versoes WHERE imagem = '(sem id)'
UNION ALL SELECT 'testes_com_uma_versao_so',         COUNT(*) FROM por_teste WHERE versoes < 2
UNION ALL SELECT 'testes_no_periodo_com_problema',   COUNT(*) FROM por_teste
          WHERE inicio >= '2013-06-25' AND inicio < '2014-01-11'
UNION ALL SELECT 'versoes_com_titulo_pergunta',      SUM(pergunta) FROM versoes
