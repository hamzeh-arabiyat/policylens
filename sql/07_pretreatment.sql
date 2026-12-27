-- How do future adopters and comparison states differ before the earliest adoption?
WITH earliest AS (SELECT min(year) AS first_year FROM panel WHERE expand > 0),
series AS (
    SELECT arm, year, 100 * sum(weight * anycov) / sum(weight) AS covered_pct
    FROM panel CROSS JOIN earliest WHERE year < first_year GROUP BY arm, year
)
SELECT *, covered_pct - lag(covered_pct) OVER (PARTITION BY arm ORDER BY year) AS change_pp
FROM series ORDER BY arm, year;
