-- How does including nonworkers change the estimated average of weekly hours?
SELECT year, sum(weight * hours) / sum(weight) AS all_hours,
       sum(workers * workedhours) / nullif(sum(workers), 0) AS hours_among_employed,
       sum(workers) / sum(weight) AS employed_share
FROM panel GROUP BY year ORDER BY year;
