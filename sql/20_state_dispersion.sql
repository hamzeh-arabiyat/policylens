-- Is cross-state variation in insurance coverage widening or narrowing?
SELECT year, 100 * (max(anycov) - min(anycov)) AS range_pp,
       100 * (quantile_cont(anycov, 0.90) - quantile_cont(anycov, 0.10)) AS p90_p10_pp,
       100 * stddev_pop(anycov) AS across_state_sd_pp
FROM panel GROUP BY year ORDER BY year;
