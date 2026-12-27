"""Data-bound, paginated research reports. The reader-facing units are explicit on each table."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth

from .report_graphics import (
    BLUE,
    BODY,
    BOLD,
    FIGURES,
    INK,
    LABELS,
    LINE,
    MIST,
    NAVY,
    PALE,
    SLATE,
    TEAL,
    TITLE,
    WIDTH,
    Data,
    Drawing,
    fmt,
    lookup,
    model,
    pval,
    value,
    vector_canvas,
)

H, L, R = 792, 43, 569
W = R - L


class Paper(Drawing):
    """Print layout with bounds checks for paragraphs, labels and table cells."""

    def __init__(self, path: Path, edition: str):
        super().__init__(vector_canvas(path, "PolicyLens / " + edition, H), H)
        self.edition = edition
        self.page = 0
        self.y = 0.0

    def new(self, section: str, title: str) -> None:
        if self.page:
            self.end()
        self.page += 1
        c = self.c
        c.bookmarkPage(f"page{self.page}")
        c.addOutlineEntry(title, f"page{self.page}")
        for n, h in enumerate((8, 14, 19)):
            self.rect(L + 6 * n, 44 - h, 4, h, TEAL if n != 1 else BLUE)
        self.text(L + 24, 43, "PolicyLens", 17, BOLD, NAVY)
        self.text(L + 119, 42, "Healthcare Economics & Policy Analytics", 9.5, BODY, SLATE)
        self.text(R, 42, self.edition.upper(), 9, BOLD, TEAL, "right")
        self.line(L, 55, R, 55, LINE, 1)
        self.text(L, 79, section.upper(), 9.5, BOLD, TEAL)
        self.text(L, 113, title, min(27, W / stringWidth(title, TITLE, 1)), TITLE, NAVY, max_width=W)
        self.y = 132

    def end(self) -> None:
        if self.y > 747:
            raise ValueError(f"{self.edition} page {self.page} overflows at {self.y:.1f}")
        self.line(L, 749, R, 749)
        self.text(
            L, 766, "Medicaid expansion and work     /     United States, 2010–2019", 9, BODY, SLATE
        )
        self.text(R, 766, f"{self.page:02}", 10, BOLD, TEAL, "right")
        self.c.showPage()

    def done(self) -> None:
        self.end()
        self.c.save()

    def para(
        self, body: str, size: float = 11.3, tint: str = INK, after: float = 12, face: str = BODY
    ) -> None:
        self.y = self.paragraph(L, self.y, W, body, size, tint, face) + after

    def paragraph(
        self,
        x: float,
        y: float,
        w: float,
        s: str,
        size: float = 11.3,
        color: str = INK,
        face: str = BODY,
    ) -> float:
        for ln in simpleSplit(s, face, size, w):
            self.text(x, y + size, ln, size, face, color, max_width=w)
            y += size * 1.37
        return y

    def sub(self, title: str) -> None:
        self.text(L, self.y + 15, title, 14.5, BOLD, NAVY, max_width=W)
        self.y += 24

    def box(self, title: str, s: str) -> None:
        n = len(simpleSplit(s, BODY, 11.1, W - 34))
        h = 40 + n * 15.25
        self.rect(L, self.y, W, h, PALE)
        self.rect(L, self.y, 3, h, TEAL)
        self.text(L + 15, self.y + 20, title, 11.6, BOLD, TEAL)
        self.paragraph(L + 15, self.y + 26, W - 34, s, 11.1)
        self.y += h + 12

    def columns(self, left: tuple[str, str], right: tuple[str, str]) -> None:
        bottom = 0.0
        for x, (label, txt) in zip((L, L + W / 2 + 12), (left, right)):
            self.line(x, self.y, x + W / 2 - 12, self.y, TEAL, 1.6)
            self.text(x, self.y + 20, label, 12, BOLD, NAVY, max_width=W / 2 - 12)
            bottom = max(bottom, self.paragraph(x, self.y + 28, W / 2 - 12, txt, 10.9))
        self.y = bottom + 14

    def chart(self, name: str, d: Data) -> None:
        height, draw = FIGURES[name]
        f = W / (WIDTH - 32)
        self.c.saveState()
        self.c.translate(L - 16 * f, H - self.y - height * f + 7 * f)
        self.c.scale(f, f)
        draw(Drawing(self.c, height), d)
        self.c.restoreState()
        self.y += (height - 7) * f + 10

    def table(
        self,
        headers: list[str],
        widths: list[int],
        rows: list[list],
        size: float = 10,
        gap: int = 23,
        left_cols: int = 1,
    ) -> None:
        if sum(widths) != W:
            raise ValueError((headers, sum(widths)))
        self.line(L, self.y, R, self.y, NAVY, 1)
        for i, row in enumerate([headers, *rows]):
            if len(row) != len(widths):
                raise ValueError(f"Unexpected column count on page {self.page}")
            if i == 0 or i % 2 == 0:
                self.rect(L, self.y, W, gap, PALE if i == 0 else MIST)
            x = L
            for j, (field, w) in enumerate(zip(row, widths)):
                fs = size if i else min(size, 9.4)
                font = BOLD if i == 0 or j == 0 else BODY
                left = j < left_cols
                self.text(
                    x + 6 if left else x + w - 6,
                    self.y + gap / 2 + fs * 0.33,
                    field,
                    fs,
                    font,
                    TEAL if i == 0 else INK,
                    "left" if left else "right",
                    w - 10,
                )
                x += w
            self.y += gap
        self.line(L, self.y, R, self.y)
        self.y += 11

    def citation(self, label: str, record: str, url: str) -> None:
        self.text(L, self.y + 11, label, 10.5, BOLD, NAVY, max_width=W)
        self.y = self.paragraph(L, self.y + 16, W, record, 10.2)
        display = url.split("://")[1]
        self.text(L, self.y + 10, display, 9.8, BODY, BLUE, max_width=W)
        x = L + stringWidth(display, BODY, 9.8)
        self.line(L, self.y + 12, x, self.y + 12, BLUE, 0.4)
        self.c.linkURL(url, (L, H - self.y - 14, x, H - self.y + 1), relative=0)
        self.y += 24


def att(d: Data, y: str, comparison: str = "Never") -> Data:
    return lookup(d, "att", outcome=y, comparison=comparison)


def bounds(r: Data) -> str:
    return f"{fmt(r, 'lo')} to {fmt(r, 'hi')}"


def split_states(d: Data) -> tuple[int, int]:
    base = [r for r in d["states"] if not r["excluded"] and r["year"] == 2010]
    treated = sum(bool(r["cohort"]) for r in base)
    return treated, len(base) - treated


def brief(d: Data, path: Path) -> None:
    doc = Paper(path, "Policy brief")
    m = d["meta"]
    ins, med, employment, hours = (model(d, y) for y in LABELS)
    doc.new(
        "Policy evidence     /     Affordable Care Act", "Coverage rose. Changes in work are less clear."
    )
    doc.para(
        f"Did Medicaid expansion change insurance and work? Among {m['n']:,} survey respondents in "
        f"{m['states']} states, a full year of expansion was associated with {value(ins):.2f} percentage points "
        f"more insurance coverage and {value(med):.2f} points more reported Medicaid or related public coverage.",
        12.6,
        NAVY,
        17,
    )
    doc.chart("forest", d)
    doc.columns(
        (
            "What the coverage estimate means",
            f"For every 1,000 comparable adults, the model implies about {round(ins['b'] * 1000):,} more insured. "
            "The categories overlap. The larger Medicaid estimate cannot tell us who switched plans.",
        ),
        (
            "What the labor estimates allow",
            f"Employment could plausibly change by {bounds(employment)} percentage points. The hours interval "
            f"runs from {bounds(hours)} per week. Both include zero and allow effects in either direction.",
        ),
    )
    doc.box(
        "Who is represented?",
        f"The study covers ages 19–64. Its education screen includes adults with a high school education or less "
        f"and {m['some_college'] / m['n']:.1%} with less than one year of college. Education alone cannot identify who qualifies for Medicaid.",
    )
    doc.new("Implications     /     Using the estimates", "What decision-makers can take from the study")
    a, c = split_states(d)
    doc.para(
        f"During 2010–2019, {a} included states expanded Medicaid and {c} did not. "
        "The groups already differed before expansion. That makes a simple comparison after adoption hard to interpret.",
        11.5,
    )
    doc.chart("trends", d)
    f = att(d, "anycov")
    doc.sub("Does the finding depend on the comparison?")
    doc.para(
        f"Comparing adoption cohorts with states that did not expand by 2019 gives a coverage difference of {fmt(f)} "
        f"percentage points (95% interval {bounds(f)}). It averages observed years after adoption, including partial "
        "years. A causal reading requires the groups to have followed comparable trends without expansion."
    )
    doc.columns(
        (
            "For coverage planning",
            "Track the share of people without insurance separately from program enrollment. Validate budgets with enrollment and claims records before counting costs or savings.",
        ),
        (
            "For labor planning",
            "Avoid assuming a workforce gain or loss from these estimates. A placebo test detected an employment gap before expansion. The groups may have been following different labor trends.",
        ),
    )
    doc.para(
        "Hamzeh Arabiyat conducted the original study at Lake Forest College. AI-assisted extensions added "
        "state-level inference and comparisons by adoption year. The technical report documents the assumptions and limitations.",
        9.4,
        SLATE,
        0,
    )
    doc.done()


def technical(d: Data, path: Path) -> None:
    doc = Paper(path, "Technical report")
    m = d["meta"]
    a, c = split_states(d)
    ins, med, employment, hours = (model(d, y) for y in LABELS)
    rows = [ins, med, employment, hours]
    doc.new(
        "Research overview     /     Affordable Care Act",
        "Medicaid expansion, health insurance and work",
    )
    doc.para(
        "How did Medicaid expansion relate to insurance coverage, reported Medicaid participation, employment and weekly hours among working-age adults with limited schooling?",
        13.5,
        NAVY,
        17,
    )
    doc.sub("Abstract")
    doc.para(
        f"The analysis uses {m['n']:,} observations from the 2010–2019 American Community Survey (ACS), "
        f"including {a} states that expanded by 2019 and {c} that did not. A survey-weighted comparison with "
        f"state and year fixed effects links a full year of expansion to {fmt(ins)} percentage points of insurance "
        f"coverage and {fmt(med)} points of Medicaid or related coverage. Estimates for employment "
        f"({fmt(employment)} points) and hours ({fmt(hours)} per week) are less precise."
    )
    doc.para(
        "The extension checks the original Stata results, allows errors to move together within states, "
        "and compares states adopting in different years. Coverage and program participation overlap. "
        "Neither individual enrollment changes nor private insurance displacement can be measured here."
    )
    doc.table(
        ["Primary outcome", "Unit", "Change", "95% interval", "State p"],
        [132, 90, 84, 139, 81],
        [
            [
                LABELS[r["outcome"]],
                "Hours" if r["outcome"] == "hours" else "Points",
                fmt(r),
                bounds(r),
                pval(r["p"]),
            ]
            for r in rows
        ],
        10.5,
        25,
        2,
    )
    doc.para(
        "Points are percentage points. Intervals use state-clustered standard errors and are pointwise. "
        "Each estimate compares full exposure with no exposure, conditional on the original controls.",
        10.1,
        SLATE,
        16,
    )
    doc.box(
        "Scope of the replication",
        f"The original education filter admits {m['some_college']:,} people with some college. "
        "The report keeps that sample for replication and evaluates a stricter definition. The results concern "
        "schooling groups rather than verified Medicaid eligibility.",
    )
    doc.para(
        "Hamzeh Arabiyat conducted the original ECON 330 research at Lake Forest College. The Python replication, "
        "audit, analytical extensions and software used extensive AI assistance. The extension protocol followed "
        "review of the original results and was not prospectively preregistered.",
        10.1,
        SLATE,
    )
    doc.new("Research design     /     Motivation and population", "Why expansion could change work")
    doc.para(
        "Public coverage can reduce the need to keep a job solely for insurance. Income tests can also alter "
        "the return to additional work. In the other direction, improved access to care could help someone stay "
        "employed. The available variables measure insurance and labor supply, leaving those mechanisms unresolved."
    )
    doc.sub("Evidence from earlier studies")
    doc.para(
        "Kaestner and colleagues (2015) studied adults with lower incomes or less schooling. Their analysis links "
        "expansion to larger insurance gains than changes in labor supply. Leung and Mas (2016) studied a narrower "
        "population of childless adults and found no statistically clear employment change. Population definitions, "
        "follow-up periods and treatment measures limit direct comparisons."
    )
    doc.sub("Which population does the study represent?")
    doc.para(
        "The ACS supplies a fresh cross-section each year. Person weights describe the distribution of the "
        "selected population in the retained states. The analysis does not track people over time. State-level "
        "shifts can reflect migration or changes in who meets the sample rules."
    )
    doc.para(
        "California, Colorado, Connecticut, the District of Columbia, Minnesota, New Jersey and Washington are "
        "excluded under the supplied early expansion classification. Results need not apply to those jurisdictions, "
        "later adopters in subsequent years, adults over 64, or the Medicaid-eligible population as a whole."
    )
    doc.sub("Policy timing and the comparison group")
    base = [r for r in d["states"] if r["year"] == 2010 and not r["excluded"]]
    nco = Counter(r["cohort"] for r in base)
    doc.table(
        ["First exposed year", "States", "Last pre-year", "Years with exposure through 2019"],
        [135, 73, 115, 203],
        [[g, nco[g], g - 1, 2020 - g] for g in sorted(nco) if g] + [["None by 2019", c, "n.a.", "0"]],
        10.2,
        22,
    )
    doc.para(
        "The policy file records the first positive calendar-year exposure. Later adopters offer fewer post-policy observations. "
        "The 2019 cohort contributes only the adoption year, so it cannot reveal persistence.",
        10.3,
        SLATE,
    )
    doc.new(
        "Data audit     /     Population and linkage", "What the sample restrictions actually select"
    )
    doc.chart("sample", d)
    doc.sub("What the education code changes")
    strict = model(d, "anycov", "strict")
    doc.para(
        f"EDUC groups attainment broadly. A cutoff of 6 includes EDUCD 65, some college for less than one "
        f"year. These respondents account for {m['some_college'] / m['n']:.1%} of records. Their omission leaves "
        f"{strict['n']:,} observations and a coverage estimate of {fmt(strict)} percentage points "
        f"(95% interval {bounds(strict)})."
    )
    doc.para(
        "The original diploma indicator marks EDUCD 62 through 64. A zero combines people below a diploma "
        "with those who began college. The subgroup analysis separates those categories. No income, family "
        "poverty ratio or verified program eligibility test enters this definition."
    )
    doc.sub("Linkage and representativeness")
    doc.para(
        "The state crosswalk aligns KFF timing and BLS unemployment rates across 51 jurisdictions and ten "
        "years. A unique state-year record supplies both values to each person. Removing early jurisdictions "
        "leaves a balanced panel of state aggregates. The microdata remain repeated cross-sections."
    )
    doc.para(
        "PERWT weights individuals within survey years. Pooled weights describe person-years. They cannot be read as a count of unique adults.",
        10.2,
        SLATE,
    )

    doc.new("Data audit     /     Outcome definitions", "What the survey can and cannot measure")
    doc.sub("Insurance at interview")
    doc.para(
        "HCOVANY equals 2 for an insured respondent. The uninsured indicator is its complement, so the "
        f"same linear model implies an uninsured difference of {-value(ins):+.2f} percentage points. HINSCAID "
        "equals 2 for reported Medicaid, Medical Assistance or another government plan tied to low income or "
        "disability. It does not provide an administrative count of Medicaid enrollees."
    )
    doc.para(
        "Insurance categories can overlap. Some adults might have held a different plan before adoption or "
        "have multiple coverage types at interview. The aggregate gap between Medicaid and any coverage does "
        "not identify transitions or the amount of private coverage displaced."
    )
    doc.sub("Work in two reference periods")
    doc.para(
        f"EMPSTAT equals 1 for employment in the survey reference week. UHRSWORK asks about usual "
        f"weekly hours during weeks worked over the preceding 12 months. The replication sets usual hours to "
        f"zero for everyone outside current employment. That rule replaces positive hours for "
        f"{m['zeroed_positive']:,} respondents in the retained sample."
    )
    doc.table(
        ["Hours specification", "N", "Hours/week", "95% interval", "State p"],
        [165, 88, 85, 120, 68],
        [
            [label, f"{r['n']:,}", fmt(r, digits=3), bounds(r), pval(r["p"])]
            for label, r in [
                ("Original composite", hours),
                ("Currently employed", model(d, "hours", "employed_hours")),
                ("Past-year hours field", model(d, "hours", "past_hours")),
            ]
        ],
        10,
        24,
    )
    doc.para(
        "The original outcome combines the extensive margin of working at all with usual hours among "
        "current workers. Conditioning on employment can change the people being compared. The past-year "
        "field retains zero codes for those outside its universe. Neither variant measures actual hours during survey week."
    )
    doc.box(
        "Implication for interpretation",
        "The labor estimates describe work status and proxies for hours. They cannot establish effects on wages, "
        "annual earnings, productivity or an individual worker's schedule. Administrative payroll histories or "
        "longitudinal survey data would help distinguish those responses.",
    )
    doc.new("Replication     /     Weighted least squares", "Reconstructing the historical estimates")
    doc.sub("Original specification")
    doc.para(
        "For each outcome, the replication minimizes the sum of squared residuals weighted by each person's "
        "ACS weight. State intercepts capture time-invariant differences. Year intercepts capture shocks shared "
        "by all states. The three binary outcomes use linear probability models. Hours use the same linear design."
    )
    doc.box(
        "Model for a person in state s and calendar year t",
        "Outcome = state effect + year effect + b × exposure + demographic controls + unemployment coefficient × state unemployment + residual.",
    )
    doc.para(
        "The covariates are age, age squared, female sex, indicators for Black, Asian or Pacific Islander and "
        "other race, Hispanic origin, marriage, number of own children, the diploma or GED indicator and the annual "
        "state unemployment rate. Race and Hispanic origin can overlap."
    )
    doc.sub("Do the point estimates and person-level errors agree?")
    rep = [lookup(d, "replication", outcome=y) for y in LABELS]
    doc.table(
        ["Outcome", "Stata b", "Python b", "Stata SE", "Python SE", "Absolute gap"],
        [106, 81, 81, 81, 81, 96],
        [
            [
                LABELS[r["outcome"]],
                f"{r['ref_b']:.7f}",
                f"{r['b']:.7f}",
                f"{r['ref_se']:.7f}",
                f"{r['se']:.7f}",
                f"{abs(r['b'] - r['ref_b']):.2e}",
            ]
            for r in rep
        ],
        9.9,
        24,
    )
    doc.para(
        "The gap compares coefficients in probability units or hours. SE denotes the person-level robust standard "
        "error. The printout rounds both the coefficient and its uncertainty. A printed p value of 0.000 indicates rounding.",
        10,
        SLATE,
    )
    doc.para(
        f"The largest absolute standard error difference is {max(abs(r['ref_se'] - r['se']) for r in rep):.2e}. "
        f"The replication tolerance is 0.000001 in the original units. The workbook preserves the numerical "
        f"comparisons and sample sizes. Agreement tests implementation, leaving identification as a separate issue."
    )
    doc.para(
        "The weighted comparisons use the same person-level exposure, outcomes and sample. The code "
        "independently estimates coefficients before reading the benchmark. Printed rounding explains the "
        "small numerical differences in the table.",
        10.4,
        SLATE,
    )
    doc.new("Inference     /     Policy assignment", "The policy varies across states")
    doc.chart("forest", d)
    doc.para(
        f"The original model treats individual scores as independent. People in the same state share policies "
        f"and economic shocks, including shocks that persist across years. The revised calculation adds scores "
        f"within each of {m['states']} states before measuring their dispersion. Coefficients stay fixed."
    )
    doc.table(
        ["Outcome", "HC1 SE", "CR1 SE", "Ratio", "State p", "Holm p", "Wild p"],
        [114, 73, 73, 59, 70, 70, 67],
        [
            [
                LABELS[y],
                fmt(model(d, y, "original"), "se", 3, False),
                fmt(model(d, y), "se", 3, False),
                f"{model(d, y)['se'] / model(d, y, 'original')['se']:.1f}x",
                pval(model(d, y)["p"]),
                pval(model(d, y)["holm"]),
                pval(model(d, y)["wild"]),
            ]
            for y in LABELS
        ],
        10.1,
        22,
    )
    doc.para(
        "SE units are percentage points or hours. HC1 adjusts for heteroskedasticity. CR1 adds clustering with a "
        "finite-sample correction. The state p value uses 43 degrees of freedom. Holm adjusts the four primary tests. "
        "Wild p is a separate null-imposed bootstrap check.",
        10.1,
        SLATE,
    )
    doc.para(
        "Clustering allows arbitrary dependence inside a state. Cross-state shocks and nonrandom policy adoption can still bias inference.",
        10.5,
    )
    doc.new("Identification     /     Pre-policy paths", "Were the two groups moving together?")
    doc.chart("trends", d)
    doc.para(
        "The descriptive comparison groups all states by their eventual status in 2019. From 2010 through "
        "2013, no included state had adopted. The table measures how the difference between future adopters "
        "and comparison states changed during that common pre-period."
    )

    def drift(out: str, kind: str) -> str:
        def delta(group: str) -> float:
            def get(year: int) -> float:
                return lookup(d, "trends", outcome=out, year=year, cohort=group)[kind]

            return get(2013) - get(2010)

        return f"{(delta('Adopters') - delta('Comparison')) * (1 if out == 'hours' else 100):+.3f}"

    doc.table(
        ["Outcome", "Units", "Raw gap change", "Adjusted gap change"],
        [137, 106, 138, 145],
        [
            [LABELS[y], "Hours" if y == "hours" else "Points", drift(y, "raw"), drift(y, "adjusted")]
            for y in LABELS
        ],
        10.3,
        22,
        2,
    )
    doc.para(
        "Adjustment removes fitted demographic differences and restores the grand mean. These are descriptive "
        "changes in percentage points or hours. A shared national trend can coexist with state-specific departures.",
        10,
        SLATE,
    )
    doc.para(
        "Short pre-periods give tests little power to detect drift. A shared pre-policy path does not establish "
        "the unobserved path after adoption. A visible gap merits examination of composition and timing.",
        10.7,
    )
    doc.new("Identification     /     Staggered adoption", "How adoption cohorts change the question")
    doc.para(
        "The original design asks how much an outcome changes as exposure goes from zero to a full year. "
        "The exposure fraction equals the share of days covered in the calendar year. Six states have partial "
        "transition years. The linear model assumes a constant slope in that share."
    )
    doc.para(
        "A conventional two-way fixed-effects design may use already-treated states to benchmark later "
        "adopters. As Goodman-Bacon (2018) explains for binary adoption, evolving responses can distort this "
        "comparison. Fractional exposure adds a separate functional-form assumption."
    )
    doc.sub("A complementary group-time design")
    doc.para(
        "Following the group-time logic of Callaway and Sant'Anna (2021), define each cohort by its first "
        "positive year g, including partial years. Compare the change in its outcome from g minus one to calendar "
        "year t against the corresponding change for comparison states. The unit of comparison is a state's "
        "weighted mean in a repeated cross-section. Individuals need not return."
    )
    doc.box(
        "How the comparison is weighted",
        "Within each state-year, person weights determine means. Across states, 2010 population shares stay fixed. "
        "Each supported post-adoption cohort-year receives weight proportional to its cohort's 2010 population. Early "
        "adopters therefore contribute more observed post-policy years.",
    )
    doc.sub("Two comparison populations")
    doc.para(
        "The main comparison uses states that had not expanded by the end of 2019. The alternative also "
        "allows later adopters until they enter treatment. A control must remain untreated through the later of "
        "the cohort's adoption year and the year being compared."
    )
    doc.para(
        "This unadjusted estimator changes the timing rule, population weights, comparisons and covariate "
        "adjustments together. The resulting average treatment effect on treated cohorts (ATT) targets the "
        "supported treated years. Comparing it with the fractional coefficient tests sensitivity to design choices."
    )
    doc.para(
        "For a concrete example, the 2015 cohort's year-zero comparison subtracts the control states' "
        "2014 to 2015 change from the cohort's own 2014 to 2015 change. Because some states expanded "
        "midyear, the contrast mixes different durations of coverage.",
        10.6,
        SLATE,
    )
    doc.new("Identification     /     Event time", "Coverage before and after adoption")
    doc.chart("events", d)
    eventset = [r for r in d["events"] if r["outcome"] == "anycov" and r["comparison"] == "Never"]
    first = min(eventset, key=lambda r: r["event"])
    last = max(eventset, key=lambda r: r["event"])
    doc.para(
        f"At event year {first['event']}, only {first['states']} adopting states contribute. Its positive insurance "
        f"contrast ({fmt(first)} points) cautions against reading the entire pre-period as flat. By year +{last['event']}, "
        "only the earliest cohort contributes. The changing mix can look like policy dynamics."
    )
    doc.para(
        f"A joint test of leads –4, –3 and –2 relative to –1 yields p = {pval(att(d, 'anycov')['pre_p'])} for "
        f"insurance and p = {pval(att(d, 'medicaid')['pre_p'])} for Medicaid. The null is that all three pre-policy "
        "contrasts are zero. These tests do not guarantee parallel trends."
    )
    doc.para(
        "A causal interpretation also requires no anticipation, stable sample composition and no spillovers "
        "between comparison groups. The design cannot rule out concurrent state reforms or migration.",
        10.6,
    )

    doc.new("Identification     /     Sensitivity", "What changes under a different design?")
    doc.sub("Pooled post-adoption estimates")
    doc.table(
        ["Outcome", "Comparison", "ATT", "95% interval", "Post p", "Lead p"],
        [109, 101, 62, 115, 68, 71],
        [
            [
                LABELS[y],
                "No expansion" if method == "Never" else "Not yet",
                fmt(r),
                bounds(r),
                pval(r["p"]),
                pval(r["pre_p"]),
            ]
            for y in LABELS
            for method in ["Never", "Not yet"]
            for r in [att(d, y, method)]
        ],
        9.8,
        22,
        2,
    )
    doc.para(
        "Intervals are in percentage points or weekly hours. No expansion means through 2019. Lead p tests "
        "three pre-policy contrasts together. The conditional weights and available comparisons change with support.",
        10,
        SLATE,
    )
    doc.sub("Could modest trend differences change the result?")
    doc.para(
        "Suppose adopters' untreated outcomes would have moved differently by 0.25 percentage points "
        "per year, or 0.10 hours for labor supply. The ranges below perturb the pooled estimate in both directions "
        "for the elapsed time since baseline. These are illustrative assumptions, not confidence bounds."
    )
    doc.table(
        ["Outcome", "Original ATT", "Low scenario", "High scenario", "Annual break-even"],
        [116, 92, 98, 98, 122],
        [
            [LABELS[y], fmt(r), fmt(r, "drift_low"), fmt(r, "drift_high"), fmt(r, "break_even_drift", 3)]
            for y in LABELS
            for r in [att(d, y)]
        ],
        10,
        22,
    )
    doc.para(
        f"Using the states without expansion by 2019 as controls, average time from baseline is "
        f"{att(d, 'anycov')['average_duration']:.2f} years. Break-even is the annual differential drift that would "
        "erase the point estimate. Both insurance estimates remain positive in these scenarios. Each labor range "
        "crosses zero. Larger differences or nonlinear trends are still possible.",
        10.6,
    )
    doc.new("Robustness     /     Alternative specifications", "Which coverage estimates hold up?")
    doc.chart("robustness", d)
    trend = model(d, "anycov", "trends")
    uw = model(d, "anycov", "unweighted")
    adj = model(d, "anycov", "adjusted")
    doc.para(
        f"State trends reduce the estimate from {fmt(ins)} to {fmt(trend)} percentage points. Trends allow "
        "different linear paths but can absorb gradual policy responses. Equal weighting gives "
        f"{fmt(uw)} points, shifting emphasis toward states and people sampled more intensely."
    )
    doc.para(
        f"State unemployment may itself respond to policy. Removing that control gives {fmt(adj)} points. "
        "This check cannot rule out other state policies or regional changes that coincide with adoption."
    )
    doc.para(
        "Any exposure treats partial years as one. The first-full-year indicator treats them as zero. Dropping "
        "those years avoids both assignments. The shorter window uses 2012–2018. The placebo uses only 2010–2013.",
        10.3,
        SLATE,
    )
    doc.new("Robustness     /     Labor market tests", "A placebo raises a caution about employment")
    pl = model(d, "employed", "placebo")
    doc.para(
        "Pretend every eventual adopter began expansion in 2012. Within 2010–2013, no included state had yet "
        "implemented the policy. A difference in this test cannot be a response to actual implementation."
    )
    doc.table(
        ["False 2012 start", "Change", "95% interval", "State p"],
        [155, 108, 152, 111],
        [
            [LABELS[y], fmt(r, digits=3), bounds(r), pval(r["p"])]
            for y in LABELS
            for r in [model(d, y, "placebo")]
        ],
        10,
        23,
    )
    doc.para(
        f"The employment contrast is {fmt(pl, digits=3)} percentage points (p = {pl['p']:.4f}). It is larger "
        "than the main employment estimate. This calendar-time comparison pools eventual adopters, whereas the "
        "lead test aligns states by adoption year. Their differing results caution against a strong claim about work."
    )
    doc.sub("Does the probability model matter?")
    doc.table(
        ["Employment model", "Change (pts)", "95% interval", "State p"],
        [155, 108, 152, 111],
        [
            [label, fmt(r, digits=3), bounds(r), pval(r["p"])]
            for label, r in [
                ("Linear probability", employment),
                ("Logit margin", model(d, "employed", "logit_clustered")),
                ("Probit margin", model(d, "employed", "probit_clustered")),
            ]
        ],
        10,
        22,
    )
    doc.para(
        "The nonlinear rows average individual derivatives with respect to exposure, weighted by PERWT. "
        "These are local slopes. They need not equal a discrete change from zero to one. Their intervals also "
        "include zero and leave meaningful changes possible."
    )
    doc.box(
        "Why precision matters",
        f"The main employment interval spans {value(employment, 'hi') - value(employment, 'lo'):.2f} percentage points. "
        f"A planner assuming exactly zero change would overlook this uncertainty. No equivalence margin was "
        f"specified, and lack of significance cannot establish that a policy has no effect.",
    )
    doc.new("Exploratory analysis     /     Equity", "Do coverage responses vary across groups?")
    doc.chart("equity", d)
    age = sorted(
        [r for r in d["subgroups"] if r["dimension"] == "Age" and r["outcome"] == "anycov"],
        key=lambda r: r["group"],
    )
    doc.para(
        f"The insurance estimate is {fmt(age[0])} points at ages 19–44 and {fmt(age[1])} points at ages "
        f"45–64. The difference is {value(age[0]) - value(age[1]):.2f} points. The adjusted equality-test "
        f"p value is {age[0]['q']:.5f}. Overlap between individual intervals cannot substitute for that test."
    )
    tests = {(r["dimension"], r["outcome"]): r["q"] for r in d["subgroups"]}
    n_sig = sum(v < 0.05 for v in tests.values())
    doc.para(
        f"Across {len(tests)} outcome-by-dimension equality tests, {n_sig} have Benjamini–Hochberg adjusted "
        "p values below 0.05. Each model allows all control coefficients and fixed effects to vary by group. "
        "State-level scores retain the covariance across groups."
    )
    doc.para(
        "These comparisons are exploratory. Race categories are broad, Hispanic origin overlaps them, and household "
        "characteristics can respond to policy. A larger estimated gain need not imply that a pre-existing gap closed.",
        10.6,
        SLATE,
    )
    doc.new("Exploratory analysis     /     Geography", "Which comparisons drive the results?")
    doc.sub("Refitting the primary model without each state")
    omission = []
    for y in LABELS:
        vals = [r for r in d["loo"] if r["outcome"] == y]
        low, high = min(vals, key=lambda r: r["b"]), max(vals, key=lambda r: r["b"])
        omission.append(
            [LABELS[y], fmt(low, digits=3), low["state"], fmt(high, digits=3), high["state"]]
        )
    doc.table(
        ["Outcome", "Minimum", "State removed", "Maximum", "State removed"],
        [104, 77, 132, 79, 134],
        omission,
        10,
        24,
    )
    doc.para(
        "Each minimum and maximum comes from a different one-state omission. Coverage estimates remain positive. "
        "Omitting one state at a time cannot reveal bias from several states experiencing a common shock. The "
        "workbook reports all refits with intervals."
    )
    doc.sub("Comparing cohorts in the first year of exposure")

    def start(g: int, key: str) -> Data:
        return lookup(d, "cohorts", comparison="Never", cohort=g, event=0, outcome=key)

    doc.table(
        ["Year", "States", "Any insurance", "Medicaid", "Employment", "Hours"],
        [64, 62, 119, 95, 100, 86],
        [[g, nco[g], *[fmt(start(g, y), digits=3) for y in LABELS]] for g in sorted(nco) if g],
        10.3,
        23,
    )
    doc.para(
        "Both tables use percentage points for binary outcomes and hours per week for labor supply. The second "
        "table compares cohort-specific changes with states that did not expand by 2019. Partial exposure counts "
        "as year zero, so cohort contrasts also capture differences in implementation dates.",
        10,
        SLATE,
    )
    doc.box(
        "A small number of treated states can be misleading",
        f"The 2016 and 2019 cohorts each have only two adopting states. An exploratory joint test comparing "
        f"coverage at adoption gives p = {lookup(d, 'cohort_tests', outcome='anycov', comparison='Never')['p']:.4f}. "
        "Few treated states can make these intervals too narrow. Treat cohort rankings as descriptive.",
    )
    doc.new("Interpretation     /     Implications and limits", "What the findings support")
    doc.sub("Coverage and the scale of the estimates")
    doc.para(
        f"For 1,000 otherwise comparable adults, the primary model implies approximately "
        f"{round(ins['b'] * 1000)} additional insured people. The 95% interval corresponds to roughly "
        f"{round(ins['lo'] * 1000)} to {round(ins['hi'] * 1000)}. The associated change in reported Medicaid or "
        f"related coverage is about {round(med['b'] * 1000)} per 1,000. These are two overlapping population-level "
        "contrasts, not a forecast of unique people served."
    )
    doc.para(
        "Programs evaluating access should track uninsured status independently of public-plan enrollment. "
        "Linking verified enrollment histories to benefit design and utilization would help distinguish newly "
        "insured people from those who changed plans. This extract lacks those links."
    )
    doc.sub("What remains uncertain")
    doc.para(
        "States chose whether and when to expand. The design cannot separate expansion from every contemporaneous "
        "change, such as outreach, marketplace uptake, local labor shocks or changes in reporting. State and year "
        "effects remove stable state differences and shared time shocks. Neither addresses all time-varying confounding."
    )
    doc.para(
        "Annual exposure cannot identify the exact policy dose at interview. Self-reports can misclassify assistance "
        "plans. Focusing on education does not recover the effect for everyone newly eligible. Hours among current workers "
        "may reflect selection. Positive pre-policy coverage contrasts at sparse horizons and the employment placebo "
        "both limit a causal reading."
    )
    doc.box(
        "Conclusion",
        "The coverage association persists across the main timing rules, the stricter education definition and "
        "the cohort comparison. The labor estimates allow changes in either direction. These data cannot establish "
        "an individual insurance transition, a clinical benefit or a budget impact.",
    )
    doc.para(
        "A cost-effectiveness analysis would additionally need comparable spending, health outcomes, quality-of-life "
        "weights and a defensible follow-up horizon. The study provides none of those quantities.",
        10.2,
        SLATE,
    )

    doc.new("Technical appendix A     /     Estimation", "Estimation and independent checks")
    doc.sub("Weighted regression")
    doc.para(
        "Let X denote the design matrix, W the diagonal matrix of person weights, y the outcome and e the "
        "fitted residual. The estimator solves X'WX b = X'Wy. A local design with the control variables and "
        "an intercept suffices within each state-year because exposure, unemployment and fixed effects are "
        "constant there. Summing mapped cross-products recovers the full normal equations."
    )
    doc.para(
        "Let B be the inverse of X'WX on the identified subspace. Person scores equal the design vector "
        "times the weighted residual. HC1 uses the sum of their outer products between B and its transpose "
        "with multiplier N/(N – k). CR1 first adds scores within states and uses G/(G – 1) × (N – 1)/(N – k). "
        "Here k denotes design rank and G counts states."
    )
    doc.sub("Resampling and tests")
    doc.para(
        "The restricted wild bootstrap imposes a zero exposure slope, assigns each state a random sign, "
        "and recalculates a studentized slope. The two-sided p value adds one to both the exceedance count "
        "and the 9,999 draws. The cluster correction cannot guarantee accurate tests with few treated states."
    )
    doc.para(
        "Group-time inference centers each state's change on the corresponding treated or comparison mean. "
        "The influence vectors share a common state index across cells. After scaling by the square root of "
        "G/(G – 1), the weighted sum accounts for common controls. A three-restriction Wald test uses "
        "the F distribution with 3 and 43 degrees of freedom."
    )
    supported = sum(r["event"] != -1 for r in d["cohorts"])
    doc.box(
        "Independent point-estimate check",
        f"ModernDiD 0.4.1 independently verified {supported} nonreference group-time contrasts "
        "in the archived validation run. Its full joint pre-test encountered a singular covariance matrix. The three-lead "
        "test in this report addresses a narrower question. The comparison checks coefficients only. It does not validate standard errors.",
    )
    doc.new("Technical appendix B     /     Supporting tables", "Sample means and nonlinear checks")
    labels = [
        "Employed",
        "Weekly hours",
        "Insured",
        "Medicaid",
        "Exposure",
        "Unemployment (%)",
        "Age (years)",
        "Female",
        "Black",
        "Asian or Pacific Islander",
        "Other race",
        "Hispanic",
        "Married",
        "Own children",
        "Diploma or GED",
    ]
    keys = "employed hours anycov medicaid expand unemp age female black asian otherrace hispanic married nchild hsgrad".split()
    doc.table(
        ["Variable", "Mean", "Std. dev.", "Min", "Median", "Max"],
        [172, 78, 77, 60, 77, 62],
        [
            [
                name,
                f"{r['mean']:.4f}",
                f"{r['sd']:.4f}",
                f"{r['min']:g}",
                f"{r['median']:g}",
                f"{r['max']:g}",
            ]
            for name, key in zip(labels, keys)
            for r in [lookup(d, "summary", variable=key)]
        ],
        9.7,
        18,
    )
    doc.para(
        f"Unweighted estimates for {m['n']:,} observations match the scale of the original descriptive "
        "table. Binary means are proportions. Among selected adults, the diploma variable excludes people "
        "with some college. The number of own children is top-coded at nine.",
        10,
        SLATE,
    )
    doc.sub("Employment margins in probability units")
    doc.table(
        ["Model", "Stata margin", "Python margin", "Stata SE", "Python SE"],
        [105, 110, 111, 95, 105],
        [
            [
                r["spec"].title(),
                f"{r['ref_b']:.7f}",
                f"{r['b']:.7f}",
                f"{r['ref_se']:.7f}",
                f"{r['se']:.7f}",
            ]
            for r in d["nonlinear"]
        ],
        10,
        21,
    )
    doc.para(
        "For link function F, the person-level derivative is the exposure slope times the derivative of F at the "
        "fitted index. The weighted average gives the margin. Delta-method errors use the observed Hessian and "
        "the gradient of that average. The table compares person-level robust errors.",
        10.5,
    )
    doc.new("Technical appendix C     /     Simulation", "How the estimators perform on synthetic data")
    simulation_path = Path(__file__).resolve().parents[1] / "docs" / "simulation.json"
    if simulation_path.exists():
        simulation = json.loads(simulation_path.read_text(encoding="utf-8"))
    else:
        from .simulate import simulate

        simulation = simulate()
    results = simulation["results"]
    doc.para(
        f"This exercise uses simulated outcomes only. In each of {simulation['draws']:,} draws, "
        f"{simulation['states']} artificial states follow the adoption schedule in the study. States have equal "
        f"weight. Untreated outcomes include state differences, a common time trend and state shocks with "
        f"persistence {simulation['rho']:.2f}. The simulation uses seed {simulation['seed']}."
    )
    doc.para(
        "The target is the average effect across treated state-years. A binary two-way fixed-effects model "
        "(TWFE) and a group-time estimator face the same shocks. One scenario imposes zero response, another "
        "a constant effect, and the third varies the response with treatment duration and cohort."
    )
    doc.table(
        ["Scenario", "Estimator", "Target", "Mean", "Bias", "Coverage"],
        [117, 110, 74, 72, 71, 82],
        [
            [
                r["scenario"].capitalize(),
                r["estimator"],
                f"{r['target'] * 100:.3f}",
                f"{r['mean'] * 100:.3f}",
                f"{r['bias'] * 100:+.3f}",
                f"{r['coverage']:.2%}",
            ]
            for r in results
        ],
        10.3,
        24,
        2,
    )
    doc.para(
        "Target, average estimate and bias are in percentage points. Coverage is the share of nominal 95% "
        "intervals containing the target. Shared shocks across scenarios help isolate the effect of changing "
        "the treatment response.",
        10.2,
        SLATE,
    )
    hetero = {r["estimator"]: r for r in results if r["scenario"] == "heterogeneous"}
    doc.box(
        "Why the choice of estimator matters",
        f"When effects vary, the signed TWFE gap from the treated-cell average is "
        f"{100 * hetero['TWFE']['bias']:+.3f} points, compared with {100 * hetero['Group-time']['bias']:+.3f} "
        "for the group-time estimator. TWFE can target a different weighted average. Neither method guarantees "
        "exact interval coverage with a finite number of states.",
    )
    doc.para(
        "This experiment checks a specific data-generating process with common untreated trends. It does "
        "not establish those trends in the ACS, test every form of state dependence or reproduce the fractional "
        "exposure specification. No simulated values enter the empirical models.",
        10.7,
    )
    doc.new("References     /     Further reading", "Sources and methods")
    doc.citation(
        "Ruggles, S., et al. (2025)",
        "IPUMS USA, Version 16.0, as cited in the original paper. ACS one-year samples, 2010–2019.",
        "https://doi.org/10.18128/D010.V16.0",
    )
    doc.citation(
        "IPUMS USA variable documentation",
        "EDUC and its detailed coding, GQ, PERWT, HCOVANY, HINSCAID, EMPSTAT and UHRSWORK.",
        "https://usa.ipums.org/usa-action/variables/EDUC",
    )
    doc.citation(
        "KFF",
        "Status of State Medicaid Expansion Decisions. Analysis uses the supplied historical timing file.",
        "https://www.kff.org/medicaid/status-of-state-medicaid-expansion-decisions/",
    )
    doc.citation(
        "US Bureau of Labor Statistics",
        "Local Area Unemployment Statistics. Supplied state annual average rates, 2010–2019.",
        "https://www.bls.gov/lau/",
    )
    doc.citation(
        "Kaestner, R., B. Garrett, A. Gangopadhyaya and C. Fleming (2015)",
        "Effects of ACA Medicaid Expansions on Health Insurance Coverage and Labor Supply. NBER WP 21836.",
        "https://doi.org/10.3386/w21836",
    )
    doc.citation(
        "Leung, P., and A. Mas (2016)",
        "Employment Effects of the ACA Medicaid Expansions. NBER WP 22540.",
        "https://doi.org/10.3386/w22540",
    )
    doc.citation(
        "Goodman-Bacon, A. (2018)",
        "Difference-in-Differences with Variation in Treatment Timing. NBER WP 25018.",
        "https://doi.org/10.3386/w25018",
    )
    doc.citation(
        "Callaway, B., and P. H. C. Sant'Anna (2021)",
        "Difference-in-Differences with multiple time periods. Journal of Econometrics 225(2), 200–230.",
        "https://doi.org/10.1016/j.jeconom.2020.12.001",
    )
    doc.citation(
        "Cameron, A. C., J. B. Gelbach and D. L. Miller (2007)",
        "Bootstrap-Based Improvements for Inference with Clustered Errors. NBER Technical Working Paper 344.",
        "https://doi.org/10.3386/t0344",
    )
    doc.citation(
        "Benjamini, Y., and Y. Hochberg (1995)",
        "Controlling the False Discovery Rate. Journal of the Royal Statistical Society B 57(1), 289–300.",
        "https://doi.org/10.1111/j.2517-6161.1995.tb02031.x",
    )
    doc.para(
        "Hamzeh Arabiyat supplied the original ECON 330 paper, Stata script and regression log from Lake Forest College. Historical inputs can differ from revised online series.",
        9.8,
        SLATE,
        0,
    )
    doc.done()
