"""Vector-first figures for the PolicyLens print and web editions."""

from __future__ import annotations

from collections.abc import Callable
from math import ceil, floor, log10
from pathlib import Path
from typing import Any

import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

NAVY = "#112D44"
INK = "#213D50"
SLATE = "#485F70"
TEAL = "#006D68"
BLUE = "#315998"
PALE = "#E3F3F1"
MIST = "#F2F6F8"
LINE = "#CFDFE4"
OCHRE = "#9C4F18"
WHITE = "#FFFFFF"
BODY = "Helvetica"
BOLD = "Helvetica-Bold"
TITLE = "Times-Bold"
SOURCE = "IPUMS USA, ACS 2010–2019. Policy timing from KFF and unemployment from BLS, as supplied."
LABELS = {
    "anycov": "Any insurance",
    "medicaid": "Medicaid",
    "employed": "Employment",
    "hours": "Weekly hours",
}
SHORT = {"anycov": "Insurance", "medicaid": "Medicaid", "employed": "Employment", "hours": "Hours"}
Data = dict[str, Any]
WIDTH = 612


def lookup(d: Data, key: str, **where: Any) -> Data:
    """Require exactly one match so stale or incomplete inputs cannot pass silently."""
    hits = [r for r in d[key] if all(r[k] == v for k, v in where.items())]
    if len(hits) != 1:
        raise ValueError(f"{key} {where}: expected one match, found {len(hits)}")
    return hits[0]


def model(d: Data, y: str, spec: str = "clustered") -> Data:
    return lookup(d, "models", outcome=y, spec=spec)


def value(r: Data, key: str = "b") -> float:
    """Convert binary responses to percentage points. Preserve hours in natural units."""
    return r[key] * (1 if r["outcome"] == "hours" else 100)


def fmt(r: Data, key: str = "b", digits: int = 2, sign: bool = True) -> str:
    n = value(r, key)
    if round(n, digits) == 0:
        return f"{0:.{digits}f}"
    return format(n, f"{'+' if sign else ''}.{digits}f")


def pval(p: float | None) -> str:
    if p is None:
        return "n.a."
    return "<0.001" if p < 0.001 else f"{p:.3f}"


class Drawing:
    """Point-based drawing with a top-left origin. All exported text stays searchable in PDF."""

    def __init__(self, c: Canvas, height: float):
        self.c, self.height = c, height

    def text(
        self,
        x: float,
        y: float,
        text: Any,
        size: float = 10,
        face: str = BODY,
        color: str = INK,
        align: str = "left",
        max_width: float | None = None,
    ) -> None:
        s = str(text)
        w = stringWidth(s, face, size)
        if max_width and w > max_width + 0.5:
            raise ValueError(f"Text exceeds bounds ({w:.1f} > {max_width:.1f}): {text}")
        anchor = x - w * {"left": 0, "center": 0.5, "right": 1}[align]
        if anchor < -0.01 or anchor + w > WIDTH + 0.01 or y > self.height:
            raise ValueError(f"Outside page at {anchor}, {y}: {text}")
        self.c.setFillColor(HexColor(color))
        self.c.setFont(face, size)
        self.c.drawString(anchor, self.height - y, s)

    def line(
        self,
        x: float,
        y: float,
        x2: float,
        y2: float,
        color: str = LINE,
        width: float = 0.7,
        dash: bool = False,
    ) -> None:
        self.c.setLineWidth(width)
        self.c.setStrokeColor(HexColor(color))
        self.c.setDash([4, 3] if dash else [])
        self.c.line(x, self.height - y, x2, self.height - y2)

    def rect(self, x: float, y: float, w: float, h: float, fill: str) -> None:
        self.c.setFillColor(HexColor(fill))
        self.c.rect(x, self.height - y - h, w, h, stroke=0, fill=1)

    def dot(self, x: float, y: float, color: str = TEAL, r: float = 3.6, hollow: bool = False) -> None:
        self.c.setDash([])
        self.c.setStrokeColor(HexColor(color if hollow else WHITE))
        self.c.setFillColor(HexColor(WHITE if hollow else color))
        self.c.setLineWidth(1)
        self.c.circle(x, self.height - y, r, fill=1, stroke=1)

    def interval(
        self, x: float, y: float, lo: float, hi: float, color: str, vertical: bool = False
    ) -> None:
        if vertical:
            self.line(x, lo, x, hi, color, 1.4)
            for t in [lo, hi]:
                self.line(x - 2.6, t, x + 2.6, t, color, 1.1)
        else:
            self.line(lo, y, hi, y, color, 1.7)
            for t in [lo, hi]:
                self.line(t, y - 3, t, y + 3, color, 1.2)
        self.dot(x, y, color, 4)

    def heading(self, title: str, detail: str) -> None:
        self.text(16, 23, title, 17, BOLD, NAVY, max_width=580)
        self.text(16, 41, detail, 10.5, BODY, SLATE, max_width=580)

    def credit(self, extra: str = "") -> None:
        y = self.height - 12
        self.line(16, y - (29 if extra else 14), 596, y - (29 if extra else 14))
        if extra:
            self.text(16, y - 15, extra, 9.2, BODY, INK, max_width=580)
        self.text(16, y, SOURCE, 9.1, BODY, SLATE, max_width=580)


def scale(
    values: list[float], start: float, end: float, target: int = 5
) -> tuple[Callable, list[float]]:
    """Create a compact linear scale with tick values at readable steps."""
    low, high = min(values), max(values)
    span = max(high - low, 1e-6)
    unit = 10 ** floor(log10(span / target))
    gap = next(v * unit for v in (1, 2, 2.5, 5, 10) if v * unit >= span / target - 1e-12)
    i, j = floor(low / gap), ceil(high / gap)
    if i == j:
        j += 1
    return (lambda x: start + (end - start) * (x / gap - i) / (j - i)), [
        k * gap for k in range(i, j + 1)
    ]


def forest(g: Drawing, d: Data) -> None:
    g.heading(
        "Insurance, employment and usual weekly hours",
        "Full-year expansion versus zero exposure. Weighted fixed effects and state-clustered 95% intervals.",
    )
    x0, x1 = 163, 422
    g.text(16, 68, "Outcome", 10, BOLD, NAVY)
    g.text((x0 + x1) / 2, 68, "Percentage points", 10, BOLD, NAVY, "center")
    g.text(596, 68, "Estimate   [95% interval]", 10, BOLD, NAVY, "right")
    for panel, outcomes in enumerate((("anycov", "medicaid", "employed"), ("hours",))):
        rows = [model(d, y) for y in outcomes]
        start = 92 if panel == 0 else 232
        end = start + (len(rows) - 1) * 31
        xf, ticks = scale([0] + [value(r, k) for r in rows for k in ("lo", "hi")], x0, x1)
        if panel:
            g.text((x0 + x1) / 2, 211, "Hours per week", 10, BOLD, NAVY, "center")
        for v in ticks:
            g.line(xf(v), start - 12, xf(v), end + 12, SLATE if v == 0 else LINE, 0.9)
            g.text(xf(v), end + 25, f"{v:g}", 9.4, BODY, SLATE, "center")
        for i, row in enumerate(rows):
            y = start + i * 31
            color = TEAL if row["outcome"] in {"anycov", "medicaid"} else BLUE
            g.text(16, y + 3, LABELS[row["outcome"]], 11, BOLD, INK)
            g.interval(xf(value(row)), y, xf(value(row, "lo")), xf(value(row, "hi")), color)
            g.text(490, y + 3, fmt(row), 11, BOLD, color, "right")
            g.text(596, y + 3, f"[{fmt(row, 'lo')}, {fmt(row, 'hi')}]", 10.6, BODY, INK, "right")
    g.credit(
        "Each point is an adjusted association. The vertical line marks zero. The horizontal scales differ."
    )


def event_chart(g: Drawing, d: Data) -> None:
    g.heading(
        "How coverage changed around adoption",
        "First year with any expansion is year 0. The comparison group did not expand during 2010–2019.",
    )
    left, right = 52, 578
    for panel, outcome in enumerate(("anycov", "medicaid")):
        rows = sorted(
            [r for r in d["events"] if r["comparison"] == "Never" and r["outcome"] == outcome],
            key=lambda r: r["event"],
        )
        top, bot = 79 + panel * 158, 186 + panel * 158
        low, high = min(r["event"] for r in rows), max(r["event"] for r in rows)
        step = (right - left) / (high - low)

        def xf(t):
            return left + (t - low) * step

        yf, ticks = scale(
            [0] + [value(r, k) for r in rows if r["event"] != -1 for k in ("lo", "hi")], bot, top, 4
        )
        g.text(16, top - 13, f"{LABELS[outcome]}  (percentage points)", 10.8, BOLD, INK)
        g.rect(xf(-0.5), top, right - xf(-0.5) + 9, bot - top, PALE)
        for v in ticks:
            g.line(left - 8, yf(v), right + 9, yf(v), SLATE if v == 0 else LINE)
            g.text(left - 14, yf(v) + 3, f"{v:g}", 9.4, BODY, SLATE, "right")
        for t in range(low, high + 1):
            g.text(xf(t), bot + 15, str(t), 9.5, BODY, SLATE, "center")
        for r in rows:
            x = xf(r["event"])
            if r["event"] != -1:
                g.interval(
                    x,
                    yf(value(r)),
                    yf(value(r, "lo")),
                    yf(value(r, "hi")),
                    TEAL if r["event"] >= 0 else BLUE,
                    True,
                )
        g.dot(xf(-1), yf(0), NAVY, 4, True)
    g.text((right + left) / 2, 382, "Years relative to adoption", 10.4, BOLD, INK, "center")
    g.credit(
        "Group-time differences with pointwise 95% intervals. Open circle = reference year. Shading marks adoption onward."
    )


def trends(g: Drawing, d: Data) -> None:
    g.heading(
        "Coverage and employment in the two state groups",
        "Survey-weighted shares by adoption status at the end of 2019. These comparisons are descriptive.",
    )
    for i, (name, label) in enumerate(
        (("Adopters", "Adopted during 2010–2019"), ("Comparison", "No adoption by 2019"))
    ):
        x = 112 + i * 225
        g.line(x, 63, x + 32, 63, TEAL if not i else BLUE, 2, bool(i))
        g.text(x + 40, 66, label, 10.3, BOLD, INK)
    for j, out in enumerate(("anycov", "employed")):
        rows = [r for r in d["trends"] if r["outcome"] == out]
        left, right, top, bot = 55 + j * 295, 283 + j * 295, 109, 240
        g.text(left, 95, LABELS[out] + " (%)", 11, BOLD, NAVY)

        def xf(t):
            return left + (t - 2010) / 9 * (right - left)

        yf, ticks = scale([r["raw"] * 100 for r in rows], bot, top, 4)
        for v in ticks:
            g.text(left - 8, yf(v) + 3, f"{v:g}", 9.8, BODY, SLATE, "right")
            g.line(left, yf(v), right, yf(v))
        for t in (2010, 2012, 2014, 2016, 2019):
            g.text(xf(t), bot + 17, t, 9.6, BODY, SLATE, "center")
        for i, group in enumerate(("Adopters", "Comparison")):
            pts = sorted([(xf(r["year"]), yf(100 * r["raw"])) for r in rows if r["cohort"] == group])
            if len(pts) != 10:
                raise ValueError("Incomplete annual series")
            color = BLUE if i else TEAL
            for p, q in zip(pts, pts[1:]):
                g.line(*p, *q, color, 2, bool(i))
            for pt in pts:
                g.dot(*pt, color, 2.8, bool(i))
    g.credit("The scales differ across panels. Adoption dates vary within the adopting group.")


def sample(g: Drawing, d: Data) -> None:
    meta = d["meta"]
    g.heading(
        "From the supplied extract to the analytical sample",
        "Adults aged 19 to 64 with EDUC up to 6, including some college under one year. Counts are unweighted.",
    )
    rows = [
        ("Supplied extract", meta["raw"], "Age and education filters remove no rows."),
        ("People in retained households", meta["household"], "Keep group quarters codes 1, 2 and 5."),
        ("Analytical sample", meta["n"], "Exclude seven early expansion jurisdictions."),
    ]
    for i, (title, n, rule) in enumerate(rows):
        y = 60 + i * 83
        g.rect(16, y, 580, 51, PALE if i == 2 else MIST)
        g.rect(16, y, 3, 51, TEAL if i == 2 else NAVY)
        g.text(30, y + 21, title, 12, BOLD, NAVY)
        g.text(30, y + 38, rule, 10, BODY, INK)
        g.text(581, y + 31, f"{n:,}", 17, BOLD, TEAL if i == 2 else NAVY, "right")
        if i < 2:
            g.line(46, y + 51, 46, y + 83, SLATE, 1.1)
            g.line(42, y + 75, 46, y + 81, SLATE, 1.1)
            g.line(50, y + 75, 46, y + 81, SLATE, 1.1)
            label = "outside the housing criteria" if i == 0 else "in early expansion jurisdictions"
            g.text(63, y + 70, f"{n - rows[i + 1][1]:,} excluded  /  {label}", 10, BOLD, SLATE)
    g.credit(
        "No observations were lost in either state-year merge. Respondents do not form a longitudinal panel."
    )


ROBUST = {
    "clustered": "Original controls",
    "adjusted": "Drop unemployment",
    "unweighted": "Equal person weights",
    "binary": "Any exposure",
    "full": "First full year",
    "no_partial": "Drop partial years",
    "hs": "Diploma or GED",
    "no_controls": "Fixed effects only",
    "trends": "State time trends",
    "window": "Shorter study window",
    "placebo": "Placebo timing",
}


def strips(g: Drawing, rows: list[tuple[str, Data]], step: float, color: str) -> None:
    start, end, top = 242, 438, 74
    bottom = top + step * (len(rows) - 1)
    xf, ticks = scale([0] + [value(r, k) for _, r in rows for k in ("lo", "hi")], start, end, 4)
    for x in ticks:
        g.line(xf(x), top - 12, xf(x), bottom + 10, SLATE if x == 0 else LINE)
        g.text(xf(x), bottom + 24, f"{x:g}", 9.4, BODY, SLATE, "center")
    for i, (label, r) in enumerate(rows):
        y = top + i * step
        paint = OCHRE if r.get("spec") == "placebo" else color
        g.text(16, y + 3, label, 10.5, BODY, INK, max_width=214)
        g.interval(xf(value(r)), y, xf(value(r, "lo")), xf(value(r, "hi")), paint)
        g.text(499, y + 3, fmt(r), 10.5, BOLD, paint, "right")
        g.text(596, y + 3, f"[{fmt(r, 'lo')}, {fmt(r, 'hi')}]", 10, BODY, INK, "right")
    g.text((start + end) / 2, bottom + 41, "Percentage points", 10, BOLD, NAVY, "center")


def robustness(g: Drawing, d: Data) -> None:
    g.heading(
        "Insurance estimates under alternative specifications",
        "Full-exposure coefficients for any coverage, with pointwise 95% state-clustered confidence intervals.",
    )
    rows = [(label, model(d, "anycov", key)) for key, label in ROBUST.items()]
    strips(g, rows, 21, TEAL)
    g.credit(
        "The placebo uses a false policy date. Changing the exposure definition or sample can alter the target contrast."
    )


def equity(g: Drawing, d: Data) -> None:
    g.heading(
        "Insurance estimates across population groups",
        "Separate weighted models with state-clustered 95% intervals. Each row shows a full-year contrast.",
    )
    rows = [
        (r["dimension"] + " / " + str(r["group"]), r)
        for r in d["subgroups"]
        if r["outcome"] == "anycov"
        and r["dimension"] in ("Age", "Sex", "Education", "Hispanic", "Children")
    ]
    strips(g, rows, 210 / max(1, len(rows) - 1), BLUE)
    g.credit(
        "These estimates are exploratory. The workbook reports equality tests across groups with multiple-testing adjustment."
    )


FIGURES = {
    "forest": (318, forest),
    "events": (438, event_chart),
    "trends": (316, trends),
    "sample": (333, sample),
    "robustness": (380, robustness),
    "equity": (380, equity),
}


def vector_canvas(path: Path, title: str, height: int) -> Canvas:
    c = Canvas(str(path), pagesize=(WIDTH, height), pageCompression=1, invariant=1)
    c.setTitle(title)
    c.setAuthor("PolicyLens  /  Research by Hamzeh Arabiyat, with AI-assisted extensions")
    c.setCreator("PolicyLens")
    return c


def figures(d: Data, output: Path) -> None:
    """Use the same geometry in all three formats. Embed vector paths for SVG portability."""
    output.mkdir(parents=True, exist_ok=True)
    for slug, (height, fn) in FIGURES.items():
        path = output / f"{slug}.pdf"
        c = vector_canvas(path, "PolicyLens / " + slug.title(), height)
        c.setFillColor(HexColor(WHITE))
        c.rect(0, 0, WIDTH, height, stroke=0, fill=1)
        fn(Drawing(c, height), d)
        c.save()
        with pymupdf.open(path) as doc:
            pg = doc[0]
            pg.get_pixmap(dpi=240).save(str(path.with_suffix(".png")))
            svg = pg.get_svg_image(text_as_path=True)
            title = pg.get_text("text").splitlines()[0]
            svg = svg.replace(">", f"><title>{title}</title>", 1)
            path.with_suffix(".svg").write_text(svg, encoding="utf-8")
