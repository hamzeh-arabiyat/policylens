-- Do sample employment and contextual unemployment move together?
-- BLS unemployment uses another denominator. Never take its complement as ACS employment.
SELECT year, arm, 100 * sum(weight * employed) / sum(weight) AS employed_pct,
       sum(weight * unemp) / sum(weight) AS sample_weighted_bls_pct
FROM panel GROUP BY year, arm ORDER BY year, arm;
