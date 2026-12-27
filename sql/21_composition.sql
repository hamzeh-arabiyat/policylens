-- How has the population mix changed within each arm since the first survey year?
WITH shares AS (
    SELECT year, cohort AS arm, dimension, "group" AS category,
           100 * weight / sum(weight) OVER (PARTITION BY year, cohort, dimension) AS share_pct
    FROM eligible_groups
)
SELECT *, share_pct - first_value(share_pct) OVER (
    PARTITION BY arm, dimension, category ORDER BY year
) AS vs_baseline_pp
FROM shares ORDER BY arm, dimension, category, year;
