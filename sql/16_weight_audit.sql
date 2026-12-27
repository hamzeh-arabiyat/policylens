-- Do population counts reconcile across state, subgroup and worker denominators?
WITH by_dimension AS (
    SELECT year, dimension, sum(weight) AS weighted, sum(n) AS observed, sum(workers) AS workers
    FROM group_year GROUP BY year, dimension
)
SELECT b.year, b.dimension, b.weighted - a.people AS population_delta,
       b.observed - a.observations AS sample_delta, b.workers - a.people * a.employed AS worker_delta,
       b.weighted / nullif(b.observed, 0) AS mean_weight
FROM by_dimension AS b JOIN annual AS a USING (year) ORDER BY b.year, b.dimension;
