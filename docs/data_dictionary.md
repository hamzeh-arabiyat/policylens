# Data dictionary

The repeated observations are survey records. They do not identify the same people over time. Geographic estimates are limited to the 44 included states. The study measures insurance at interview, employment over the reference week and usual hours over the prior 12 months.

| Input | Coding and use |
|---|---|
| YEAR, SAMPLE | 2010–2019. One U.S. one-year ACS sample per year. Verify SAMPLE = 100 × YEAR + 1. |
| SERIAL, PERNUM | Used with SAMPLE to check duplicates. Never included in a released record. |
| STATEFIP | State of residence. Key for policy timing and unemployment. |
| [PERWT](https://usa.ipums.org/usa-action/variables/PERWT) | Positive numeric person weight as read from the Stata file. Do not apply a second implied decimal adjustment. |
| AGE | 19 to 64 inclusive. Include the level and square. |
| [EDUC](https://usa.ipums.org/usa-action/variables/EDUC), EDUCD | Preserve EDUC ≤ 6. Detailed codes 62–64 mark diploma or GED. Code 65 denotes less than one year of college. |
| [GQ](https://usa.ipums.org/usa-action/variables/GQ) | Keep housing-unit codes 1, 2 and 5. Exclude institutional and other group quarters. |
| [HCOVANY](https://usa.ipums.org/usa-action/variables/HCOVANY) | 2 covered, 1 uninsured. The uninsured share is one minus the insured share. |
| [HINSCAID](https://usa.ipums.org/usa-action/variables/HINSCAID) | 2 indicates Medicaid, Medical Assistance or related assistance-linked coverage, 1 otherwise. |
| [EMPSTAT](https://usa.ipums.org/usa-action/variables/EMPSTAT) | 1 employed, 2 unemployed, 3 outside labor force. The denominator includes all three. |
| [UHRSWORK](https://usa.ipums.org/usa-action/variables/UHRSWORK) | 1–99 usual hours, capped at 99. Zero is out of universe. Historical outcome resets hours to zero outside current employment. |
| SEX | Female indicator at code 2. Historical categories describe recorded sex. |
| RACE | White 1 is reference. Black 2, grouped Asian/Pacific Islander 4–6, other or multiple 3 and 7–9. These groupings conceal substantial diversity. |
| HISPAN | Hispanic origin 1–4, coded separately from race. |
| MARST | Married at codes 1 and 2. |
| NCHILD | Number of own children living in the household. Nine denotes nine or more. |
| expand, date | Supplied calendar-day fraction from 0 to 1 and supplied date. Blank dates indicate no recorded implementation in the timing file. |
| unemp | Annual average state unemployment in percent from the supplied BLS series. |
| cohort | First year with positive exposure **during this window**. Zero means no adoption through 2019. |

## Released fields

`n` counts survey records. `weight` sums person weights. `workers` sums weights among employed respondents. `workedhours` divides weighted hours by those workers, while `hours` divides by everyone. `anycov_unweighted` is a raw sample mean. State-level null outcomes identify excluded jurisdictions and must remain blank. Policy columns may still have values for them. The `groups` table contains multiple partitions of the same population. Select one dimension before adding totals.

All binary estimates and rates are fractions in the machine-readable tables. Scale differences by 100 for percentage points. A relative change divides by the baseline share first. `unemp` already uses percent. `b` is the contrast, `se` its standard error, `lo` and `hi` nominal 95% endpoints and `p` the two-sided probability. `wild` is a restricted bootstrap p-value, `holm` adjusts the four main outcomes, and `q` adjusts subgroup omnibus tests. `r2` is McFadden pseudo-R² for binary likelihood models. `clusters` counts contributing states even when a specification uses individual inference.
