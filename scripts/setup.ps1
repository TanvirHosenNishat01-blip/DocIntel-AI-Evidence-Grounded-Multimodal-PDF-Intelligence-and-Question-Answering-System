$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $root '.venv'
$venvPython = Join-Path $venv 'Scripts\python.exe'
$checkVersion = 'import sys; sys.exit(sys.version_info[:2] != (3, 13))'

if (-not (Test-Path -LiteralPath $venvPython)) {
    python -c $checkVersion
    if ($LASTEXITCODE -ne 0) { throw 'Put Python 3.13 on PATH before running setup.' }

    python -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}

& $venvPython -c $checkVersion
if ($LASTEXITCODE -ne 0) { throw 'The existing .venv must use Python 3.13.' }

& $venvPython -m pip install --only-binary=:all: -r (Join-Path $root 'requirements-foundation.txt')
if ($LASTEXITCODE -ne 0) { throw 'Foundation dependency installation failed.' }

& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Foundation dependency check failed.' }
