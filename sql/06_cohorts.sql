-- How many states belong to each cohort, and when is the first full year observed?
WITH starts AS (
    SELECT statefip, min(year) FILTER (WHERE expand > 0) AS first_positive,
           min(year) FILTER (WHERE expand = 1) AS first_full,
           max((expand BETWEEN 0.00001 AND 0.99999)::INTEGER) AS partial
    FROM panel GROUP BY statefip
)
SELECT first_positive, first_full, count(*) AS states, sum(partial) AS partial_starts
FROM starts GROUP BY first_positive, first_full ORDER BY first_positive, first_full;
