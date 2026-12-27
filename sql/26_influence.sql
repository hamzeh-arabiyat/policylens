-- Whose omission moves each main coefficient the furthest?
WITH impacts AS (
    SELECT l.state, l.outcome, l.b AS without_state, m.b AS full_estimate, l.b - m.b AS shift
    FROM omissions AS l JOIN model_result AS m USING (outcome) WHERE m.spec = 'clustered'
)
SELECT *, row_number() OVER (PARTITION BY outcome ORDER BY abs(shift) DESC, state) AS influence_rank
FROM impacts QUALIFY influence_rank <= 3 ORDER BY outcome, influence_rank;
