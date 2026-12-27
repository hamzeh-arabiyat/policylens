-- Are any expected policy, labor or survey cells missing or structurally suppressed?
SELECT year, count(*) FILTER (WHERE excluded) AS excluded_states,
       count(*) FILTER (WHERE NOT excluded AND
          (n IS NULL OR weight IS NULL OR anycov IS NULL OR uninsured IS NULL
           OR medicaid IS NULL OR employed IS NULL OR hours IS NULL OR workedhours IS NULL)) AS missing_cells,
       count(*) FILTER (WHERE unemp IS NULL OR expand IS NULL) AS missing_policy_or_bls,
       count(*) FILTER (WHERE excluded AND (n IS NOT NULL OR anycov IS NOT NULL)) AS disclosed_exclusions
FROM state_year GROUP BY year ORDER BY year;
