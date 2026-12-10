# A/B testing done right: from question to decision

[Versão em português](README.md)

**Business question:** should a newsroom make "write the headline as a question" a house rule to get more clicks?

**Decision: don't ship.** Across 2,557 real headline A/B tests, question headlines got **10.7% fewer clicks** (95% confidence interval: −11.3% to −10.0%). Adopted as a rule, it would cost about **1,139 clicks per 1 million impressions**.

**[Open the dashboard with the sample size calculator](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)** (in Portuguese)

[![Dashboard on desktop and mobile: question headlines got 10.7% fewer clicks, decision: don't ship](img/capa-en.png)](https://carvalhoo3.github.io/teste-ab-decisao/painel.html)

The project follows the workflow of an experimentation team: hypothesis, metric and decision rule written before opening the data ([PLANO-DO-TESTE.md](PLANO-DO-TESTE.md), in Portuguese), data quality checks before looking at results, sample size and power, effect with a confidence interval, segments with a multiple comparison correction, and a one-line decision.

![Effect of question headlines with confidence intervals, overall and by segment](graficos/resultado_ic.png)

## Findings

1. **The quality check found a real bug on its own.** In 3,530 of 22,741 tests (15.5%), the variants did not get similar traffic (sample ratio mismatch). Between June 2013 and January 2014, 70.1% of tests failed; outside that window, 0.5%. The archive's authors confirm the site's randomization was broken in that period. Those tests are excluded.
2. **Questions lose clicks.** Click-through rate was 0.98% for question variants versus 1.05% for the other variants of the same test. The p-value is below 0.001, but the decision comes from the interval: −11.3% to −10.0%, entirely below zero.
3. **No single test was big enough.** At a 1.05% baseline, detecting a 5% relative change needs 608,220 visitors per variant. The typical test had 3,606 in its smaller arm. Only the pooled analysis can answer, and it has more than 99% power.
4. **Consistent across segments.** By year (2013, 2014, 2015) and test type (headline only, or headline and image), the effect ranges from −13.2% to −8.5%, all below zero after Holm correction.
5. **Cleaning did not change the decision here.** Using all 3,222 eligible tests, the effect is −11.0% (−11.5% to −10.5%). You only know that after checking.

## Method

- **Data:** [Upworthy Research Archive](https://osf.io/jd64p/), confirmatory dataset (105,551 variants from 22,743 tests, January 2013 to April 2015). Matias, Munger, Aubin Le Quere and Ebersole (2021), *Scientific Data* 8, 195, [doi:10.1038/s41597-021-00934-7](https://doi.org/10.1038/s41597-021-00934-7). License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), checked on the OSF project page on 2026-12-10.
- **Primary metric:** click-through rate (clicks ÷ impressions). Comparison within each test (question variants vs. the rest), pooled across tests with Mantel-Haenszel weights; 95% CI with the Greenland-Robins variance; Cochran-Mantel-Haenszel test (statsmodels).
- **Quality checks:** per-test chi-square for traffic split (fail if p < 0.001), the archive's known bad window (2013-06-25 to 2014-01-10), duplicate ids, impossible values. Users in both groups cannot be checked: the archive only has per-variant totals.
- **Decision rule (pre-registered):** CI entirely below zero → don't ship; entirely above zero → ship; crosses zero inside ±5% → don't ship (too small to matter); otherwise → test again.
- **SQL (SQLite):** 6 commented queries in [`sql/`](sql/), with CTEs and window functions (`COUNT/SUM/MIN OVER`, `ROW_NUMBER`, `LAG`, `FIRST_VALUE`, running sum).
- **Python:** scipy and statsmodels for the statistics, matplotlib for static charts. `analise.py` also generates the dashboard, which includes a sample size and test duration calculator using the same formula as the script.

## Limitations

- Aggregated data only: no user-level checks, no device or country segments.
- Question headlines were written by editors and differ from the other variants in more than the "?": the estimate is for questions as this team wrote them.
- Data from 2013 to 2015 on one news site; other audiences may react differently.

## How to run

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe analise.py
```

The script downloads the data from OSF (about 66 MB) into `dados/` and rebuilds `resultados/`, `graficos/` and `painel.html`.

The preview images (this README's cover, the link preview `og.png` and the post image) come from the real dashboard: `previews/gerar_previews.py` opens `painel.html` with Playwright, checks it at 1440, 390 and 360 px (no console errors, no horizontal scroll, numbers matching `numeros.json`) and composes the images from the screenshots. It needs the `playwright` package, which is not part of the analysis.

## Tools

SQL (SQLite), Python, pandas, scipy, statsmodels, matplotlib, HTML, CSS, JavaScript.
