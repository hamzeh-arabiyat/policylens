-- How much does state clustering change the standard error and interval width?
SELECT c.outcome, c.b - h.b AS coefficient_shift, c.se / nullif(h.se, 0) AS se_ratio,
       (c.hi - c.lo) / nullif(h.hi - h.lo, 0) AS width_ratio,
       (h.p < 0.05) AS person_reject, (c.p < 0.05) AS cluster_reject
FROM model_result AS c JOIN model_result AS h USING (outcome)
WHERE c.spec = 'clustered' AND h.spec = 'original' ORDER BY c.outcome;
