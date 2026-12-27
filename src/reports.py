"""Regenerate the print and spreadsheet editions from the public results contract.

Run "python -m src.reports". The optional Excel step uses the bundled Node
runtime or the node_modules directory given in POLICYLENS_NODE_MODULES.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .report_graphics import LABELS, figures, model

PUBLIC = Path(__file__).resolve().parents[1] / "web" / "public"
LOG = logging.getLogger(__name__)


def workbook(source: Path, output: Path, preview: Path | None = None) -> bool:
    """Link the local authoring runtime temporarily, never vendor its binaries."""
    runtime = (
        Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "node"
    )
    modules = Path(os.environ.get("POLICYLENS_NODE_MODULES", runtime / "node_modules")).resolve()
    node = modules.parent / "bin" / ("node.exe" if os.name == "nt" else "node")
    executable = str(node) if node.is_file() else shutil.which("node")
    if not executable or not (modules / "@oai" / "artifact-tool").is_dir():
        LOG.warning(
            "Missing Node or @oai/artifact-tool. No workbook was regenerated. "
            "Set POLICYLENS_NODE_MODULES to its parent node_modules directory."
        )
        return False
    with TemporaryDirectory(prefix="policylens-xlsx-") as tmp:
        script = Path(tmp) / "report_workbook.mjs"
        shutil.copyfile(Path(__file__).with_name(script.name), script)
        dest = Path(tmp) / "workbook.xlsx"
        link = Path(tmp) / "node_modules"
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(modules), str(link))
        else:
            link.symlink_to(modules, target_is_directory=True)
        try:
            args = [executable, str(script), str(source.resolve()), str(dest)]
            if preview:
                args.append(str(preview.resolve()))
            subprocess.run(args, cwd=tmp, check=True, timeout=240)
            shutil.copyfile(dest, output / dest.name)
        finally:
            if os.name == "nt":
                link.rmdir()
            else:
                link.unlink()
    return True


def generate(source: Path, output: Path, xlsx: bool = True, preview: Path | None = None) -> None:
    """Reject incomplete primary results before replacing an existing release."""
    from .report_print import brief, technical

    d = json.loads(source.read_text(encoding="utf-8"))
    for key in LABELS:
        row = model(d, key)
        if row["n"] != d["meta"]["n"] or not (row["lo"] <= row["b"] <= row["hi"]):
            raise ValueError(f"Unverified primary contrast for {key}")
    output.mkdir(parents=True, exist_ok=True)
    figures(d, output / "figures")
    brief(d, output / "brief.pdf")
    technical(d, output / "technical.pdf")
    if xlsx:
        workbook(source, output, preview)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=PUBLIC / "data" / "results.json")
    parser.add_argument("--output", type=Path, default=PUBLIC / "reports")
    parser.add_argument("--skip-workbook", action="store_true")
    parser.add_argument("--preview", type=Path, help="Optional internal workbook preview folder")
    args = parser.parse_args()
    generate(args.source, args.output, not args.skip_workbook, args.preview)


if __name__ == "__main__":
    main()
