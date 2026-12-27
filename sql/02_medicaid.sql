-- How does reported Medicaid or related coverage evolve across adoption groups?
SELECT arm, year, sum(weight * medicaid) AS covered_people,
       100 * sum(weight * medicaid) / sum(weight) AS medicaid_pct
FROM panel GROUP BY arm, year ORDER BY arm, year;
