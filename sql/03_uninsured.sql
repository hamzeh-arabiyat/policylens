-- Where are estimated uninsured counts concentrated within each year?
WITH totals AS (
    SELECT state, year, weight * uninsured AS uninsured_people FROM panel
)
SELECT *, 100 * uninsured_people / sum(uninsured_people) OVER (PARTITION BY year) AS share_pct
FROM totals ORDER BY year, uninsured_people DESC;
