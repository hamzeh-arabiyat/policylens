# Validation record

## Evidence from the actual private run

| Check | Result |
|---|---|
| Research sources | 30 manifest entries, 22 unique files, exact SHA-256 matches. Four DOCX archives and all PDF pages readable. |
| ACS transport | Gzip integrity and all 444,214,780 decompressed bytes verified against the local DTA. |
| Population | 8,225,393 raw, 7,641,331 household, 6,099,005 retained. Counts agree in every year. |
| Record keys and inputs | Zero duplicate person keys, zero missing required fields, positive PERWT, 510 unique policy cells and 440 included cells. |
| Historical tables | 15 unweighted descriptive rows, 48 slopes with HC1 SEs, four exposure confidence intervals and two employment AMEs verified. |
| Independent staggered implementation | 288 non-reference point estimates matched ModernDiD 0.4.1. Maximum absolute difference 7.78 × 10⁻¹⁶ or less. |
| SQL | 26 DuckDB analyses, 2,711 checks against independent calculations on released statistics. |
| Application | Ten routes at five viewport sizes. Controls, empty and failure states, exports, loading, assistant and 21 downloads checked. |
| Windows tests | 78 passed with 93% Python statement coverage. All release fields were compared with a fresh empirical rebuild. |
| Performance | 63.91 seconds for an uncached analytical pipeline, including 19.22 seconds to verify and ingest. Windows peak working set 1,057.5 MiB. |
| Browser performance | 677 ms to measured initial render in the final staging run. A clean separate install recorded 908 ms. These are local observations. |

The ModernDiD comparison used a panel of state means with baseline masses and universal reference period. It checks the contrasts, not the custom aggregation or variance calculation. The library warned about sparse late cohorts and did not report its all-cell pre-test because its covariance was singular. The dashboard reports a different, prespecified joint test on three aggregated leads. All empirical tables are generated from survey observations. The exercises below are isolated.

## Known-effect tests

[Tests](../tests/test_econometrics.py) compare the moment solver with a dense statsmodels WLS fit on a small synthetic dataset, including individual and clustered covariance. Multiplying all weights by ten leaves results unchanged. Independent logit and probit fits on expanded frequency records check the weighted AMEs. Deterministic null, positive, negative and cohort-varying designs check reference timing, direction, population weighting and event aggregation. Invalid code, merge and release fixtures must fail validation.

## Monte Carlo results

The [simulation](../src/simulate.py) uses seed 330, 2,000 draws, 44 independent artificial states, equal mass and autoregressive shocks with persistence .65. The same shocks are used across three scenarios. The target is the average across treated state-years. The binary fixed-effects model uses exact double demeaning in the balanced design. The group-time check uses state score aggregation with no-adoption controls.

| True response | Method | Target, pp | Mean, pp | 95% interval coverage |
|---|---|---:|---:|---:|
| None | Fixed effects | 0 | −0.014 | 95.80% |
| None | Group-time | 0 | −0.013 | 93.80% |
| Constant | Fixed effects | 3 | 2.986 | 95.80% |
| Constant | Group-time | 3 | 2.987 | 93.80% |
| Varying by cohort and duration | Fixed effects | 3.414 | 3.087 | 91.85% |
| Varying by cohort and duration | Group-time | 3.414 | 3.401 | 93.80% |

The difference between fixed-effects and treated-cell averages under heterogeneity is an estimand problem. Group-time point estimates recover the targeted average closely, yet their intervals miss the nominal rate by 1.2 points in this design. Sampling variation over 2,000 draws matters. Neither experiment establishes the quality of the counterfactual in the ACS. Run `python manage.py simulate` and compare with [stored diagnostics](simulation.json).

## Test boundaries

`python manage.py test` runs public tests plus the full private checks when the original files are present. A new public checkout skips private-data checks. Browser QA and the AI benchmarks have separate commands. Automated accessibility scans cover tagged WCAG A/AA checks and cannot certify accessibility. Docker and the hosted CI workflow were prepared but not run here. See [AI validation](ai_validation.md) for the open-ended language limitations.
