# SQL research notebook

The [runner](../src/sql_runner.py) uses DuckDB to reconstruct weighted estimates from the [released tables](../web/public/data/results.json). No ACS extract, credentials, external database or network access is needed. Run these commands from the repository root in the project Python environment.

```sh
python -m src.sql_runner
python -m src.sql_runner --show 23
python -m pytest tests/test_sql.py -q
```

The first command executes and reconciles all 26 analyses. The second prints one result after validation. The argument selects a built-in result by number. The application accepts no free-form SQL. A Python session can inspect any result as a list of named records.

```python
import json
from src.sql_runner import RELEASE, reconcile, run_all

data = json.loads(RELEASE.read_text(encoding="utf-8"))
tables = run_all(data)
checks = reconcile(data, tables)
print(tables["24_cluster_precision"])
```

## Reading the results

- **State cells** contain one row per jurisdiction and survey year. The policy table has 510 cells. The [panel view](../sql/00_views.sql) excludes seven early jurisdictions and retains 440 cells. Null population fields for excluded jurisdictions mean out of sample. They never contribute zero-valued outcomes.
- **Population counts** estimate the target group in a survey year. The same calculation summed over years represents person-years. Counts of respondents use `n`. A weighted share multiplies each cell's unrounded rate by its `weight` and divides the sum by total weight. For hours conditional on employment the denominator is `workers`. Reported Medicaid or related assistance is a survey outcome, not administrative enrollment.
- **Units** are percentages for columns ending in `_pct` and percentage points for `_pp`. Individual model coefficients use fractions for binary outcomes and hours per week for labor supply. BLS unemployment starts in percent. It describes the state labor force. Its denominator differs from the ACS education-restricted sample.
- **Adopters** had some exposure during the study. **Comparison** states remained untreated through 2019. A later implementation date outside this window leaves a state in the comparison arm. A missing first full year can mean a late partial adoption or no exposure. Query 06 distinguishes these cases.
- **Dimensions** partition the same observations in multiple ways. Never sum across dimensions. A region without comparison states contributes only its observed arm. The design uses no imputation for unsupported comparisons.

## Query index

| Query | Research question |
|---|---|
| [01](../sql/01_coverage.sql) | How many people in each included state-year report any coverage? |
| [02](../sql/02_medicaid.sql) | How does reported Medicaid or related coverage evolve across adoption groups? |
| [03](../sql/03_uninsured.sql) | Where are estimated uninsured counts concentrated within each year? |
| [04](../sql/04_employment.sql) | Do sample employment and contextual unemployment move together? |
| [05](../sql/05_hours.sql) | How does including nonworkers change the estimated average of weekly hours? |
| [06](../sql/06_cohorts.sql) | How many states belong to each cohort, and when is the first full year observed? |
| [07](../sql/07_pretreatment.sql) | How do future adopters and comparison states differ before the earliest adoption? |
| [08](../sql/08_post_treatment.sql) | How do observed cohort means compare to each cohort's own last untreated year? |
| [09](../sql/09_demographics.sql) | How large is the coverage spread across groups within each demographic dimension? |
| [10](../sql/10_regions.sql) | How do regional coverage and employment compare with the included-state benchmark? |
| [11](../sql/11_year_changes.sql) | How quickly did insurance, Medicaid, employment and hours change? |
| [12](../sql/12_ranking.sql) | Which states had the highest uninsured rates each year, independent of population size? |
| [13](../sql/13_exposure.sql) | What share of the sample population experienced each exposure status? |
| [14](../sql/14_attrition.sql) | What share of the original observations survived each sample rule? |
| [15](../sql/15_missing.sql) | Are any expected policy, labor or survey cells missing or structurally suppressed? |
| [16](../sql/16_weight_audit.sql) | Do population counts reconcile across state, subgroup and worker denominators? |
| [17](../sql/17_join_audit.sql) | Does every supplied jurisdiction have one and only one row in each release year? |
| [18](../sql/18_cohort_gaps.sql) | How far apart are adopter and comparison coverage levels over time? |
| [19](../sql/19_weight_sensitivity.sql) | How does applying the survey weight change the annual coverage estimate? |
| [20](../sql/20_state_dispersion.sql) | Is cross-state variation in insurance coverage widening or narrowing? |
| [21](../sql/21_composition.sql) | How has the population mix changed within each arm since the first survey year? |
| [22](../sql/22_weighted_geography.sql) | Within each year, how much of the uninsured population lives in each region? |
| [23](../sql/23_coverage_decomposition.sql) | How much of the aggregate coverage change reflects within-state gains versus shifts in state shares? |
| [24](../sql/24_cluster_precision.sql) | How much does state clustering change the standard error and interval width? |
| [25](../sql/25_event_support.sql) | Which cohorts contribute to each event time, and how thin is the treated support? |
| [26](../sql/26_influence.sql) | Whose omission moves each main coefficient the furthest? |

## Interpreting changes

[Query 23](../sql/23_coverage_decomposition.sql) expresses the change in a population-weighted coverage rate as a within-state component and a state composition component. For state weight share `s` and coverage rate `c`, the two components use midpoint weights.

```text
within       = Σ [(s₁ + s₀) / 2] (c₁ − c₀)
composition  = Σ [(c₁ + c₀) / 2] (s₁ − s₀)
change       = within + composition
```

This identity separates geographic reweighting from changing rates. Both components can reflect migration, economic conditions or other policy changes. The decomposition makes no causal attribution.

[Query 24](../sql/24_cluster_precision.sql) compares inference for the same weighted regressions. The coefficient shift must equal zero. The standard-error ratio compares state CR1 with person HC1. The confidence-width ratio can differ from the standard-error ratio because critical values depend on the degrees of freedom.

## Verification and performance

The released data passed 2,711 reconciliation checks. Python recalculates key values from the unrounded aggregate records using separate loops and sums. Checks include join cardinality, weighted and unweighted denominator choices, state support, missing fields, treatment cohorts, subgroup totals, annual changes, ranking order, decomposition identities and the largest state omissions. Corruption tests alter selected results and require validation to fail. These checks test the SQL layer. The private pipeline separately verifies raw records, model inputs and the historical log.

The connection runs in memory with external access disabled, a 256 MB DuckDB memory limit and two execution threads. Only six aggregate tables are materialized. Three views share filters and definitions across queries. These tables are small enough for scans and grouped operations. Window functions compare years within the same group and avoid repeated joins to find adjacent observations. No person identifiers, temporary microdata or durable database files are needed.

