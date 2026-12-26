"""Fail closed on private extensions, unexpected public objects and embedded local paths."""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from src.data import ROOT, require
from src.pipeline import validate_release

REPORTS = {"reports/" + name for name in ("brief.pdf", "technical.pdf", "workbook.xlsx")}
REPORTS.update(
    "reports/figures/" + fig + "." + ext
    for fig in "forest trends events sample robustness equity".split()
    for ext in ["png", "pdf", "svg"]
)
PUBLIC = {"data/results.json", "mark.svg"} | REPORTS
ALLOWED = {
    "docs": {".md", ".png", ".json"},
    "scripts": {".py", ".mjs", ".ps1"},
    "sql": {".sql", ".md"},
    "src": {".py", ".mjs", ".json"},
    "tests": {".py", ".json"},
    "web": {".md", ".ts", ".tsx", ".css", ".json", ".html", ".mjs", ".toml", ".txt", ".js"},
    ".github": {".yml"},
}
TOP = set(
    "README.md FINAL_PROJECT_REPORT.md requirements.lock reference.lock .gitignore .gitattributes pyproject.toml manage.py Makefile Run-PolicyLens.cmd PolicyLens.ps1 Dockerfile .dockerignore netlify.toml LICENSE".split()
)


def path_ok(name: str) -> bool:
    path = Path(name)
    if name in TOP:
        return True
    if name.startswith("web/public/"):
        return name[11:] in PUBLIC
    if any(
        i.lower().startswith(
            (
                "internal",
                "private",
                "derived-",
                "secrets",
                "credentials",
                "usa_0",
                ".env",
                "node_modules",
            )
        )
        for i in path.parts
    ):
        return False
    if name.startswith("docs/") and path.suffix == ".png" and not name.startswith("docs/screenshots/"):
        return False
    if path.suffix == ".json":
        return name in (
            "src/release_schema.json",
            "web/package.json",
            "web/package-lock.json",
            "web/tsconfig.json",
            "docs/simulation.json",
            "tests/questions.json",
        )
    return path.suffix in ALLOWED.get(path.parts[0], set())


def contents(name: str, b: bytes):
    require(
        len(b) < 8_000_000 and not b.startswith((b"<stata_dta>", b"PAR1", b"\x1f\x8b")),
        "Unreviewed binary " + name,
    )
    if name.endswith(".xlsx"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            require(
                not any(
                    any(
                        s in n.lower()
                        for s in ("externallinks", "vbaproject", "embeddings", "connections.xml")
                    )
                    for n in z.namelist()
                ),
                "External workbook data",
            )
            for member in z.namelist():
                if member.endswith(".xml"):
                    contents(member, z.read(member))
    if name.endswith(".pdf"):
        from pypdf import PdfReader

        pdf = PdfReader(io.BytesIO(b))
        require(not pdf.attachments, "Unexpected PDF attachment")
        b += " ".join(p.extract_text() for p in pdf.pages).encode()
    require(
        not re.search(
            rb"(?:sk-(?:proj-)?[A-Za-z0-9_\-]{24,}|-----BEGIN (?:RSA )?PRIVATE KEY-----|[A-Za-z]:[/\\]+Users[/\\]+[^/\\\s]+[/\\])",
            b,
        ),
        "Credential or local path in " + name,
    )
    if name.endswith("data/results.json"):
        validate_release(json.loads(b))


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def tracked() -> int:
    files = git("ls-files", "-z").decode().strip("\0").split("\0")
    raw = subprocess.check_output(
        ["git", "cat-file", "--batch"], input="".join(":" + f + "\n" for f in files).encode(), cwd=ROOT
    )
    stream = io.BytesIO(raw)
    for name in files:
        require(path_ok(name), "Unexpected staged or tracked path " + name)
        require(not (ROOT / name).is_symlink(), "Symbolic link")
        header = stream.readline().split()
        require(header[1] == b"blob", "Invalid index entry")
        contents(name, stream.read(int(header[-1])))
        require(stream.read(1) == b"\n", "Truncated Git object")
    return len(files)


def public(folder: Path, dist: bool = False):
    files = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    allowed = PUBLIC.copy()
    if dist:
        allowed.update({"index.html", "THIRD_PARTY_NOTICES.txt"})
        allowed.update(f for f in files if re.fullmatch(r"assets/[\w.-]+\.(woff2|css|js|svg)", f))
    require(
        PUBLIC <= files <= allowed, f"Unexpected or missing artifacts {files - allowed} {PUBLIC - files}"
    )
    for name in files:
        path = folder / name
        require(path.resolve().is_relative_to(folder.resolve()), "Unexpected link")
        contents(name, path.read_bytes())
        if dist and name in PUBLIC:
            require(
                path.read_bytes() == (ROOT / "web/public" / name).read_bytes(), "Stale artifact " + name
            )
    return len(files)


if __name__ == "__main__":
    if "--git" in sys.argv:
        print("Reviewed tracked files and index", tracked())
    if "--public" in sys.argv:
        print("Reviewed public files", public(ROOT / "web/public"))
    if "--dist" in sys.argv:
        print("Reviewed static build", public(ROOT / "web/dist", True))
