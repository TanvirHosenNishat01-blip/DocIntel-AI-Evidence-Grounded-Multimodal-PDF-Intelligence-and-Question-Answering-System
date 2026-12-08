@echo off
setlocal
set "ROOT=%~dp0.."
set "VENV_PYTHON=%ROOT%\.venv\Scripts\python.exe"

if not exist "%VENV_PYTHON%" (
    python -c "import sys; sys.exit(sys.version_info[:2] != (3, 13))"
    if errorlevel 1 (
        echo Put Python 3.13 on PATH before running setup. 1>&2
        exit /b 1
    )
    python -m venv "%ROOT%\.venv"
    if errorlevel 1 exit /b 1
)

"%VENV_PYTHON%" -c "import sys; sys.exit(sys.version_info[:2] != (3, 13))"
if errorlevel 1 (
    echo The existing .venv must use Python 3.13. 1>&2
    exit /b 1
)
"%VENV_PYTHON%" -m pip install --only-binary=:all: -r "%ROOT%\requirements-foundation.txt"
if errorlevel 1 exit /b 1
"%VENV_PYTHON%" -m pip check
exit /b %ERRORLEVEL%
