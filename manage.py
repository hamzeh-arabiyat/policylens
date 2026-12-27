"""PolicyLens commands. The prebuilt read-only demo uses only Python's standard library."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.request
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
DIST = WEB / "dist"
VENV = Path(os.environ.get("POLICYLENS_ENV", Path.home() / ".policylens-private" / "venv")).resolve()
EXE = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
NPM = "npm.cmd" if os.name == "nt" else "npm"


def execute(*args: str, cwd: Path = ROOT) -> None:
    print("+", " ".join(str(a) for a in args), flush=True)
    subtree = os.environ.copy()
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        subtree[key] = "2"
    subprocess.run(args, cwd=cwd, check=True, env=subtree)


def build(install: bool = False):
    if not shutil.which(NPM):
        raise SystemExit("Install Node 24 LTS and npm to rebuild the web app.")
    if install or not (WEB / "node_modules").exists():
        execute(NPM, "ci", "--no-audit", "--no-fund", cwd=WEB)
    execute(NPM, "run", "build", cwd=WEB)


class Demo(http.server.SimpleHTTPRequestHandler):
    """No private endpoints, directory indexing, external interface or writes."""

    def list_directory(self, path):
        self.send_error(404)

    def do_GET(self):
        if self.headers.get("Host", "").split(":")[0] not in {"127.0.0.1", "localhost"}:
            self.send_error(403)
            return
        if not Path(self.translate_path(self.path)).resolve().is_relative_to(DIST.resolve()):
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self):
        if not Path(self.translate_path(self.path)).resolve().is_relative_to(DIST.resolve()):
            self.send_error(404)
            return
        super().do_HEAD()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()


def demo(port: int = 4173, browser: bool = True, smoke: bool = False):
    if not (DIST / "index.html").is_file():
        build()
    handler = functools.partial(Demo, directory=str(DIST))
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError:
        if not port:
            raise
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"PolicyLens is ready at {url}\nKeep this window open. Press Ctrl+C to stop.", flush=True)
        if smoke:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                fetch = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
                for path, signature in [
                    ("", b"<html"),
                    ("reports/brief.pdf", b"%PDF"),
                    ("reports/technical.pdf", b"%PDF"),
                    ("reports/workbook.xlsx", b"PK"),
                    ("data/results.json", b"meta"),
                ]:
                    with fetch(url + path, timeout=10) as response:
                        body = response.read()
                        if signature not in body:
                            raise RuntimeError(f"Invalid resource {path}")
                        if path.endswith(".json") and json.loads(body)["meta"]["n"] != 6099005:
                            raise RuntimeError("Unexpected release")
                print("Windows/local smoke test passed.")
            finally:
                server.shutdown()
                thread.join()
            return
        if browser:
            threading.Timer(0.35, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "command", choices="setup build demo run research report validate test api simulate qa".split()
    )
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--python-only", action="store_true")
    p.add_argument("--port", type=int, default=4173)
    args = p.parse_args()
    cmd = args.command
    if cmd in ("demo", "run"):
        demo(args.port, not args.no_browser, args.smoke)
        return
    if cmd == "setup":
        if not EXE.is_file():
            if VENV.exists() and any(VENV.iterdir()):
                raise SystemExit("Choose an empty POLICYLENS_ENV.")
            venv.EnvBuilder(with_pip=True).create(VENV)
        execute(
            str(EXE),
            "-m",
            "pip",
            "--disable-pip-version-check",
            "install",
            "--only-binary=:all:",
            "-r",
            "requirements.lock",
        )
        execute(str(EXE), "-m", "pip", "check")
        if not args.python_only:
            build(True)
        return
    python = str(EXE) if EXE.exists() else sys.executable
    if cmd == "build":
        build()
    if cmd == "test":
        execute(python, "-m", "pytest", "-q")
    if cmd == "validate":
        execute(python, "-m", "ruff", "check", ".")
        execute(
            python,
            "-m",
            "scripts.privacy",
            "--public",
            *(["--dist"] if DIST.exists() else []),
            *(["--git"] if (ROOT / ".git").exists() else []),
        )
        execute(python, "-m", "src.sql_runner")
        execute("node", "scripts/ai-benchmark.mjs")
        execute("node", "scripts/ai-scope.mjs")
    if cmd == "api":
        execute(python, "-m", "uvicorn", "src.api:app", "--host", "127.0.0.1", "--port", str(args.port))
    if cmd == "research":
        execute(python, "-m", "src.pipeline")
        print("Run the report command to regenerate the publication files and static build.")
    if cmd == "simulate":
        execute(python, "-m", "src.simulate")
    if cmd == "report":
        execute(python, "-m", "src.reports")
        build()
    if cmd == "qa":
        build()
        execute(NPM, "run", "qa", cwd=WEB)


if __name__ == "__main__":
    main()
