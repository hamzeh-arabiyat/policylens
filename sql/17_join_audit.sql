-- Does every supplied jurisdiction have one and only one row in each release year?
WITH grid AS (
    SELECT s.statefip, t.year FROM (SELECT DISTINCT statefip FROM state_year) AS s
    CROSS JOIN (SELECT DISTINCT year FROM state_year) AS t
)
SELECT grid.year, count(DISTINCT grid.statefip) AS expected,
       count(p.statefip) AS joined, count(*) FILTER (WHERE p.statefip IS NULL) AS unmatched,
       count(p.statefip) - count(DISTINCT p.statefip) AS duplicates
FROM grid LEFT JOIN state_year AS p USING (statefip, year)
GROUP BY grid.year ORDER BY grid.year;
