param([switch]$NoBrowser)

$ErrorActionPreference = 'Stop'
# Use the Windows PowerShell utility module when launched from a newer PowerShell host.
Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Utility/Microsoft.PowerShell.Utility.psd1')
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$logs = Join-Path $root 'logs'
$state = Join-Path $logs 'launcher.json'
$stdout = Join-Path $logs 'launcher-out.log'
$stderr = Join-Path $logs 'launcher-error.log'
$versionCheck = 'import sys; sys.exit(sys.version_info[:2] != (3, 13) or sys.maxsize <= 2**32)'

function Invoke-Python {
    & $python @args
    if ($LASTEXITCODE -ne 0) {
        throw "Python command failed with exit code $LASTEXITCODE. See its output above."
    }
}

function Get-Listener([int]$port) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
}

function Test-ServerListener([int]$port, [int]$serverId) {
    $listener = Get-Listener $port | Where-Object LocalAddress -eq '127.0.0.1'
    if ($listener.OwningProcess -eq $serverId) { return $true }
    if ($listener) {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
        return $process.ParentProcessId -eq $serverId
    }
    return $false
}

Push-Location -LiteralPath $root
try {
    $pdf = 'data/raw/Machine_Learning_Essentials.pdf'
    if (-not (Test-Path -LiteralPath $pdf -PathType Leaf)) {
        throw "Place the original Machine_Learning_Essentials.pdf supplied with the task at $(Join-Path $root $pdf), then run this launcher again."
    }
    New-Item -ItemType Directory -Path $logs -Force | Out-Null
    try {
        $lock = [IO.File]::Open((Join-Path $logs 'launcher.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    } catch [IO.IOException] {
        throw 'Another launch is in progress, or the launcher lock cannot be opened. Check the other launcher window and try again.'
    }

    $revision = $null
    if (Get-Command git -ErrorAction SilentlyContinue) {
        $checkout = git rev-parse --verify HEAD 2>$null
        if ($LASTEXITCODE -eq 0) {
            $pendingSource = git status --porcelain -- app scripts/launch.ps1 'requirements*.txt' 2>$null
            if ($LASTEXITCODE -eq 0 -and -not $pendingSource) { $revision = $checkout }
        }
    }
    if (Test-Path -LiteralPath $state -PathType Leaf) {
        try {
            $previous = Get-Content -LiteralPath $state -Raw | ConvertFrom-Json
            $existing = Get-Process -Id $previous.server_id -ErrorAction SilentlyContinue
            $sameProcess = $existing -and $existing.StartTime.ToFileTimeUtc() -eq $previous.started_at
            if ($sameProcess -and (Test-ServerListener $previous.port $existing.Id)) {
                if ($revision -and $previous.revision -eq $revision) {
                    $server = $existing
                    $port = $previous.port
                } else {
                    Write-Host 'The active launcher instance belongs to an unverified or different revision. Starting a separate instance.'
                }
            }
        } catch {
            Write-Host 'The previous launcher state could not be read. Starting a separate local instance.'
        }
    }

    if (-not $server) {
        if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
            Write-Host 'Creating a Python 3.13 virtual environment.'
            if (Get-Command py.exe -ErrorAction SilentlyContinue) {
                & py.exe -3.13 -c $versionCheck
                if ($LASTEXITCODE -eq 0) { & py.exe -3.13 -m venv .venv }
            }
            if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
                if (-not (Get-Command python.exe -ErrorAction SilentlyContinue)) {
                    throw 'Install 64-bit Python 3.13 and make py.exe or python.exe available on PATH.'
                }
                & python.exe -c $versionCheck
                if ($LASTEXITCODE -ne 0) { throw 'Install 64-bit Python 3.13 before running this launcher.' }
                & python.exe -m venv .venv
                if ($LASTEXITCODE -ne 0) { throw 'Could not create the virtual environment.' }
            }
        }
        & $python -c $versionCheck
        if ($LASTEXITCODE -ne 0) { throw 'This project requires a .venv created with 64-bit Python 3.13.' }

        $expectedPdfHash = Invoke-Python -c 'from app.ingestion.book_layout import BOOK_SHA256; print(BOOK_SHA256)'
        if ((Get-FileHash -LiteralPath $pdf -Algorithm SHA256).Hash -ne $expectedPdfHash) {
            throw "The PDF at $pdf does not match the verified edition. Use the original file supplied with the task."
        }

        $requirements = @('requirements.txt', 'requirements-foundation.txt', 'requirements-phase01.txt', 'requirements-phase03.txt')
        $signature = (Get-FileHash -LiteralPath $requirements -Algorithm SHA256).Hash -join ':'
        $stamp = Join-Path $root '.venv\docintel-requirements.sha256'
        if (-not (Test-Path -LiteralPath $stamp -PathType Leaf) -or (Get-Content -LiteralPath $stamp) -ne $signature) {
            Write-Host 'Installing the pinned dependencies. The first run requires internet access.'
            Invoke-Python -m pip --disable-pip-version-check install --only-binary=:all: 'torch==2.15.0+cpu' --index-url https://download.pytorch.org/whl/cpu
            Invoke-Python -m pip --disable-pip-version-check install --only-binary=:all: -r requirements.txt
            Invoke-Python -m pip --disable-pip-version-check check
            Set-Content -LiteralPath $stamp -Value $signature -Encoding Ascii
        }

        $paths = Invoke-Python -c 'import json; from app.config import Settings; s = Settings(); print(json.dumps(dict(corpus=str(s.corpus_manifest), index=str(s.vector_index_path))))' | ConvertFrom-Json
        if (-not (Test-Path -LiteralPath $paths.corpus -PathType Leaf)) {
            Write-Host 'Extracting the original PDF and building the searchable corpus.'
            Invoke-Python -X utf8 -m app.ingestion.pdf_parser --input $pdf
            Invoke-Python -X utf8 -m app.ingestion.chunker
            if (-not (Test-Path -LiteralPath $paths.corpus -PathType Leaf)) {
                throw "The generated corpus did not match the configured manifest path: $($paths.corpus). See README.md for manual setup."
            }
        }
        if (-not (Test-Path -LiteralPath (Join-Path $paths.index 'manifest.json') -PathType Leaf)) {
            Write-Host 'Building the local vector index. The first run downloads the embedding model.'
            Invoke-Python -X utf8 -m app.retrieval.vector_store build
        }

        $port = 8000..8010 | Where-Object { -not (Get-Listener $_) } | Select-Object -First 1
        if (-not $port) { throw 'No local port between 8000 and 8010 is available.' }
        $launch = @{
            FilePath = $python
            ArgumentList = @('-X', 'utf8', '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', $port)
            WorkingDirectory = $root
            WindowStyle = 'Hidden'
            RedirectStandardOutput = $stdout
            RedirectStandardError = $stderr
            PassThru = $true
        }
        $server = Start-Process @launch
        @{ port = $port; server_id = $server.Id; started_at = [string]$server.StartTime.ToFileTimeUtc(); revision = $revision } |
            ConvertTo-Json | Set-Content -LiteralPath $state -Encoding Ascii
    }

    $url = "http://127.0.0.1:$port"
    Write-Host "Waiting for DocIntel AI at $url/ ..."
    $deadline = (Get-Date).AddMinutes(2)
    do {
        if ($server.HasExited) { throw "The server exited during startup. See $stderr." }
        if (Test-ServerListener $port $server.Id) {
            try {
                $ready = Invoke-RestMethod -Uri "$url/ready" -TimeoutSec 30
            } catch {
                if ($_.Exception.Response) { throw "The server could not load its local corpus, index or model. See $stderr." }
            }
            if ($ready.status -eq 'ready') { break }
        }
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
    if ($ready.status -ne 'ready') { throw "DocIntel AI did not become ready. See $stderr." }
    if ($ready.provider -eq 'unconfigured') {
        Write-Host 'Local answers are ready. For Gemini synthesis, see the Configuration section in README.md.'
    }
    Write-Host "DocIntel AI is ready at $url/"
    if (-not $NoBrowser) { Start-Process "$url/" }
} catch {
    Write-Host "DocIntel AI: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($lock) { $lock.Dispose() }
    Pop-Location
}
