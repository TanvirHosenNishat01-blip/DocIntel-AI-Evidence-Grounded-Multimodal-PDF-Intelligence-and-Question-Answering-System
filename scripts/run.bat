@echo off
setlocal
pushd "%~dp0.." || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo Run scripts\setup.bat first. 1>&2
    popd
    exit /b 1
)
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
set "RUN_EXIT=%ERRORLEVEL%"
popd
exit /b %RUN_EXIT%
