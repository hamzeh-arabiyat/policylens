# Privacy and publication review

## Separate locations

The repository contains application code and aggregate research outputs only. The raw Stata extract, gzip, original papers, source log and private preflight directory stay one level above the repository. The research cache and virtual environment default to `~/.policylens-private`. The private study guide is a sibling folder. None belongs on a public server.

The existing research originals reside in a OneDrive-backed Desktop folder. Git exclusions do not control cloud synchronization. The setup leaves the originals where their owner placed them. Confirm who can access that OneDrive location and review applicable institutional storage rules. Never share the enclosing Desktop folder as a way of distributing the demo.

## Disclosure safeguards

- Default-deny rules cover raw and derived data, credentials, databases, local notes and common archives. A Git index scanner separately checks file types, permitted paths, file signatures, token patterns, local paths, attached PDFs and workbook connections.
- The only analytical release is a set of broad statistical tables. A local safeguard requires at least 100 records per reported population cell. The smallest retained state-year has 1,328 respondents. The smallest demographic-by-adoption-by-year summary has 5,038. This floor is a project screen, not a licensing rule or a formal disclosure guarantee.
- Outcomes and denominators for excluded jurisdictions are null. The policy calendar remains visible. No household identifiers, raw weights for individuals, row-level predictions, individual histories or individual data enter the site. The limited map and aggregate filters cannot query the underlying survey.
- `python manage.py validate` checks the public files, static distribution when present and Git index when available. `web/release.mjs` checks the build inputs and generates license notices. Run these controls after changes, inspect `git diff --cached` and review history before publication.

## Terms and attribution

The [IPUMS USA use terms](https://usa.ipums.org/usa/terms.shtml) restrict redistribution of data. This release is designed as research reporting, using estimates and summaries as distinguished from source observations in [IPUMS guidance on aggregates](https://forum.ipums.org/t/can-i-privately-share-a-subset-of-ipums-usa-data/2720). It grants no permission to redistribute extracts. Confirm your current agreement and obtain clarification from IPUMS if the intended release or use falls outside it.

Acknowledge the U.S. Census Bureau as the source of the ACS public-use samples and IPUMS USA at the University of Minnesota as the harmonized data source. Use the version associated with the extract. The original study cites [Ruggles et al., 2025, v16.0](https://doi.org/10.18128/D010.V16.0). Follow [citation and bibliography instructions](https://usa.ipums.org/usa/cite.shtml) when publishing. Original academic materials remain private. The supplied KFF and BLS inputs are represented by state-level policy and labor-market values with attribution. Confirm third-party terms before any new commercial use.

No project repository, data or private materials have been deployed by the build process. No live model verification or paid request is part of the tests.
