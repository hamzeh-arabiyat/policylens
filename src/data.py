"""Private, bounded-memory ACS ingestion and reproducible public summary inputs."""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import logging
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.getenv("POLICYLENS_HOME", ROOT.parent))
CACHE = Path(os.getenv("POLICYLENS_CACHE", Path.home() / ".policylens-private"))
PUBLIC = ROOT / "web/public/data"
PACKAGE = HOME / "PolicyLens_Research_Files"
REP = PACKAGE / "01_Replication"
RAW = HOME / "usa_00002.dta"
REQUIRED = "age educ gq empstat uhrswork hcovany hinscaid sex race hispan marst educd nchild statefip year perwt".split()
OUT = ["anycov", "medicaid", "employed", "hours"]
CTRL = "age age2 female black asian otherrace hispanic married nchild hsgrad".split()
YEARS = list(range(2010, 2020))
REGION = {
    "Northeast": [9, 23, 25, 33, 44, 50, 34, 36, 42],
    "Midwest": [17, 18, 26, 39, 55, 19, 20, 27, 29, 31, 38, 46],
    "South": [10, 11, 12, 13, 24, 37, 45, 51, 54, 1, 21, 28, 47, 5, 22, 40, 48],
    "West": [4, 8, 16, 30, 32, 35, 49, 56, 2, 6, 15, 41, 53],
}
EARLY = {6, 8, 9, 11, 27, 34, 53}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def hardware() -> dict:
    CACHE.mkdir(exist_ok=True, parents=True)
    result = dict(
        available_gib=psutil.virtual_memory().available / 2**30,
        cores=psutil.cpu_count(),
        disk_gib=shutil.disk_usage(CACHE).free / 2**30,
    )
    logging.info("Hardware check %s", result)
    require(
        result["available_gib"] >= 4 and result["disk_gib"] >= 2,
        "Close memory intensive applications or choose a larger private cache drive.",
    )
    return result


def digest(file: Path) -> str:
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify() -> str:
    """Require unmodified source package when available. Alternate authorized extracts may omit it."""
    files = [
        RAW,
        REP / "Finalproject_code.do",
        REP / "01_clean_and_model.log",
        *[
            REP / name
            for name in ("expansion_state_year.csv", "medicaid_expansion_dates.csv", "bls_wide.csv")
        ],
    ]
    manifest = PACKAGE / "Manifest.csv"
    if manifest.is_file():
        with manifest.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                p = (PACKAGE / row["Stored path"]).resolve()
                require(
                    p.is_relative_to(PACKAGE.resolve()) and digest(p) == row["SHA256"],
                    "Manifest mismatch: " + p.name,
                )
    key = [digest(p) for p in files]
    gz = PACKAGE / "usa_00002.dta.gz"
    if gz.exists():
        with gzip.open(gz, "rb") as f:
            require(
                hashlib.file_digest(f, "sha256").hexdigest() == key[0], "ACS gzip and local DTA differ"
            )
    return hashlib.sha256("".join(key + [digest(Path(__file__))]).encode()).hexdigest()


def policy(folder: Path = REP) -> pd.DataFrame:
    x = pd.read_csv(folder / "expansion_state_year.csv")
    d = pd.read_csv(folder / "medicaid_expansion_dates.csv")
    b = pd.read_csv(folder / "bls_wide.csv")
    regions = {s: k for k, v in REGION.items() for s in v}
    require(
        set(d.statefip) == set(regions) and d.statefip.is_unique and d.state.is_unique,
        "State key mismatch",
    )
    require(
        set(d.statefip[d.early_expander == 1]) == EARLY and set(d.early_expander) == {0, 1},
        "Early expansion classification",
    )
    require(
        b.state.is_unique
        and set(b.state) == set(d.state)
        and list(b.columns) == ["state", *[f"y{y}" for y in YEARS]],
        "BLS layout mismatch",
    )
    un = b.melt("state", var_name="year", value_name="unemp")
    un.year = un.year.str[1:].astype(int)
    require(un.unemp.between(0, 100).all(), "Invalid BLS rate")
    require(
        len(x) == 510 and not x.duplicated(["statefip", "year"]).any(),
        "Duplicate or incomplete expansion keys",
    )
    x = x.merge(d, on=list(d), validate="many_to_one").merge(
        un, on=["state", "year"], validate="one_to_one"
    )
    require(len(x) == 510, "State-year coverage mismatch")
    a = pd.to_datetime(x.year.astype(str) + "-01-01")
    z = a + pd.DateOffset(years=1)
    dates = pd.to_datetime(x.expansion_date)
    share = (((z - dates) / (z - a)).fillna(0)).clip(0, 1)
    require(
        np.allclose(x.expand, share, atol=0.0000501, rtol=0), "Expansion dates disagree with fractions"
    )
    x["cohort"] = x.year.where(x.expand > 0).groupby(x.statefip).transform("min").fillna(0).astype(int)
    x["region"] = x.statefip.map(regions)
    x["excluded"] = x.pop("early_expander").astype(bool)
    return (
        x.rename(columns={"expansion_date": "date"})
        .sort_values(["statefip", "year"])
        .reset_index(drop=True)
    )


def selected(x: pd.DataFrame) -> pd.Series:
    return x.age.between(19, 64) & (x.educ <= 6) & x.gq.isin([1, 2, 5])


def derive(f: pd.DataFrame) -> pd.DataFrame:
    require(not f[REQUIRED].isna().any().any(), "Missing required value")
    require((f.perwt > 0).all(), "Invalid PERWT")
    domains = {
        "empstat": [1, 2, 3],
        "hcovany": [1, 2],
        "hinscaid": [1, 2],
        "sex": [1, 2],
        "marst": range(1, 7),
        "race": range(1, 10),
        "hispan": range(5),
        "nchild": range(10),
        "uhrswork": range(100),
        "educ": range(7),
        "educd": [
            2,
            10,
            11,
            12,
            13,
            14,
            15,
            16,
            17,
            20,
            21,
            22,
            23,
            24,
            25,
            26,
            30,
            40,
            50,
            60,
            61,
            62,
            63,
            64,
            65,
        ],
    }
    for col, valid in domains.items():
        require(f[col].isin(valid).all(), f"Unexpected code: {col}")
    return pd.DataFrame(
        dict(
            year=f.year,
            statefip=f.statefip,
            perwt=f.perwt,
            age=f.age,
            nchild=f.nchild,
            female=f.sex == 2,
            black=f.race == 2,
            asian=f.race.between(4, 6),
            otherrace=f.race.isin([3, 7, 8, 9]),
            hispanic=f.hispan.between(1, 4),
            married=f.marst.isin([1, 2]),
            hsgrad=f.educd.between(62, 64),
            somecollege=f.educd == 65,
            employed=f.empstat == 1,
            hours=f.uhrswork.where(f.empstat == 1, 0),
            past_hours=f.uhrswork,
            anycov=f.hcovany == 2,
            medicaid=f.hinscaid == 2,
        )
    )


def ingest(panel: pd.DataFrame, key: str) -> tuple[pd.DataFrame, dict]:
    """Persist only derived columns, stripped of household and person identifiers."""
    path = CACHE / f"derived-{key}.parquet"
    meta = path.with_suffix(".json")
    if meta.exists() and path.exists():
        saved = json.loads(meta.read_text())
        if digest(path) == saved["cache_sha"]:
            logging.info("Reusing verified private derived cache")
            return pd.read_parquet(path), saved
    ages = educ = raw = house = 0
    pieces = []
    ids = []
    counts = {}
    years = set()
    with pd.read_stata(
        RAW,
        chunksize=250000,
        convert_categoricals=False,
        columns=REQUIRED + ["sample", "serial", "pernum"],
    ) as rd:
        labels = rd.value_labels()
        require(
            "medicaid" in labels["HINSCAID"][2].lower()
            and "employed" in labels["EMPSTAT"][1].lower()
            and "college" in labels["EDUCD"][65].lower(),
            "Unexpected IPUMS labels",
        )
        for f in rd:
            require(
                all(pd.api.types.is_numeric_dtype(t) for t in f.dtypes) and not f.isna().any().any(),
                "Missing or nonnumeric ACS field",
            )
            require(
                (f["sample"] == f.year.astype("int64") * 100 + 1).all() and f.year.isin(YEARS).all(),
                "Expected one-year ACS only",
            )
            require(
                f.serial.between(1, 99999999).all() and f.pernum.between(1, 9999).all(),
                "Invalid person key",
            )
            ids.append(
                (((f.year.astype("int64") - 2010) * 100000000 + f.serial) * 10000 + f.pernum).to_numpy()
            )
            raw += len(f)
            years.update(f.year.unique())
            a = f.age.between(19, 64)
            ages += a.sum()
            educ += (a & (f.educ <= 6)).sum()
            h = f[selected(f)]
            house += len(h)
            require(h.statefip.isin(panel.statefip).all(), "Unmatched ACS jurisdiction")
            for name in ("educd", "gq"):
                for v, n in f[name].value_counts().items():
                    counts[f"{name}_{v}"] = counts.get(f"{name}_{v}", 0) + int(n)
            pieces.append(derive(h[~h.statefip.isin(EARLY)]))
    require(
        years == set(YEARS) and len(np.unique(np.concatenate(ids))) == raw,
        "Missing year or duplicate person keys",
    )
    del ids
    frame = pd.concat(pieces, ignore_index=True)
    del pieces
    panel = panel[~panel.excluded][["statefip", "year", "expand", "unemp", "cohort"]]
    frame = frame.merge(panel, on=["statefip", "year"], how="left", validate="many_to_one")
    require(
        not frame.isna().any().any() and len(frame[["statefip", "year"]].drop_duplicates()) == 440,
        "Incomplete policy joins",
    )
    frame = frame.sort_values(["statefip", "year"], ignore_index=True)
    tmp = path.with_suffix(".partial")
    frame.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(path)
    stats = dict(
        raw=raw,
        ages=int(ages),
        educ=int(educ),
        household=house,
        n=len(frame),
        codes=counts,
        cache_sha=digest(path),
    )
    meta.write_text(json.dumps(stats))
    return frame, stats


def attrition(stats: dict) -> list[dict]:
    prior = stats["raw"]
    flow = []
    for key, desc in zip(
        ["raw", "ages", "educ", "household", "n"],
        [
            "ACS extract",
            "Age 19–64",
            "EDUC ≤ 6",
            "Household population",
            "Exclude seven early jurisdictions",
        ],
    ):
        flow.append(dict(stage=desc, n=stats[key], removed=prior - stats[key]))
        prior = stats[key]
    return flow
