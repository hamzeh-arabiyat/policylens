"""Run the read-only PolicyLens SQL portfolio against the released aggregate layer."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
RELEASE = ROOT / "web" / "public" / "data" / "results.json"
TABLES = {
    "state_year": "states",
    "group_year": "groups",
    "sample_flow": "flow",
    "model_result": "models",
    "cohort_time": "cohorts",
    "omissions": "loo",
}
Record = dict[str, Any]
QueryResults = dict[str, list[Record]]


def open_release(payload: Record) -> duckdb.DuckDBPyConnection:
    """Materialize a bounded set of aggregate frames once. No private cache is read."""
    db = duckdb.connect(
        ":memory:",
        config={"threads": 2, "enable_external_access": False, "memory_limit": "256MB"},
    )
    try:
        for table, key in TABLES.items():
            frame = pd.DataFrame.from_records(payload[key])
            if frame.empty:
                raise ValueError(f"Empty aggregate table {key}")
            if key == "flow":
                frame.insert(0, "step", range(len(frame)))
            db.register("batch", frame)
            # 'table' is an application constant. No user-submitted SQL or identifiers.
            db.execute(f"CREATE TABLE {table} AS SELECT * FROM batch")
            db.unregister("batch")
        db.execute((SQL / "00_views.sql").read_text(encoding="utf-8-sig"))
    except Exception:
        db.close()
        raise
    return db


def run_all(payload: Record) -> QueryResults:
    results: QueryResults = {}
    with open_release(payload) as db:
        for path in sorted(SQL.glob("[0-9][0-9]_*.sql")):
            if path.stem == "00_views":
                continue
            response = db.execute(path.read_text(encoding="utf-8-sig"))
            columns = [desc[0] for desc in response.description]
            results[path.stem] = [
                dict(zip(columns, values, strict=True)) for values in response.fetchall()
            ]
    return results


def reconcile(payload: Record, results: QueryResults) -> int:
    """Independently recompute selected values with Python arithmetic on the release.

    This is a check on SQL aggregation, joins and denominators. Person-level integrity
    and inference are tested separately in the private pipeline.
    """
    verified = 0

    def compare(actual: float, expected: float, label: str, tolerance: float = 1e-7) -> None:
        nonlocal verified
        if actual is None or not math.isclose(actual, expected, rel_tol=1e-9, abs_tol=tolerance):
            raise ValueError(f"SQL reconciliation failed for {label}: {actual!r} != {expected!r}")
        verified += 1

    def query(prefix: str) -> list[Record]:
        return next(v for name, v in results.items() if name.startswith(prefix + "_"))

    if len(results) != 26 or any(not rows for rows in results.values()):
        raise ValueError("Expected 26 populated analytical queries")
    data = [r for r in payload["states"] if not r["excluded"]]
    meta = payload["meta"]
    cells = {(s["state"], s["year"]): s for s in data}
    expected_cells = len(meta["years"]) * meta["states"]
    compare(len(cells), expected_cells, "included state-year grid")
    compare(len(query("01")), expected_cells, "included state-year query")
    compare(sum(s["n"] for s in data), meta["n"], "sample total")
    compare(sum(s["weight"] for s in data), meta["weight"], "person-year weight total")
    for row in query("01"):
        cell = cells[row["state"], row["year"]]
        compare(
            row["covered_people"],
            (1 - cell["uninsured"]) * cell["weight"],
            "covered count",
            0.001,
        )
    for row in query("03"):
        cell = cells[row["state"], row["year"]]
        compare(
            row["uninsured_people"],
            (1 - cell["anycov"]) * cell["weight"],
            "uninsured count",
            0.001,
        )
    for row in query("06"):
        members = {s["state"] for s in data if s["cohort"] == (row["first_positive"] or 0)}
        observed = 0
        for state in members:
            years = [s["year"] for s in data if s["state"] == state and s["expand"] == 1]
            observed += (min(years) if years else None) == row["first_full"]
        compare(row["states"], observed, "cohort timing")
    for row in query("14"):
        compare(row["flow_error"] or 0, 0, "attrition flow")
        compare(row["retained_pct"], 100 * row["n"] / meta["raw"], "retained share")
    for row in query("15"):
        for key in ("missing_cells", "missing_policy_or_bls", "disclosed_exclusions"):
            compare(row[key], 0, key)
    for row in query("16"):
        for key in ("sample_delta", "population_delta", "worker_delta"):
            compare(row[key], 0, key, 0.001)
    for row in query("17"):
        for key in ("unmatched", "duplicates"):
            compare(row[key], 0, key)
        compare(row["joined"], meta["states"] + len(meta["excluded"]), "join count")

    def avg(rows: list[Record], field: str, weight: str = "weight") -> float:
        return math.fsum(r[field] * r[weight] for r in rows) / math.fsum(r[weight] for r in rows)

    def annual(prefix: str, year: int) -> Record:
        return next(r for r in query(prefix) if r["year"] == year)

    previous: list[Record] = []
    for year in sorted(meta["years"]):
        rows = [s for s in data if s["year"] == year]
        compare(annual("05", year)["all_hours"], avg(rows, "hours"), "unconditional hours")
        compare(
            annual("05", year)["hours_among_employed"],
            avg(rows, "workedhours", "workers"),
            "worker hours",
        )
        compare(annual("13", year)["mean_exposure"], avg(rows, "expand"), "exposure share")
        compare(
            annual("19", year)["weighted_pct"],
            100 * avg(rows, "anycov"),
            "weighted share",
        )
        compare(
            annual("19", year)["unweighted_pct"],
            100 * avg(rows, "anycov_unweighted", "n"),
            "unweighted share",
        )
        compare(
            sum(r["share_pct"] for r in query("22") if r["year"] == year),
            100,
            "regional shares",
        )
        compare(
            annual("20", year)["range_pp"],
            100 * (max(s["anycov"] for s in rows) - min(s["anycov"] for s in rows)),
            "state dispersion",
        )
        rates = sorted({s["uninsured"] for s in rows}, reverse=True)
        for rank in [x for x in query("12") if x["year"] == year]:
            compare(
                rank["uninsured_rank"],
                rates.index(cells[rank["state"], year]["uninsured"]) + 1,
                "state rank",
            )
        for adopter, arm in [(True, "Adopters"), (False, "Comparison")]:
            selected = [s for s in rows if bool(s["cohort"]) == adopter]
            for number, field, key in [
                ("02", "medicaid", "medicaid_pct"),
                ("04", "employed", "employed_pct"),
            ]:
                value = next(r[key] for r in query(number) if r["year"] == year and r["arm"] == arm)
                compare(value, 100 * avg(selected, field), f"{arm} {field}")
            compare(
                annual("18", year)[arm.lower()],
                100 * avg(selected, "anycov"),
                "cohort coverage",
            )
        if previous:
            shift = 100 * (avg(rows, "anycov") - avg(previous, "anycov"))
            compare(annual("11", year)["insurance_pp"], shift, "annual change")
            parts = annual("23", year)
            compare(
                parts["within_pp"] + parts["composition_pp"],
                shift,
                "midpoint decomposition",
            )
        previous = rows
    for row in query("07"):
        cohort = [
            s
            for s in data
            if s["year"] == row["year"] and bool(s["cohort"]) == (row["arm"] == "Adopters")
        ]
        compare(row["covered_pct"], 100 * avg(cohort, "anycov"), "pre-treatment arm")
    for row in query("08"):
        cohort = [s for s in data if s["cohort"] == row["cohort"]]
        after = [s for s in cohort if s["year"] == row["cohort"] + row["event_time"]]
        before = [s for s in cohort if s["year"] == row["cohort"] - 1]
        compare(
            row["change_pp"],
            100 * (avg(after, "anycov") - avg(before, "anycov")),
            "cohort before-after",
        )
    for row in query("09"):
        by_group = [
            s
            for s in payload["groups"]
            if s["dimension"] == row["dimension"] and s["year"] == row["year"]
        ]
        values = [
            avg([s for s in by_group if s["group"] == g], "anycov")
            for g in {s["group"] for s in by_group}
        ]
        compare(
            row["spread_pp"],
            100 * (max(values) - min(values)),
            "within-dimension spread",
        )
    for row in query("10"):
        all_areas = [s for s in data if s["year"] == row["year"]]
        area = [s for s in all_areas if s["region"] == row["region"]]
        compare(
            row["coverage_gap_pp"],
            100 * (avg(area, "anycov") - avg(all_areas, "anycov")),
            "region gap",
        )
    groups = payload["groups"]
    for row in query("21"):
        panel = [s for s in groups if s["cohort"] == row["arm"] and s["dimension"] == row["dimension"]]

        def share(year: int, panel: list[Record] = panel, category: str = row["category"]) -> float:
            subset = [s for s in panel if s["year"] == year]
            return (
                100
                * next(s["weight"] for s in subset if s["group"] == category)
                / sum(s["weight"] for s in subset)
            )

        compare(
            row["vs_baseline_pp"],
            share(row["year"]) - share(min(meta["years"])),
            "composition",
        )
    for row in query("25"):
        supported = {
            s["cohort"]
            for s in payload["cohorts"]
            if s["comparison"] == row["comparison"]
            and s["outcome"] == row["outcome"]
            and s["event"] == row["event"]
        }
        compare(row["cohorts"], len(supported), "distinct cohort support")
        compare(
            row["treated_states"],
            len({s["state"] for s in data if s["cohort"] in supported}),
            "treated support",
        )
    for row in query("24"):
        compare(row["coefficient_shift"], 0, "HC1 and state CR1 coefficient")
    for row in query("26"):
        peers = [o for o in payload["loo"] if o["outcome"] == row["outcome"]]
        peers.sort(key=lambda peer: (-abs(peer["b"] - row["full_estimate"]), peer["state"]))
        compare(
            row["without_state"],
            peers[row["influence_rank"] - 1]["b"],
            "influence order",
        )
    return verified


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", help="Print one built-in result by number, for example 05.")
    args = parser.parse_args()
    t = time.perf_counter()
    data = json.loads(RELEASE.read_text(encoding="utf-8-sig"))
    results = run_all(data)
    verified = reconcile(data, results)
    print(f"{len(results)} queries, {verified} reconciliation checks, {time.perf_counter() - t:.3f} s")
    if args.show:
        selected = [name for name in results if name.startswith(args.show + "_")]
        if not selected:
            parser.error("Choose a query number from 01 to 26")
        print(pd.DataFrame(results[selected[0]]).to_string(index=False))
    else:
        for name, rows in results.items():
            print(f"{name:<28} {len(rows):>5} rows")


if __name__ == "__main__":
    main()
