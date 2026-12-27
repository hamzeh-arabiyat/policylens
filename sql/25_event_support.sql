-- Which cohorts contribute to each event time, and how thin is the treated support?
SELECT comparison, outcome, event, count(DISTINCT cohort) AS cohorts,
       min(cohort) AS earliest, max(cohort) AS latest, sum(states) AS treated_states
FROM cohort_time GROUP BY comparison, outcome, event ORDER BY comparison, outcome, event;
