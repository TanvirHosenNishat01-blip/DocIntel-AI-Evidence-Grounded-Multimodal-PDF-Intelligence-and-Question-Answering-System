#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

if [[ -f .venv/Scripts/activate ]]; then
    source .venv/Scripts/activate
elif [[ -f .venv/bin/activate ]]; then
    source .venv/bin/activate
else
    echo 'Virtual environment missing. Run bash scripts/setup.sh first.' >&2
    exit 1
fi

if ! python -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
    echo 'FastAPI or Uvicorn is missing. Run bash scripts/setup.sh first.' >&2
    exit 1
fi

exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
