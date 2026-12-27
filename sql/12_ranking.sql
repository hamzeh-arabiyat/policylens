-- Which states had the highest uninsured rates each year, independent of population size?
SELECT state, year, 100 * uninsured AS uninsured_pct,
       dense_rank() OVER (PARTITION BY year ORDER BY uninsured DESC) AS uninsured_rank
FROM panel ORDER BY year, uninsured_rank, state;
