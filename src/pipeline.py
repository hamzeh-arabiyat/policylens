"""Private replication entrypoint. Never copy respondent records to web/."""

from __future__ import annotations

import json
import logging
import re
import time

import pandas as pd
import psutil

from .breakdowns import breakdowns, cell_means, sample_summary, state_table
from .data import (
    CACHE,
    CTRL,
    PUBLIC,
    REP,
    ROOT,
    YEARS,
    attrition,
    digest,
    hardware,
    ingest,
    policy,
    require,
    verify,
)
from .linear import moments, run_linear
from .nonlinear import binary
from .staggered import staggered, trends

DEFINITIONS = {
    "YEAR, SAMPLE": "ACS one-year samples, 2010–2019. Respondents are not linked across years.",
    "STATEFIP": "State of residence, joined to calendar-year expansion and BLS unemployment.",
    "AGE": "19–64 at interview. Linear and quadratic terms enter the regression.",
    "EDUC": "General code ≤ 6 includes some college under one year. This is a proxy for economic disadvantage.",
    "EDUCD": "62–64 for HS diploma or GED. The strict check excludes 65 (some college under one year).",
    "GQ": "Household codes 1, 2 and 5. Drop institutions and other group quarters.",
    "PERWT": "ACS person weight. Pooled sums represent person-years.",
    "HCOVANY": "Code 2 for reported health insurance at interview. The uninsured indicator is its complement.",
    "HINSCAID": "Code 2 for Medicaid, Medical Assistance or related low-income or disability plans. Survey proxy.",
    "EMPSTAT": "Code 1 indicates employment in the reference week, including those temporarily absent.",
    "UHRSWORK": "Usual hours in the previous 12 months. Zero for current nonworkers in the historical model. Top code 99.",
    "SEX": "Original survey coding. Female indicator equals one at code 2.",
    "RACE": "Black 2, Asian or Pacific Islander 4–6, other or multiple 3 and 7–9. White omitted.",
    "HISPAN": "Indicator for codes 1–4, separate from race.",
    "MARST": "Codes 1 or 2 indicate married with spouse present or absent.",
    "NCHILD": "Own children present in household, top coded at nine.",
    "expand": "Fraction of days in year with expansion in effect, rounded to four decimals.",
    "unemp": "Annual average state unemployment rate in percent, supplied BLS LAUS series.",
    "cohort": "First calendar year with positive exposure, or zero through 2019. Excluded states never enter estimates.",
    "Baseline": "Above or below the state median weighted insurance rate in 2010. Ecological grouping.",
}


def reference(models: list[dict], log: str) -> tuple[list, list]:
    """Read displayed benchmarks only after fitting, never feed them into estimation."""
    log = log[log.index("Linear regression") :]
    lines = re.findall(
        r"^\s*expand\s*\|\s*([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s*$",
        log,
        re.M,
    )
    require(len(lines) == 8, "Unexpected reference table format")
    order = ["employed", "hours", "anycov", "medicaid"]
    rows = []
    for index in (0, 1, 2, 3, 5, 7):
        spec = "original" if index < 4 else ("logit" if index == 5 else "probit")
        outcome = order[index] if index < 4 else "employed"
        match = next(row for row in models if row["spec"] == spec and row["outcome"] == outcome)
        b, se, _, p, lo, hi = map(float, lines[index])
        diff = abs(match["b"] - b)
        se_diff = abs(match["se"] - se)
        ok = (
            max(diff, se_diff, abs(match["lo"] - lo), abs(match["hi"] - hi)) <= 1e-6
            and abs(match["p"] - p) < 0.00051
            and match["n"] == 6099005
        )
        rows.append(
            dict(
                **match,
                ref_b=b,
                ref_se=se,
                ref_p=p,
                ref_lo=lo,
                ref_hi=hi,
                ref_n=6099005,
                diff=diff,
                se_diff=se_diff,
                status="PASS" if ok else "REVIEW",
                explanation="Within printed precision" if ok else "Investigate sample and specification",
            )
        )
    return rows[:4], rows[4:]


def check_controls(coefs: list, log: str) -> None:
    """Verify all 48 reported non-FE slopes including controls and their HC1 SEs."""
    blocks = log.split("Linear regression")[1:5]
    for model, part in zip(["employed", "hours", "anycov", "medicaid"], blocks, strict=True):
        for name in ["expand", "unemp"] + CTRL:
            x = re.search(r"^\s*" + name + r"\s*\|\s*(\S+)\s+(\S+)", part, re.M)
            row = next(i for i in coefs if i["outcome"] == model and i["term"] == name)
            require(
                x and max(abs(row["b"] - float(x[1])), abs(row["se"] - float(x[2]))) <= 1e-6,
                "Control benchmark: " + model + " " + name,
            )


def check_summary(summary: list, log: str) -> None:
    for row in summary:
        match = re.search(r"^\s*" + row["variable"] + r"\s*\|\s*6099005\s+(.+)$", log, re.M)
        require(match is not None, "Missing historical summary")
        for key, value in zip(("mean", "sd", "min", "median", "max"), match[1].split(), strict=True):
            require(
                abs(row[key] - float(value)) < 0.51 * 10 ** (-len(value.partition(".")[2])) + 1e-8,
                "Summary differs: " + row["variable"] + " " + key,
            )


def generate(f: pd.DataFrame, stats: dict, panel: pd.DataFrame) -> dict:
    c = moments(f)
    lin = run_linear(f, c, dict(zip(panel.statefip, panel.state)))
    margins = [row for name in ("logit", "probit") for row in binary(f, c, name)]
    groups = breakdowns(f, c)
    models = lin.pop("models") + margins + groups.pop("models")
    log = (REP / "01_clean_and_model.log").read_text(encoding="utf-8")
    replication, nonlinear = reference(models, log)
    summary = sample_summary(f)
    check_summary(summary, log)
    check_controls(lin["coefficients"], log)
    require(
        all(x["status"] == "PASS" for x in replication + nonlinear),
        "Benchmark mismatch. Inspect private results before refreshing demo",
    )
    states = state_table(c, panel, f)
    metadata = dict(
        raw=stats["raw"],
        household=stats["household"],
        n=len(f),
        states=int(f.statefip.nunique()),
        excluded=sorted(panel[panel.excluded].state.unique().tolist()),
        years=YEARS,
        missing=int(f.isna().any(axis=1).sum()),
        weight=int(f.perwt.sum()),
        some_college=int(f.somecollege.sum()),
        zeroed_positive=int((f.past_hours != f.hours).sum()),
        duplicate_keys=0,
        unmatched=0,
        min_weight=int(f.perwt.min()),
        max_weight=int(f.perwt.max()),
        min_state_n=int(states.n.min()),
        min_group_n=min(x["n"] for x in groups["groups"]),
    )
    return dict(
        meta=metadata,
        flow=attrition(stats),
        states=states.astype(object).where(states.notna(), None).to_dict("records"),
        models=models,
        **lin,
        **groups,
        **staggered(cell_means(c)),
        trends=trends(c),
        replication=replication,
        nonlinear=nonlinear,
        summary=summary,
        dictionary=[dict(variable=k, definition=v) for k, v in DEFINITIONS.items()],
    )


def validate_release(data: dict) -> None:
    require(
        set(data)
        == set(
            "meta flow states models coefficients loo groups subgroups cohorts events att cohort_tests trends replication nonlinear summary dictionary".split()
        ),
        "Unreviewed table",
    )
    schema = json.loads((ROOT / "src/release_schema.json").read_text(encoding="utf8"))
    for key, spec in schema.items():
        rows = [data[key]] if key == "meta" else data[key]
        require(len(rows) == spec["size"], "Unexpected count in " + key)
        allowed = set(spec["fields"])
        require(set().union(*(r.keys() for r in rows)) == allowed, "Unreviewed column in " + key)
        for r in rows:
            if key != "meta":
                require(
                    all(not isinstance(v, (dict, list)) and len(str(v)) <= 250 for v in r.values()),
                    "Unexpected payload",
                )
            if key == "states" and r["excluded"]:
                require(
                    all(
                        r[k] is None
                        for k in (
                            "n",
                            "weight",
                            "workers",
                            "anycov",
                            "anycov_unweighted",
                            "uninsured",
                            "medicaid",
                            "hours",
                            "employed",
                            "workedhours",
                        )
                    ),
                    "Excluded population exposed",
                )
            elif "n" in allowed:
                require(r.get("n") is not None and r["n"] >= 100, "Small cell in " + key)
    require(len(data["meta"]["excluded"]) == 7 and data["meta"]["years"] == YEARS, "Metadata mismatch")
    require(
        data["meta"]["n"] == 6099005 and len(data["states"]) == 510 and len(data["groups"]) < 1000,
        "Unexpected extract or summary grain",
    )
    text = json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=lambda x: x.item()
    )
    require(
        not re.search(r'"(?:serial|pernum|cbserial|perwt|cluster|strata|sample_id)"\s*:', text, re.I),
        "Individual field in public output",
    )


def release(data: dict) -> None:
    validate_release(data)
    text = json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=lambda x: x.item()
    )
    PUBLIC.mkdir(parents=True, exist_ok=True)
    target = PUBLIC / "results.json"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf8")
    tmp.replace(target)


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    start = time.perf_counter()
    require(
        not CACHE.resolve().is_relative_to(ROOT.resolve()), "Use a private cache outside the repository"
    )
    hw = hardware()
    panel = policy()
    key = verify()
    prior = CACHE / f"derived-{key}.parquet"
    warm = prior.exists()
    f, stats = ingest(panel, key)
    elapsed = time.perf_counter() - start
    logging.info("Verified %d observations in %.2fs", len(f), elapsed)
    data = generate(f, stats, panel)
    (CACHE / "candidate.json").write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, default=lambda x: x.item()),
        encoding="utf8",
    )
    release(data)
    mem = psutil.Process().memory_info()
    perf = dict(
        **hw,
        warm=warm,
        n=len(f),
        seconds=time.perf_counter() - start,
        ingest_s=elapsed,
        peak_mb=getattr(mem, "peak_wset", mem.rss) / 2**20,
        data_digest=digest(PUBLIC / "results.json"),
        code={f.name: digest(f) for f in (ROOT / "src").glob("*.py")},
    )
    with (CACHE / "runs.jsonl").open("a") as fp:
        fp.write(json.dumps(perf) + "\n")
    logging.info(
        "Completed in %.2fs, peak working set (Windows) %.1f MiB", perf["seconds"], perf["peak_mb"]
    )


if __name__ == "__main__":
    run()
