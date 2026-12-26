"""Optional independent replication with one's own extract and public timing tables.

Run from the repository root with python -m scripts.authorized PATH_TO_DTA.
Writes only to the private cache. No original do-file, logs or papers required.
"""

import argparse
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src import data
from src.breakdowns import cell_means
from src.linear import moments, run_linear
from src.nonlinear import binary
from src.staggered import staggered


def recover_inputs(folder: Path, refs: dict):
    """Rebuild the three policy inputs solely from the reviewed state policy columns."""
    x = pd.DataFrame(refs["states"])[
        ["state", "statefip", "year", "expand", "excluded", "date", "unemp"]
    ].copy()
    x["excluded"] = x.excluded.astype(int)
    x = x.rename(columns={"excluded": "early_expander", "date": "expansion_date"})
    x.drop(columns="unemp").to_csv(folder / "expansion_state_year.csv", index=False)
    x.drop(columns=["year", "expand", "unemp"]).drop_duplicates().to_csv(
        folder / "medicaid_expansion_dates.csv", index=False
    )
    x.pivot(index="state", columns="year", values="unemp").add_prefix("y").to_csv(
        folder / "bls_wide.csv"
    )
    return data.policy(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dta", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    data.require(
        not data.CACHE.resolve().is_relative_to(data.ROOT.resolve()), "Choose an external cache"
    )
    data.hardware()
    data.RAW = args.dta.resolve()
    refs = json.loads((data.PUBLIC / "results.json").read_text(encoding="utf8"))
    with TemporaryDirectory() as tmp:
        panel = recover_inputs(Path(tmp), refs)
    stamp = (
        data.digest(data.RAW)
        + data.digest(Path(data.__file__))[:12]
        + data.digest(data.PUBLIC / "results.json")[:12]
    )
    frame, stats = data.ingest(panel, stamp)
    cells = moments(frame)
    results = run_linear(frame, cells, dict(zip(panel.statefip, panel.state)))
    for name in ["logit", "probit"]:
        results["models"].extend(binary(frame, cells, name))
    results.update(staggered(cell_means(cells)))
    out = data.CACHE / "independent.json"
    out.write_text(
        json.dumps(dict(sample=stats, **results), default=lambda x: x.item(), allow_nan=False),
        encoding="utf8",
    )
    print("Private results saved in", out)
    for row in results["models"]:
        if row["spec"] == "original":
            target = next(r for r in refs["replication"] if r["outcome"] == row["outcome"])
            print(row["outcome"], "N", row["n"], "difference from log", row["b"] - target["ref_b"])


if __name__ == "__main__":
    main()
