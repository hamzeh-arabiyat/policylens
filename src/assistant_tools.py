"""Fixed aggregate lookups shared by the read-only research API.

The browser has an equivalent static implementation. No user-supplied path,
database identifier, formula or generated query is evaluated.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "web" / "public" / "data" / "results.json"
Outcome = Literal["anycov", "medicaid", "employed", "hours"]
Operation = Literal[
    "get_model_results",
    "compare_estimators",
    "get_state_trends",
    "compare_states",
    "get_subgroup_results",
    "get_sample_statistics",
    "get_confidence_intervals",
    "get_robustness_results",
    "get_event_study",
    "get_methodology",
    "get_data_quality",
    "get_source_references",
]
Rows = list[dict[str, Any]]


class ResearchQuery(BaseModel):
    """Only declared operations and applicable filters may be executed."""

    model_config = ConfigDict(extra="forbid", strict=True)
    operation: Operation
    outcome: Outcome | None = None
    spec: str | None = Field(None, pattern=r"^[a-z_]{2,32}$")
    comparison: Literal["Never", "Not yet"] | None = None
    state: str | None = Field(None, pattern=r"^[A-Za-z ]{2,32}$")
    other_state: str | None = Field(None, pattern=r"^[A-Za-z ]{2,32}$")
    year: int | None = Field(None, ge=2010, le=2019)
    dimension: (
        Literal[
            "Age",
            "Sex",
            "Education",
            "Race",
            "Hispanic",
            "Married",
            "Children",
            "Region",
            "Baseline",
        ]
        | None
    ) = None

    @model_validator(mode="after")
    def applicable(self) -> ResearchQuery:
        fields = {
            "get_model_results": {"outcome", "spec"},
            "get_confidence_intervals": {"outcome", "spec"},
            "compare_estimators": {"outcome", "comparison"},
            "get_state_trends": {"state", "year"},
            "compare_states": {"state", "other_state", "year"},
            "get_subgroup_results": {"outcome", "dimension"},
            "get_robustness_results": {"outcome"},
            "get_event_study": {"outcome", "comparison"},
        }.get(self.operation, set())
        if self.model_fields_set - {"operation"} - fields:
            raise ValueError("Filter does not apply to this lookup")
        if "state" in fields and not self.state:
            raise ValueError("Name a state")
        if "other_state" in fields and (not self.other_state or self.other_state == self.state):
            raise ValueError("Choose two different states")
        return self


@lru_cache(maxsize=1)
def release() -> dict[str, Any]:
    payload = json.loads(RELEASE.read_text(encoding="utf-8-sig"))
    primary = [r for r in payload["models"] if r["spec"] == "clustered"]
    if len(primary) != 4 or any(
        r["n"] != payload["meta"]["n"] or not r["lo"] <= r["b"] <= r["hi"] for r in primary
    ):
        raise ValueError("Invalid release")
    return payload


def lookup(query: ResearchQuery) -> dict[str, Any]:
    """Return table provenance, filters and aggregate records in their native units."""
    data = release()
    op = query.operation
    outcome = query.outcome or "anycov"
    comparator = query.comparison or "Never"
    spec = query.spec or "clustered"
    fields = query.model_dump(exclude_none=True)
    records: Rows
    source = ""
    if op in {"get_model_results", "get_confidence_intervals"}:
        source = "models"
        records = [r for r in data[source] if r["outcome"] == outcome and r["spec"] == spec]
        fields.update(outcome=outcome, spec=spec)
    elif op == "compare_estimators":
        source = "models + att"
        records = [
            r
            for r in data["models"]
            if r["outcome"] == outcome and r["spec"] in {"original", "clustered"}
        ]
        records += [
            dict(r, spec="group_time")
            for r in data["att"]
            if r["outcome"] == outcome and r["comparison"] == comparator
        ]
        fields.update(outcome=outcome, comparison=comparator)
    elif op in {"get_state_trends", "compare_states"}:
        source = "states"
        names = {s for s in (query.state, query.other_state) if s}
        records = [
            r
            for r in data[source]
            if r["state"] in names
            and not r["excluded"]
            and (query.year is None or r["year"] == query.year)
        ]
        if {r["state"] for r in records} != names:
            raise LookupError("Unknown or excluded jurisdiction")
    elif op == "get_subgroup_results":
        source = "subgroups"
        records = [
            r
            for r in data[source]
            if r["outcome"] == outcome and (query.dimension is None or r["dimension"] == query.dimension)
        ]
        fields.update(outcome=outcome)
    elif op == "get_sample_statistics":
        source, records = "summary", data["summary"]
    elif op == "get_robustness_results":
        source = "models"
        records = [r for r in data[source] if r["outcome"] == outcome]
        fields.update(outcome=outcome)
    elif op == "get_event_study":
        source = "events"
        records = [r for r in data[source] if r["comparison"] == comparator and r["outcome"] == outcome]
        fields.update(outcome=outcome, comparison=comparator)
    elif op == "get_methodology":
        source, records = "dictionary", data["dictionary"]
    elif op == "get_data_quality":
        source, records = "flow", data["flow"]
    elif op == "get_source_references":
        source = "research design"
        records = [
            {"source": name}
            for name in (
                "IPUMS USA ACS person samples",
                "Supplied KFF Medicaid expansion dates",
                "Supplied BLS unemployment rates",
                "Historical Stata replication log",
            )
        ]
    else:
        raise LookupError("Unknown operation")
    if not records:
        raise LookupError("Filter has no released estimate")
    return {
        "source": source,
        "filters": fields,
        "study_years": data["meta"]["years"],
        "units": "Rate levels and coefficients are fractions. Hours are hours/week. BLS unemployment is percent.",
        "records": records,
    }
