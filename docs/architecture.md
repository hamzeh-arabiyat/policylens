# System architecture

```mermaid
flowchart LR
  subgraph Private
    A[ACS Stata extract] --> B[Validation and selection]
    C[Timing, BLS and crosswalk] --> B
    B --> D[Private Parquet]
    D --> E[Weighted estimation and diagnostics]
    L[Archived Stata log] --> F[Replication and disclosure checks]
    E --> F
  end
  subgraph Public
    F --> J[Approved statistical tables]
    J --> Q[DuckDB SQL checks]
    J --> R[PDF, workbook and figures]
    J --> W[React explorer]
    R --> W
    W --> H[Static web distribution]
    J --> A1[Optional local FastAPI]
    W --> T[Offline question router]
  end
```

## Boundaries

- **Computation** runs under Python 3.12. The analytics entry point is [src/pipeline.py](../src/pipeline.py). WLS uses additive cross-products, the likelihood engine reads fixed-effect blocks, and group-time estimation consumes only repeated state means. A separate environment checks point estimates with ModernDiD.
- **Data transfer** uses one [aggregate object](../web/public/data/results.json). A [schema](../src/release_schema.json) pins table sizes and fields. DuckDB validates results in memory. The browser never requests a database or survey file. The site validates the main sample and coefficients on load.
- **Application** uses strict TypeScript, React and hash navigation. D3 geometry and SVG support scalable, keyboard-accessible charts. The map and assistant load on demand. Styles, typefaces, topology and reports are local. A static deployment decouples visitor load from the cost and permissions of statistical fitting.
- **Interpretation** uses typed lookups, fixed templates and unit conventions. The optional FastAPI server receives only selected analytical filters. If explicitly enabled, the provider can select a caution label using a topic ID. The public frontend uses the offline path.
- **Packaging** uses an npm lock, Python pins, branch checks, a Git index scanner and public file allowlists. The demo server binds only to loopback. The container serves the static build on its own internal port. [Deployment notes](deployment.md) cover both.

## Changing the system safely

Add new definitions to the protocol first. Update the Python generator, disclosure review, release schema, TypeScript types, assistant validations, SQL checks and reporting templates together. Add known-effect fixtures and rerun public and private tests. A descriptive filter must never relabel a pooled model as a subgroup model. Preserve the old release and annotate the new version before distributing changes.
