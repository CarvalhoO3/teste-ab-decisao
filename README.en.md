# Question headlines lose clicks: an A/B test decision memo

[Versão em português](README.md) · [Dashboard with the decision ruler and a sample size calculator](https://carvalhoo3.github.io/teste-ab-decisao/painel.html) (in Portuguese)

```text
To:       the editors of a newsroom that tests headlines
From:     Luan Carvalho
Subject:  should "write the headline as a question" become a house rule?
Data:     2,557 real headline A/B tests from Upworthy, 2013 to 2015
```

## Decision: don't ship

Across the 2,557 tests that passed the quality checks, question headlines got **10.7% fewer clicks** than the other variants of the same test. The 95% confidence interval runs from −11.3% to −10.0%. I recomputed the interval by resampling whole tests (bootstrap, 4,000 resamples) and it widened to −12.2% to −9.1%, still entirely below zero. As a house rule, questions would cost about 1,139 clicks per 1 million impressions (between 1,070 and 1,208).

The decision rule was written before I opened the data, in [PLANO-DO-TESTE.md](PLANO-DO-TESTE.md) (Portuguese): an interval entirely below zero means don't ship.

[![Dashboard on desktop and mobile: question headlines got 10.7% fewer clicks, decision: don't ship](img/capa-en.png)](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)

## Why I trust the number

Before looking at any result, I checked whether each test split its traffic fairly (sample ratio mismatch). 3,530 of 22,741 tests failed (15.5%). Almost all of them sit in one window: from June 2013 to January 2014, 70.1% of tests failed, against 0.5% outside it. The archive's authors warn that the site's randomization broke in that period. The check found the defect without being told where to look, and those tests were dropped.

![Share of tests failing the traffic split check, by month](graficos/divisao_por_mes.png)

The comparison happens inside each test: question variants against the other variants of the same test, randomized to the same audience over the same period. Tests are pooled with Mantel-Haenszel weights, so one huge test or one unusual month cannot decide alone. Click-through rate was 0.98% for questions and 1.05% for the rest.

Without any cleaning, using all 3,222 tests that have both kinds of headline, the effect would be −11.0% (−11.5% to −10.5%). Same decision, and the only way to know that was to run it.

By year (2013, 2014, 2015) and by test type (headline only, or headline and image), the effect ranges from −13.2% to −8.5%. All 5 segments stay below zero after Holm correction.

![Effect of question headlines with confidence intervals, overall and by segment](graficos/resultado_ic.png)

## The query that builds each test

Everything starts in [`sql/01_tabela_do_teste.sql`](sql/01_tabela_do_teste.sql), which runs on SQLite inside `analise.py`. The CTE renames columns and flags question headlines; window functions attach each test's context (number of variants, total impressions, start date) to every variant row without collapsing rows, and `ROW_NUMBER` finds repeated variants and duplicate ids.

```sql
CREATE TABLE versoes AS
WITH limpa AS (
    SELECT idx AS id_versao, clickability_test_id AS teste, created_at AS criada_em,
           headline AS titulo, COALESCE(eyecatcher_id, '(sem id)') AS imagem,
           impressions AS impressoes, clicks AS cliques,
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

Five more queries build on it: quality checks, per-test chi-square for the traffic split, monthly failures with a running total, the two arms of each test, and the sample funnel with `FIRST_VALUE` and `LAG`.

## Statistics

1. Traffic split: chi-square per test (the sum comes from SQL, the p-value from scipy). Fail if p < 0.001.
2. Effect: Mantel-Haenszel rate ratio across tests, 95% interval with the Greenland-Robins variance, Cochran-Mantel-Haenszel test from statsmodels (p below 0.001).
3. Interval check: percentile bootstrap resampling whole tests with replacement, 4,000 times, fixed seed. It includes test-to-test variation, which the Mantel-Haenszel interval ignores.
4. Sample size: at a 1.05% baseline, detecting a 5% relative change with 80% power needs 608,220 visitors per variant. The smaller arm of a typical test had 3,606, and no single test was large enough. Pooled, the analysis has more than 99% power.
5. Segments: 5 exploratory comparisons with Holm correction.

## Choices I made along the way

I wrote the plan before downloading the data. With thousands of tests and several possible metrics, I would have found some "winner" by searching afterwards. So I fixed one metric (click-through rate), a minimum effect worth acting on (5%) and three possible outcomes.

I used only the archive's confirmatory set, which the authors set aside for people arriving with a hypothesis, and left the exploratory set alone so I could not tune the hypothesis later.

I kept the 15,396 variants that repeat headline and image within a test. To a visitor they look the same, but each got its own randomization, and dropping them would distort the very traffic split I was checking.

One planned check was impossible: whether a visitor landed in both groups. The archive has only per-variant totals, with no person-level data. I wrote that down in the plan and on the dashboard instead of pretending it was checked.

The interval I published first (−11.3% to −10.0%) was too narrow for what it claimed. It treats every impression as independent and assumes the same effect in every test. Resampling whole tests more than doubled its width. The decision held, and now both intervals are shown.

I would not ban questions either. In 920 of the 2,557 tests (36.0%) the question variant had the higher click-through rate. The loss is an average, and a specific headline still deserves a test.

## Where this memo could be wrong

- "Question" means a headline ending in "?". Editors wrote those variants, and they differ in more than the question mark. The estimate holds for questions as that team wrote them.
- Data from 2013 to 2015, from one US news and social causes site. Other audiences and other years may react differently.
- The metric is clicks. There is no reading time or sharing data, so a headline that loses clicks could win on something this archive does not record.
- The calculator's default baseline (1.05%) comes from this study. Use your own numbers for another site.

## Next steps

Run the same analysis on the archive's holdout set, which the authors reserved for replication. Then estimate between-test variation with a random-effects model to learn which kinds of headlines lose the most. In a real newsroom, the first move would be an automatic traffic split alarm on every new test.

## Reproduce

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -I analise.py
```

The script downloads the data from OSF into `dados/` (not tracked by Git), builds the SQLite database, runs the 6 queries in `sql/`, computes the statistics and writes `resultados/`, `graficos/` and `painel.html`. Two runs give identical files (the bootstrap uses a fixed seed). It stops with an error if the data changes size or if the result changes enough to make the dashboard text wrong.

`conferir_textos.py` checks that every number in both READMEs and in the dashboard appears in the files under `resultados/`. `previews/gerar_previews.py` opens the dashboard with Playwright at 1440, 390 and 360 px, checks the console and horizontal scroll, and builds the preview images.

## Source and licenses

Data: [Upworthy Research Archive](https://osf.io/jd64p/), file `upworthy-archive-confirmatory-packages-03.12.2020.csv`. Matias, J. N.; Munger, K.; Aubin Le Quere, M.; Ebersole, C. (2021). *The Upworthy Research Archive, a time series of 32,487 experiments in U.S. media*. Scientific Data, 8, 195. DOI [10.1038/s41597-021-00934-7](https://doi.org/10.1038/s41597-021-00934-7). License [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), checked through the OSF API on 2026-12-14. This is an analysis of public historical data with no affiliation to Upworthy.

Code: [MIT](LICENSE).

Tools: SQL (SQLite), Python, pandas, scipy, statsmodels, matplotlib, HTML, CSS, JavaScript.
