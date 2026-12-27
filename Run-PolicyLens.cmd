@echo off
setlocal
cd /d "%~dp0"
set "PY=%USERPROFILE%\.policylens-private\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" manage.py demo %*
if errorlevel 1 (
 echo Dashboard launch failed. See README.md for setup.
 pause
 exit /b 1
)
