# Local use and static deployment

## Windows desktop release

Double-click **Run-PolicyLens.cmd** in the application repository. The included build needs no network, API key or private extract. A console shows the local URL and opens your default browser. Keep the console open and use Ctrl+C to stop it. The default address is [http://127.0.0.1:4173/](http://127.0.0.1:4173/). If occupied, the launcher selects a free port and prints the actual address. The PowerShell equivalent is `.\PolicyLens.ps1 demo`. No changes to Windows execution policy are needed for the CMD launcher.

## Source checkout

Use Python 3.12 and Node 24 or later with npm. A public visitor to an already hosted site needs only a modern browser. From a fresh checkout of the repository, `python manage.py setup` creates a pinned environment under `~/.policylens-private/venv`, installs npm dependencies and builds the static site. `POLICYLENS_ENV` selects an alternate virtual environment. Use the same shell configuration for later commands. A public source checkout does not include `web/dist`. Launching `demo` builds it if missing.

| Task | Cross-platform command | PowerShell argument |
|---|---|---|
| Install and compile | `python manage.py setup` | `setup` |
| Launch locally | `python manage.py demo` | `demo` or `run` |
| Check without opening a browser | `python manage.py demo --smoke --port 0` | `demo -Smoke` |
| Refit using private sources | `python manage.py research` | `research` |
| Generate reports and rebuild | `python manage.py report` | `report` |
| Run tests | `python manage.py test` | `test` |
| Lint, verify privacy, run SQL and assistant checks | `python manage.py validate` | `validate` |
| Rebuild production site | `python manage.py build` | `build` |
| Browser checks | `python manage.py qa` | `qa` |
| Optional loopback API | `python manage.py api` | `api` |
| Synthetic checks | `python manage.py simulate` | `simulate` |

Invoke PowerShell arguments after `.\PolicyLens.ps1`. The [Makefile](../Makefile) offers corresponding targets. Browser checks require local Chrome or Playwright Chromium. See [frontend instructions](../web/README.md). For direct module commands, use the installed environment's Python executable, or activate its Scripts folder on Windows or bin folder on Unix.

PDFs and charts regenerate from Python. Creating a fresh Excel file also needs the Node package `@oai/artifact-tool`. The builder finds the bundled desktop runtime automatically or reads `POLICYLENS_NODE_MODULES`. On a machine without it the builder warns and retains the prior workbook. Never release a changed result with a stale workbook. Report tests check its cached numerical cells. The shipped workbook opens without the builder.

## Publication procedure for the owner

1. Review [privacy and attribution](privacy.md). Inspect every staged path, history and screenshot. Share only the inner repository. Leave credentials, academic documents and extracts outside it.
2. Recreate the build, run validation, tests and browser QA. Inspect the two PDFs and workbook. Set no API secrets and keep the optional guide disabled.
3. For a static host, choose `web` as the base, `npm run build` as the command and `dist` as the publish directory. [Netlify configuration](../web/netlify.toml) is included. Alternatively distribute the reviewed contents of `web/dist`. Hash routes need no server rewrite. Never serve the whole repository.
4. For a local container with Docker available, build from the repository root with `docker build -t policylens-demo .` and run `docker run --rm -p 127.0.0.1:4173:8080 policylens-demo`. The image serves static files. No survey volume is needed. This configuration has not been executed on this laptop.
5. After owner approval, choose the destination, repository visibility and license. Supply only rights you hold and leave third-party notices intact. No remote, CI run, account, purchase or deployment is required for the local build.
