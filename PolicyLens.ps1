param(
    [ValidateSet("setup","build","demo","run","research","report","validate","test","api","simulate","qa")]
    [string]$Command="demo",
    [switch]$NoBrowser,
    [switch]$Smoke
)
$ErrorActionPreference="Stop"
$runner=Join-Path $HOME ".policylens-private\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $runner)) {
    $runner=Join-Path $HOME ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
}
if (-not (Test-Path -LiteralPath $runner)) { $runner="python" }
$arguments=@((Join-Path $PSScriptRoot "manage.py"),$Command)
if ($NoBrowser) { $arguments+="--no-browser" }
if ($Smoke) { $arguments+="--smoke" }
& $runner @arguments
exit $LASTEXITCODE
