-- How many people in each included state-year report any coverage?
SELECT state, year, n, weight AS represented, anycov * 100 AS covered_pct,
       anycov * weight AS covered_people
FROM panel ORDER BY state, year;
