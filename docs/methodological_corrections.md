# Audit of the undergraduate design

The original sample, equations and reported estimates remain intact in the replication. Revisions below are labeled so readers can separate a wording correction from a change in estimand. The [technical report](../web/public/reports/technical.pdf) presents the estimates together.

## Population and data

**Education is the largest labeling issue.** The general [EDUC variable](https://usa.ipums.org/usa-action/variables/EDUC) compresses detail. The retained records include 983,108 people coded EDUCD 65, some college under one year. That is 16.12% of the 6,099,005 records. The historical 62–64 indicator picks out diploma or GED codes, observed here as 63 and 64. Its zero category contains both people below a diploma and people with that limited college experience. Treating everyone coded zero as a dropout is incorrect. The strict sensitivity retains 5,115,897 respondents. Its insurance difference is +2.97 pp (95% interval +1.44 to +4.49). The finding persists under a definition closer to the paper title.

**Eligibility remains unknown.** Income, household tax unit, citizenship rules and other eligibility conditions are absent. Education can proxy disadvantage and reduce direct conditioning on contemporaneous income. It also captures many adults outside the eligible group and can change for younger adults. There is no estimate here of the effect of actual program receipt among eligible people.

**Household population.** [GQ](https://usa.ipums.org/usa-action/variables/GQ) categories 1, 2 and 5 match the intended household concept. Dropping 327,912 institutional and 256,150 other group-quarter records removes 584,062 people. Excluding California, Colorado, Connecticut, DC, Minnesota, New Jersey and Washington then removes 1,542,326. These choices narrow generalizability, including for populations at elevated health risk.

## Outcomes

- [EMPSTAT](https://usa.ipums.org/usa-action/variables/EMPSTAT) measures employment with a short reference period. The denominator includes people outside the labor force. Its complement is not an unemployment rate.
- [UHRSWORK](https://usa.ipums.org/usa-action/variables/UHRSWORK) summarizes usual hours during the previous twelve months. The original rule resets 410,787 positive values among current nonworkers to zero. This makes a hybrid extensive/intensive measure. It does not measure actual hours in the interview week. No retained employed record had zero raw hours. The raw alternative retains the out-of-universe zero as zero contribution to a population-wide proxy. The conditional-hours alternative selects employed people.
- [HCOVANY](https://usa.ipums.org/usa-action/variables/HCOVANY) measures coverage at interview. [HINSCAID](https://usa.ipums.org/usa-action/variables/HINSCAID) includes Medical Assistance and related government programs. Call it reported Medicaid or related coverage. Survey classification and editing can differ from enrollment files. Overlapping coverage and the absence of person links rule out individual switching claims.

## Inference and interpretation

1. Person-level robust SEs ignore common policy exposure. State clustering changes precision dramatically. With 44 states, also check null-imposed wild inference. These analyses do not recover the full complex survey variance.
2. [BLS LAUS](https://www.bls.gov/lau/) unemployment could reflect the policy itself. Omitting it lowers the coverage estimate modestly and moves the employment contrast close to zero.
3. The [KFF tracker](https://www.kff.org/medicaid/status-of-state-medicaid-expansion-decisions/) is a source for state decisions. The historical calendar-day file is preserved, including its Maine date. A calendar fraction cannot determine individual exposure, implementation lag or retroactive eligibility. Supporting files reconcile internally and with the archived log. Current vintages were not substituted.
4. State and year effects do not remove differential economic recoveries, other state policies or unobserved composition shifts. The adjusted 2012 employment placebo is a material warning. Conventional timing estimates are complemented by clean comparison sets and pre-period diagnostics.
5. All 8,225,393 raw person keys were unique and the eligible joins were complete. A clean join does not validate the substantive coding. Domain checks detect invalid values but cannot identify respondents whose answers were allocated or misreported without additional flags.
