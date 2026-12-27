-- How quickly did insurance, Medicaid, employment and hours change?
SELECT year, 100 * (anycov - lag(anycov) OVER t) AS insurance_pp,
       100 * (medicaid - lag(medicaid) OVER t) AS medicaid_pp,
       100 * (employed - lag(employed) OVER t) AS employment_pp,
       hours - lag(hours) OVER t AS hours_change
FROM annual WINDOW t AS (ORDER BY year) ORDER BY year;
