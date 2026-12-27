-- What share of the original observations survived each sample rule?
SELECT step, stage, n, removed, 100 * n / first_value(n) OVER w AS retained_pct,
       lag(n) OVER w - n - removed AS flow_error
FROM sample_flow WINDOW w AS (ORDER BY step) ORDER BY step;
