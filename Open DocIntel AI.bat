@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0scripts\launch.ps1" %*
set "LAUNCH_EXIT=%ERRORLEVEL%"
if not "%LAUNCH_EXIT%"=="0" pause
exit /b %LAUNCH_EXIT%
