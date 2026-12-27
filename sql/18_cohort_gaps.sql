-- How far apart are adopter and comparison coverage levels over time?
WITH arms AS (
    SELECT year, arm, 100 * sum(weight * anycov) / sum(weight) AS covered_pct
    FROM panel GROUP BY year, arm
)
SELECT a.year, a.covered_pct AS adopters, c.covered_pct AS comparison,
       a.covered_pct - c.covered_pct AS gap_pp
FROM arms AS a JOIN arms AS c USING (year)
WHERE a.arm = 'Adopters' AND c.arm = 'Comparison' ORDER BY a.year;
