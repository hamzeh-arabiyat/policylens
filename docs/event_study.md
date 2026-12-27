# Staggered adoption and the event study

A single two-way fixed-effects coefficient can blend comparisons involving already treated states. With different cohort responses or duration effects, that blend can differ from the treated-population average. See [Goodman-Bacon](https://www.nber.org/papers/w25018) and [Callaway and Sant’Anna](https://arxiv.org/abs/1803.09015). The complementary estimator uses the group-time comparison logic with an explicit state-mean weighting rule. It does not claim to reproduce an individual-level doubly robust model.

## Estimand

Each annual state average uses PERWT on a new ACS cross-section. The panel is of **states**. First positive exposure defines cohorts 2014, 2015, 2016 and 2019, with 20, 3, 2 and 2 states. Seventeen states have no exposure through 2019. For cohort g, the reference is the calendar year g−1. The year of partial exposure counts as event zero. Only strictly subsequent full years are fully exposed for a midyear start. In a separate timing sensitivity, first full year means the first year with exposure equal to one.

For each year t subtract the reference average from the same state's t average. Take the mean change in cohort g minus the mean change in controls. Weights within each side are proportional to the state's 2010 weighted sample population. The main controls remain untreated through 2019. Alternative controls remain untreated through max(g,t). The latter rule also avoids using the target cohort in its own pre-adoption comparison. The design assumes no anticipation.

Pool across available cohorts for a given event time t−g using cohort baseline population. The overall average assigns this population mass to **each supported post-adoption cohort-year**. Earlier cohorts therefore contribute more years. The average represents treated cell exposure in this population, with fixed state weights, without the original individual covariates. It is not the fully adjusted fractional coefficient.

## Diagnostics and precision

- Event time runs from −9 to +5. The −1 point is the normalization. Only the two 2019 adopters identify −9. Only 2014 adopters identify +5. Support changes over time.
- For each cell, form state influences as centered state changes times normalized signed weights. Sum them using the aggregation weights **before** forming the variance, preserving shared controls and serial dependence. Apply G/(G−1) with G = 44 and use t(43) intervals. The 2010 masses are held fixed. With two or three adopting states this can understate uncertainty considerably.
- For each outcome, test pooled event coefficients −4, −3 and −2 jointly by a three-restriction Wald F test using their full state covariance. For the no-adoption controls, p-values are .128 for coverage, .284 for the Medicaid proxy, .655 for employment and .220 for hours. There is no evidence here strong enough to reject at 5%. Power is limited. A separate 2012 placebo does reject for employment. Neither diagnostic guarantees parallel untreated trends.
- The pre-period chart also displays composition-adjusted means. A pooled weighted projection on the ten demographic controls is subtracted from responses and the overall mean is restored. This is a visual diagnostic, not a separate causal adjustment.
- First-exposure equality tests compare cohorts at event zero, nominally significant for each outcome. Partial-year doses differ, the comparisons have very few adopting units, and these exploratory tests are outside the demographic multiplicity family. Avoid ranking cohort effects.

## What the design changes

| Outcome | Untreated through 2019 | Not yet treated | Unit |
|---|---:|---:|---|
| Any insurance | +2.88 | +3.02 | percentage points |
| Medicaid proxy | +6.17 | +6.19 | percentage points |
| Employment | −0.09 | −0.06 | percentage points |
| Usual hours | −0.056 | −0.036 | hours/week |

A hypothetical divergence of ±0.25 percentage points per year since the reference changes the first coverage point estimate to a range of +2.04 to +3.72 points. The analogous hours scenario uses ±0.10 hours per year. These are arithmetic stress tests at a chosen drift rate. They are not estimated bounds or confidence intervals. The event intervals are pointwise, so interpreting a single noisy event in isolation can mislead.

[Implementation](../src/staggered.py) · [Independent check](../scripts/compare_did.py) · [Chart](../web/public/reports/figures/events.pdf)
