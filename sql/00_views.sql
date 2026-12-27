-- Define reusable views. The runner materializes only the small released aggregates.
CREATE VIEW panel AS
SELECT *, CASE WHEN cohort = 0 THEN 'Comparison' ELSE 'Adopters' END AS arm
FROM state_year WHERE NOT excluded;

CREATE VIEW eligible_groups AS
SELECT * FROM group_year WHERE dimension != 'All';

CREATE VIEW annual AS
SELECT year, sum(n)::BIGINT AS observations, sum(weight) AS people,
       sum(weight * anycov) / sum(weight) AS anycov,
       sum(weight * medicaid) / sum(weight) AS medicaid,
       sum(weight * employed) / sum(weight) AS employed,
       sum(weight * hours) / sum(weight) AS hours
FROM panel GROUP BY year;
