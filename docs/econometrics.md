# Estimation and uncertainty

## Fractional exposure

For record i in state s and year t the model is

    Y_ist = α_s + λ_t + β D_st + X_ist′γ + δ U_st + ε_ist

D is the fraction of days under expansion. U is annual state unemployment in percent. X includes age, age squared, a female indicator, three race indicators, Hispanic ethnicity, marriage, number of own children and diploma/GED. PERWT weights people. A full-unit change in D runs from zero to a complete year. This linear dose interpretation assumes proportional scaling. The effect of a few months need not be proportional to the effect of a full year. The year a person responded is observed, but precise interview-level exposure is unavailable here.

The fixed effects absorb stable state differences and common year shocks. The estimating variation remains vulnerable to state-specific shocks, differential trends, changing population composition, migration and spillovers. A contemporaneous covariate can also be downstream of expansion. Compare the no-unemployment specification. A binary outcome uses a linear probability model. Predictions beyond zero or one are a limitation for prediction. The model serves here to estimate a conditional mean contrast.

## Computation and validation

[The linear engine](../src/linear.py) builds a compact matrix of individual controls and outcome columns for one state-year at a time. The local intercept becomes exposure, state indicators, year indicators and policy covariates using a mapping B. The full weighted normal matrix is the sum of B′(Z′WZ)B across cells, and the right-hand side is the sum of B′Z′WY. The solve is equivalent to micro-level WLS. Fitting only a regression of state-year averages would discard within-cell covariation.

Age is centered at 40 and measured in decades for conditioning. The estimates and sandwich covariance are transformed back for reporting. Constant controls within a subgroup can be redundant. A rank-aware inverse handles those columns, with an explicit check that the exposure contrast is identified. The design uses state intercepts and drops 2010. The person weights are survey weights, so multiplying every weight by the same positive constant cannot change the estimate or sandwich variance.

## Why the interval changes

Let A = X′WX for the full design and s_i = w_i x_i e_i. Individual HC1 forms A⁻¹(Σ s_i s_i′)A⁻¹ × N/(N−k), where k is the rank. State CR1 replaces each person score with S_g = Σ s_i within state g and uses the multiplier G/(G−1) × (N−1)/(N−k). It allows arbitrary dependence within a state over years. The main intervals use t with 43 degrees of freedom and presume sufficiently independent states. Neither procedure implements ACS replicate weights.

For coverage, the standard error moves from 0.088 to 0.735 percentage points. The estimate remains +2.77 points. All four main conclusions about rejecting a zero coefficient at 5% survive Holm adjustment. The coverage outcomes reject and the labor outcomes do not.

A second test imposes β = 0, multiplies restricted residuals within each state by one independent random sign, and refits using fixed state cross-products. For each of 9,999 Rademacher draws with seed 330, recompute the state-studentized statistic. The two-sided probability uses the exceedance count plus one divided by 10,000. Wild p-values for any coverage, Medicaid proxy, employment and hours are .0004, .0001, .6730 and .8415. These are hypothesis tests, not bootstrap intervals.

## Employment likelihood models

[Logit and probit](../src/nonlinear.py) maximize weighted Bernoulli log likelihood by score and observed Hessian updates. The average derivative is the fitted coefficient on exposure times the weighted average of the link density evaluated at the index. This local derivative differs from a discrete zero-to-one predicted change. Delta-method uncertainty differentiates the coefficient and the average density, holding observed covariates fixed. Individual and state score sandwiches are reported separately. State-clustered SEs are approximately .226 and .226 percentage points respectively.

## Further reading

State dependence and finite clusters are discussed by [MacKinnon, Nielsen and Webb](https://arxiv.org/abs/2205.03285) and [Cameron, Gelbach and Miller](https://www.nber.org/papers/t0344). For comparison to the ACA literature see [Kaestner and coauthors](https://www.nber.org/papers/w21836) and [Leung and Mas](https://www.nber.org/papers/w22540). Differences in populations, timing and design matter when interpreting similar directions of association.
