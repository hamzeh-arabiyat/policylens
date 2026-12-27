-- Within each year, how much of the uninsured population lives in each region?
SELECT region, year, sum(weight * uninsured) AS uninsured_people,
       100 * sum(weight * uninsured) / sum(sum(weight * uninsured)) OVER (PARTITION BY year) AS share_pct
FROM panel GROUP BY region, year ORDER BY year, region;
