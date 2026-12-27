# From eight million responses to a static release

`POLICYLENS_HOME` defaults to the repository parent. `POLICYLENS_CACHE` defaults to `~/.policylens-private`. The cache must be outside the repository. The original setup contains `usa_00002.dta` and `PolicyLens_Research_Files/01_Replication` beneath the home directory. Only the owner’s private workflow needs those files.

1. **Inspect inputs.** Read CPU count, available RAM and disk. Require 4 GiB available memory and 2 GiB spare workspace as conservative run guards. Check the original SHA-256 manifest when present, and stream the gzip through SHA-256 when available. Check the input filenames, variable labels, numeric domains and unit weights. Code and input digests determine the cache key.
2. **Build the policy panel.** Validate all state names and FIPS, early flags, dates and fractions. Melt the BLS file, validate 51 jurisdictions × 10 years and require a one-to-one policy join. Compare the supplied fractions against days remaining in each calendar year, allowing four-decimal rounding. Six implementation years are partial.
3. **Read the ACS in 250,000-row blocks.** Project only the model fields and three key variables. Validate unique sample, serial and person-number combinations using bounded integer keys. Reject unknown codes rather than silently coding missing coverage as no coverage. Apply eligibility and household filters before early-state exclusion.
4. **Merge and cache.** Check many persons to one policy row, no missing matches and all 440 eligible state-years. Store only key-stripped derived columns in private Zstandard-compressed Parquet. A digest protects cache reuse. Even without serial numbers this file is restricted. Rerunning estimation needs no saved individual predictions.
5. **Estimate.** Work by sorted state-year block. Compute cross-products and state scores with bounded BLAS threads. Fit the nonlinear models by iterative score updates. Collect subgroup, timing, attrition, robustness and diagnostic results. Compare with the historical log only after estimation.
6. **Release.** Check table names, allowed fields, row counts, excluded cells, denominators and finite JSON. Atomically replace the approved summary file. Run the SQL and independent statistical checks, regenerate the reports and recheck the production build. Private `runs.jsonl` records runtime, peak working set, hardware, code digests and result hash. A changed private cache does not by itself update the dashboard.

[Source code](../src/data.py) · [Replication](replication.md) · [Privacy](privacy.md) · [SQL analyses](sql.md)

![Sample flow](../web/public/reports/figures/sample.png)
