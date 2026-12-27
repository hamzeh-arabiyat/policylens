-- How large is the coverage spread across groups within each demographic dimension?
WITH levels AS (
    SELECT dimension, "group" AS category, year,
           100 * sum(weight * anycov) / sum(weight) AS covered_pct
    FROM eligible_groups GROUP BY dimension, "group", year
)
SELECT dimension, year, arg_min(category, covered_pct) AS lowest,
       arg_max(category, covered_pct) AS highest, max(covered_pct) - min(covered_pct) AS spread_pp
FROM levels GROUP BY dimension, year ORDER BY dimension, year;
