-- What share of the sample population experienced each exposure status?
SELECT year, sum(weight) FILTER (WHERE expand = 0) AS unexposed_people,
       sum(CASE WHEN expand > 0 AND expand < 1 THEN weight ELSE 0 END) AS partial_people,
       sum(CASE WHEN expand = 1 THEN weight ELSE 0 END) AS full_people,
       sum(weight * expand) / sum(weight) AS mean_exposure
FROM panel GROUP BY year ORDER BY year;
