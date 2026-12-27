-- How do regional coverage and employment compare with the included-state benchmark?
SELECT p.region, p.year, count(*) AS states,
       100 * (sum(p.weight * p.anycov) / sum(p.weight) - a.anycov) AS coverage_gap_pp,
       100 * (sum(p.weight * p.employed) / sum(p.weight) - a.employed) AS employment_gap_pp
FROM panel AS p JOIN annual AS a USING (year)
GROUP BY p.region, p.year, a.anycov, a.employed ORDER BY p.region, p.year;
