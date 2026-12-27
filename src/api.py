"""Optional local API. The public release needs no server, key or remote call."""

from __future__ import annotations

import os
from functools import lru_cache
from threading import Lock
from typing import Any, Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .assistant_tools import ROOT, ResearchQuery, lookup

app = FastAPI(
    title="PolicyLens aggregate research API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
DIST = ROOT / "web" / "dist"
GUIDES = {
    "model": ("precision", "design"),
    "interval": ("precision", "assignment"),
    "cluster": ("assignment", "precision"),
    "att": ("timing", "design"),
    "event": ("composition", "design"),
    "robustness": ("assignment", "precision"),
    "subgroups": ("precision", "composition"),
    "overview": ("design", "scope"),
    "compare": ("timing", "design"),
    "sample": ("composition", "scope"),
    "quality": ("composition", "scope"),
    "state": ("composition", "design"),
    "methods": ("timing", "assignment"),
    "limits": ("composition", "design"),
    "units": ("design", "precision"),
    "sources": ("scope", "timing"),
}
GUIDE_LOCK = Lock()


class GuideRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    topic: Literal[
        "model",
        "interval",
        "cluster",
        "att",
        "event",
        "robustness",
        "subgroups",
        "overview",
        "compare",
        "sample",
        "quality",
        "state",
        "methods",
        "limits",
        "units",
        "sources",
    ]


class GuideChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guide: Literal["precision", "design", "assignment", "timing", "composition", "scope"]


def _openai_client() -> Any:
    from openai import OpenAI

    return OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=6.0, max_retries=0)


@lru_cache(maxsize=32)
def _choose(topic: str, model: str) -> GuideChoice:
    """Only a fixed topic and two context IDs are sent. No text from the user or dataset."""
    options = GUIDES[topic]
    response = _openai_client().responses.parse(
        model=model,
        store=False,
        text_format=GuideChoice,
        instructions=(
            "Choose the most useful caution for a reader of this survey-based Medicaid expansion "
            "study. Assignment concerns shared shocks. Design concerns parallel untreated trends. "
            "Timing concerns partial years. Composition concerns repeated samples. Precision concerns "
            "statistical uncertainty. Scope concerns self-reported Medicaid and related coverage. "
            "Choose exactly one of the two supplied IDs."
        ),
        input=f"Topic {topic}. Allowed IDs {options[0]} or {options[1]}.",
    )
    choice = response.output_parsed
    if not isinstance(choice, GuideChoice) or choice.guide not in options:
        raise ValueError("No suitable context ID")
    return choice


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "data": "public aggregates only"}


@app.post("/api/research")
def research(query: ResearchQuery) -> dict[str, Any]:
    try:
        return lookup(query)
    except LookupError:
        raise HTTPException(404, "No matching released aggregate") from None
    except (OSError, ValueError):
        raise HTTPException(503, "Research release unavailable") from None


@app.post("/api/guide")
def guide(payload: GuideRequest, request: Request) -> GuideChoice:
    """Local opt-in only. Failures never change the underlying numerical answer."""
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.headers.get("host"):
        raise HTTPException(403, "Local origin required")
    model = os.getenv("OPENAI_MODEL")
    if os.getenv("POLICYLENS_ENABLE_OPENAI") != "1" or not model or not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(503, "Optional interpretation service is disabled")
    from openai import OpenAIError

    try:
        # Deduplicate concurrent identical requests before any billable call.
        with GUIDE_LOCK:
            return _choose(payload.topic, model)
    except (OpenAIError, ValueError, TimeoutError, OSError):
        # SDK exceptions can include server details. Do not disclose them to the caller.
        raise HTTPException(503, "Optional interpretation unavailable") from None


if (DIST / "index.html").is_file():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="public-dashboard")
