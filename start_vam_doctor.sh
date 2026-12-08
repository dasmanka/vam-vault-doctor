#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PYTHON_CMD=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "[ERROR] Python 3.10+ is required. Install python3 and retry."
    exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "[1/3] Creating local virtual environment in .venv ..."
    "$PYTHON_CMD" -m venv .venv
fi

if ! .venv/bin/python -c "import fastapi, uvicorn, PIL, nacl" >/dev/null 2>&1; then
    echo "[2/3] Installing dependencies from requirements.txt ..."
    .venv/bin/python -m pip install --upgrade pip --quiet
    .venv/bin/python -m pip install -r requirements.txt
fi

echo "[3/3] Starting VaM Vault Doctor WebUI on http://127.0.0.1:17430 ..."
(
    sleep 2
    if command -v xdg-open >/dev/null 2>&1; then
        xdg-open "http://127.0.0.1:17430" >/dev/null 2>&1 || true
    elif command -v open >/dev/null 2>&1; then
        open "http://127.0.0.1:17430" >/dev/null 2>&1 || true
    fi
) &

exec .venv/bin/python -m uvicorn doctor.server:app --host 127.0.0.1 --port 17430
