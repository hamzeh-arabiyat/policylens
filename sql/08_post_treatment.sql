-- How do observed cohort means compare to each cohort's own last untreated year?
-- These before-after contrasts include other time effects.
WITH coverage AS (
    SELECT cohort, year - cohort AS event_time,
           100 * sum(weight * anycov) / sum(weight) AS covered_pct
    FROM panel WHERE cohort > 0 GROUP BY cohort, year
)
SELECT post.cohort, post.event_time, post.covered_pct, post.covered_pct - base.covered_pct AS change_pp
FROM coverage AS post JOIN coverage AS base ON post.cohort = base.cohort AND base.event_time = -1
WHERE post.event_time >= 0 ORDER BY post.cohort, post.event_time;
