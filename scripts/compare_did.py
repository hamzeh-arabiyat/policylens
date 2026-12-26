"""Independent group-time crosscheck using the established ModernDiD panel estimator."""

import json
from pathlib import Path

import moderndid as md
import numpy as np
import pandas as pd


def check():
    data = json.loads(
        (Path(__file__).resolve().parents[1] / "web/public/data/results.json").read_text(encoding="utf8")
    )
    state = pd.DataFrame(data["states"]).query("excluded == False").copy()
    state["mass"] = state.groupby("state").weight.transform("first")
    print("ModernDiD", md.__version__)
    total = 0
    maximum = 0.0
    for method, label in [("nevertreated", "Never"), ("notyettreated", "Not yet")]:
        for key in ["anycov", "medicaid", "employed", "hours"]:
            m = md.att_gt(
                data=state[["statefip", "year", "cohort", "mass", key]],
                yname=key,
                tname="year",
                gname="cohort",
                idname="statefip",
                panel=True,
                weightsname="mass",
                control_group=method,
                base_period="universal",
                est_method="reg",
                cband=False,
                boot=False,
            )
            refs = {(int(g), int(t)): b for g, t, b in zip(m.groups, m.times, m.att_gt, strict=True)}
            tested = [
                (x["cohort"], x["year"], x["b"])
                for x in data["cohorts"]
                if x["comparison"] == label and x["outcome"] == key and x["event"] != -1
            ]
            delta = [abs(b - refs[g, t]) for g, t, b in tested]
            print(label, key, len(tested), "max absolute difference", max(delta))
            if not np.isfinite(delta).all() or max(delta) > 1e-9:
                raise ValueError("Reference disagreement")
            maximum = max(maximum, max(delta))
            total += len(tested)
    print("Contrasts checked", total, "maximum error", maximum)


if __name__ == "__main__":
    check()
