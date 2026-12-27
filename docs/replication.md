# Replicating the study

## Read the three layers separately

Hamzeh Arabiyat conducted the original undergraduate study at Lake Forest College. Its script and December 2026 log define the benchmark. The reconstruction preserves exposure, controls, household selection, PERWT and person-level robust inference. The reanalysis retains those point estimates and changes inference to the policy level. The staggered analysis changes both the contrast and the weighting. Subgroup analyses and stress tests are exploratory.

## Replication ledger

The [release](../web/public/data/results.json) contains `replication` and `nonlinear` records with both intervals, both p-values, both sample sizes, absolute errors and status. The [workbook](../web/public/reports/workbook.xlsx) packages the tables for analysis. Values below are on the original model scale. A rate of 0.01 represents one percentage point.

| Outcome | Stata | Python | Absolute gap | Stata SE | Python SE | Python 95% interval | p |
|---|---:|---:|---:|---:|---:|---|---:|
| Employment | .0010018 | .0010017582 | 4.18e−8 | .0009512 | .0009511515 | −.00086246 to .00286598 | .292 |
| Hours | −.0341235 | −.0341234900 | 9.99e−9 | .0409266 | .0409265563 | −.11433808 to .04609110 | .404 |
| Any coverage | .0276875 | .0276875177 | 1.77e−8 | .0008791 | .0008791178 | .02596448 to .02941056 | <.001 |
| Medicaid proxy | .0615537 | .0615536720 | 2.80e−8 | .0007732 | .0007731825 | .06003826 to .06306908 | <.001 |

All four have 6,099,005 observations. All pass. The log prints rounded numbers, including 0.000 for very small p-values. Display such results as p < .001. A stored zero for an extremely small tail probability may reflect numerical underflow. None is mathematical proof against the null.

Employment derivatives are .000881091 for logit and .000900082 for probit. Their individual robust SEs are .000949678 and .000948235. Both agree with Stata after rounding. All 15 summary rows and all 48 exposure and control coefficients and their robust SEs passed the numeric checks. Fixed effects in `coefficients` use separate state intercepts with the first year omitted. Do not compare them directly with Stata’s state effects relative to Alabama.

## Local original study

Install with `python manage.py setup`. Run `python manage.py research` from the repository root. It expects the original research package and the raw extract as siblings of the repository. Alternatively set `POLICYLENS_HOME` to their parent. See [pipeline](data_pipeline.md). A validated run writes aggregate results. Use `python manage.py report` and `python manage.py validate` to rebuild and check the release. Do not publish a new data vintage without reviewing it. Run the tests to compare every table to the release independently of the cached fitted results.

## Independent authorized extract

1. Register for [IPUMS USA](https://usa.ipums.org/usa/) and review [use terms](https://usa.ipums.org/usa/terms.shtml). Select **each one-year U.S. ACS sample for 2010–19**, excluding PRCS, multi-year files and other samples.
2. Request the fields in the [dictionary](data_dictionary.md), retaining sample, household serial and person number for key checks. Include detailed education. Retain the original numeric codes and labels. Use person-level rectangular Stata format, decompress locally, and retain the extract description and citation. The label checks expect the English IPUMS layout with lower-case column names.
3. Apply the original age 19–64 and general education codes 0–6 restrictions at extraction, or supply the wider sample and allow the code to restrict it. Wider samples change the raw flow. Store the DTA outside the repository. No Stata installation is needed.
4. Activate the project virtual environment and run `python -m scripts.authorized /private/path/to/extract.dta`. This path reconstructs the three historical policy inputs from released state-year policy columns. It verifies them and estimates the linear, nonlinear and group-time comparisons without the original paper, log, or script. It saves `independent.json` outside the repository and prints differences. It never replaces the public release.
5. Record differences in sample vintage, labels, weights, item editing and education codes before interpreting any residual gaps. The original paper cites [Ruggles et al., IPUMS USA 16.0](https://doi.org/10.18128/D010.V16.0). The extract version cannot be independently established from that citation alone.

## Independent estimator check

Use a separate Python 3.12 environment, install `pip install -r reference.lock` and run `python scripts/compare_did.py` from the root. This compares 288 group-time point estimates with ModernDiD 0.4.1. The replicated panel units are states. Individual people are never linked. The library warns about small cohorts and a singular full lead covariance matrix. See [validation](validation.md).
