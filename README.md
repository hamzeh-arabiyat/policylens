# PolicyLens
**Healthcare Economics & Policy Analytics**

How did Medicaid expansion under the Affordable Care Act relate to insurance and work? This study follows annual samples of adults aged 19–64 in 44 states between 2010 and 2019. It reproduces the original undergraduate analysis and examines how the findings change when uncertainty follows the state that made the policy decision.

**Coverage rose in the adjusted comparisons. Employment and hours remain uncertain.** For every 1,000 comparable adults, the model implies about 28 additional people with insurance. The design cannot tell which people switched plans.

[Two-page executive brief](web/public/reports/brief.pdf) · [Technical report](web/public/reports/technical.pdf) · [Excel workbook](web/public/reports/workbook.xlsx) · [Launch instructions](docs/deployment.md) · [Validation record](docs/validation.md)

![PolicyLens overview showing coverage estimates, uncertainty and historical trends](docs/screenshots/overview.png)

## Main estimates

| Full year versus no expansion | Adjusted difference | State-clustered 95% interval |
|---|---:|---:|
| Any insurance | +2.77 pp | +1.29 to +4.25 |
| Medicaid or related assistance coverage | +6.16 pp | +4.82 to +7.49 |
| Employment | +0.10 pp | −0.36 to +0.56 |
| Usual hours per week | −0.03 h | −0.33 to +0.26 |

A percentage point (pp) is an absolute change in a rate. The model uses ACS person weights, individual controls, unemployment, and state and year fixed effects. A separate group-time comparison with states unexposed through 2019 estimates **+2.88 pp** for coverage. A false 2012 policy start predicts employment before expansion, a warning against a strong causal reading.

Of 8,225,393 survey records, the original design retained **6,099,005**. It used a broad high-school-or-less proxy. Detailed coding revealed 983,108 respondents with some college under one year. Excluding them yields a +2.97 pp insurance estimate. Eligibility, individual transitions, clinical outcomes and costs are outside the data. [Audit and corrections](docs/methodological_corrections.md)

## Explore locally

The packaged Windows release includes **Run-PolicyLens.cmd**. Double-click it to start the read-only dashboard. For a source checkout, use Python 3.12 and Node 24 or newer.

```sh
python manage.py setup
python manage.py demo
```

The site needs no private data or paid key. Try the map with Illinois and Texas, compare robust and clustered precision, switch event-study controls or ask the offline assistant about a placebo. Charts and tables use precomputed estimates. Descriptive selections never refit a regression. [Build and publication guide](docs/deployment.md)

## Research and implementation

- [Design](docs/research_design.md) · [Dictionary](docs/data_dictionary.md) · [Restricted-data access and replication](docs/replication.md) · [Privacy](docs/privacy.md)
- [Econometrics](docs/econometrics.md) · [Staggered adoption](docs/event_study.md) · [Robustness](docs/robustness.md) · [Limitations](docs/limitations.md)
- [Data pipeline](docs/data_pipeline.md) · [26 SQL analyses](docs/sql.md) · [Assistant validation](docs/ai_validation.md) · [Architecture](docs/architecture.md)

```mermaid
flowchart LR
    P[Private ACS and policy inputs] --> A[Python models]
    A --> V[Replication and disclosure checks]
    V --> S[Statistical tables]
    S --> D[DuckDB reconciliation]
    S --> W[Static React dashboard]
    S --> R[Reports and Excel]
    W --> Q[Offline assistant]
```

`python manage.py test` runs the Python suite. `python manage.py validate` checks the release, SQL and assistant. `python manage.py qa` exercises the browser. The private Windows verification passed 78 tests with 93% Python statement coverage, 2,711 SQL comparisons, 200 curated offline assistant cases and 50 page-size checks. Public checkouts skip original-data checks. The tests cover known cases and do not establish causal identification or open-ended AI accuracy.

## Sources and authorship

Hamzeh Arabiyat conducted the original ECON 330 research at Lake Forest College. The original work used Stata. PolicyLens used extensive AI assistance for the Python reconstruction, methodological extensions, application, tests and documentation. The original estimates were known when the extension protocol was written.

Sources include the U.S. Census Bureau ACS via [IPUMS USA](https://doi.org/10.18128/D010.V16.0), the supplied [KFF expansion calendar](https://www.kff.org/medicaid/status-of-state-medicaid-expansion-decisions/) and supplied [BLS LAUS rates](https://www.bls.gov/lau/). The [technical report](web/public/reports/technical.pdf) includes the literature and full references. This repository excludes survey microdata and the original academic documents.
