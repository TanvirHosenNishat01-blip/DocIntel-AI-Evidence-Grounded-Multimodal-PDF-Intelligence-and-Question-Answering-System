#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

compatible() {
    "$@" -c 'import sys; raise SystemExit(sys.version_info[:2] not in {(3, 12), (3, 13)})' >/dev/null 2>&1
}

if [[ ! -d .venv ]]; then
    if compatible py -3.12; then
        py -3.12 -m venv .venv
    elif compatible python3.12; then
        python3.12 -m venv .venv
    elif compatible python; then
        python -m venv .venv
    elif compatible python3; then
        python3 -m venv .venv
    else
        echo 'Python 3.12 or 3.13 is required.' >&2
        exit 1
    fi
fi

if [[ -f .venv/Scripts/activate ]]; then
    source .venv/Scripts/activate
elif [[ -f .venv/bin/activate ]]; then
    source .venv/bin/activate
else
    echo 'Activation script missing from .venv. Repair or recreate the environment.' >&2
    exit 1
fi

if ! compatible python; then
    echo 'The .venv interpreter must be Python 3.12 or 3.13.' >&2
    exit 1
fi

for directory in app/{ingestion,retrieval,reasoning,static} data/{raw,processed,tables,figures,formulas,chunks,indexes} evaluation/results tests docs/{task,screenshots}; do
    if [[ ! -d "$directory" ]]; then
        echo "Missing project directory $directory" >&2
        exit 1
    fi
done

python -m pip install --upgrade pip setuptools wheel
python -m pip install --only-binary=:all: -r requirements-foundation.txt
python -m pip check
