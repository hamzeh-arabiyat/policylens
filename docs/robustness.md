# What survives alternative specifications?

The value of a specification check comes from the question it tests. No count of statistically significant rows measures the probability that expansion worked.

## Insurance and work

| Change from fractional state-clustered model | Any coverage, pp | Medicaid proxy, pp | Employment, pp | Hours/week |
|---|---:|---:|---:|---:|
| Primary | 2.769 | 6.155 | 0.100 | −0.034 |
| Omit state unemployment | 2.691 | 6.149 | −0.004 | −0.085 |
| Equal person weights | 2.184 | 5.658 | −0.038 | −0.071 |
| Exposure in any part of year | 2.723 | 6.032 | 0.079 | −0.044 |
| First full year | 2.721 | 5.987 | 0.124 | −0.017 |
| Drop transition years | 2.818 | 6.218 | 0.098 | −0.035 |
| No postsecondary study | 2.968 | 6.359 | 0.111 | −0.038 |
| State and year effects alone | 2.638 | 6.241 | −0.195 | −0.186 |
| State-specific trends | 2.074 | 4.342 | −0.122 | −0.071 |
| 2012–18 window | 2.574 | 5.989 | −0.187 | −0.117 |

The point estimates are rounded from [model records](../web/public/data/results.json). The [workbook](../web/public/reports/workbook.xlsx) contains the full precision, sample sizes and confidence intervals. The trend specification absorbs gradual differences, which can include genuine policy dynamics. Coding a partial year as untreated risks contamination, while dropping it changes support.

Removing one state at a time puts the insurance coefficient between +2.55 pp without Louisiana and +3.25 pp without Florida. Medicaid proxy estimates span +5.79 to +6.43 pp. Employment spans −0.004 to +0.205 pp. Hours range from −0.088 to +0.078. Each omission refits the full model including fixed effects.

## A warning from before the policy

The false start in 2012 on 2010–13 data associates eventual adoption with **+0.442 pp employment**, 95% interval +0.146 to +0.739, p = .00435. This may reflect recovery trajectories or unmeasured differences. It targets a common break, unlike the group-time lead test. Coverage, Medicaid and hours placebo intervals include zero. Keeping this result visible matters for interpreting labor outcomes.

## Heterogeneity

Each group has a full regression, including its own control slopes and fixed effects. Stack the cluster influences using common state columns, subtract the first group and test all differences together. Use a Wald F reference with the minimum contributing state count minus one as denominator degrees of freedom. Adjust the 36 dimension-by-outcome p-values using Benjamini–Hochberg. The exploratory q-values are shared by all rows in a given omnibus test. They never stand for pairwise tests.

Insurance differences by age, education, marital status, own children and race survive that screen at .05. The age slopes are +3.86 pp for ages 19–44 and +1.92 pp for ages 45–64. Medicaid proxy differences by age, sex, education and marital status also pass. None of the labor omnibus tests do. These findings are exploratory. Family circumstances can change, race categories are aggregated, and subgroup tests overlap. Baseline insurance is measured at state level and vulnerable to regression to the mean. All seven included Northeast states eventually adopted, making region-specific results particularly dependent on timing. The descriptive chart deliberately leaves that comparison absent.

Among 3,952,586 employed respondents, estimated hours change by −0.091 per week (95% interval −0.328 to +0.147). The raw prior-year measure with its zero code changes by +0.008 (−0.292 to +0.308). Conditioning on employment can itself alter sample composition.
