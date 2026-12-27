-- How does applying the survey weight change the annual coverage estimate?
SELECT year, 100 * sum(weight * anycov) / sum(weight) AS weighted_pct,
       100 * sum(n * anycov_unweighted) / sum(n) AS unweighted_pct,
       100 * (sum(weight * anycov) / sum(weight) - sum(n * anycov_unweighted) / sum(n)) AS difference_pp
FROM panel GROUP BY year ORDER BY year;
