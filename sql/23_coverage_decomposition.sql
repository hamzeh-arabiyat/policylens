-- How much of the aggregate coverage change reflects within-state gains versus shifts in state shares?
-- The midpoint decomposition is exact for two periods. It is descriptive only.
WITH shares AS (
    SELECT year, statefip, anycov, weight / sum(weight) OVER (PARTITION BY year) AS s FROM panel
), pairs AS (
    SELECT year, anycov, s, lag(anycov) OVER w AS prior_cov, lag(s) OVER w AS prior_s
    FROM shares WINDOW w AS (PARTITION BY statefip ORDER BY year)
)
SELECT year, 50 * sum((s + prior_s) * (anycov - prior_cov)) AS within_pp,
       50 * sum((anycov + prior_cov) * (s - prior_s)) AS composition_pp
FROM pairs WHERE prior_cov IS NOT NULL GROUP BY year ORDER BY year;
