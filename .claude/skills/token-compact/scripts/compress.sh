#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Locate a nearby .venv (project root or repo parent), else fall back to python3
VENV_PY=""
DIR="$SCRIPT_DIR"
while [[ "$DIR" != "/" ]]; do
    if [[ -x "$DIR/.venv/bin/python" ]]; then
        VENV_PY="$DIR/.venv/bin/python"
        break
    fi
    DIR="$(dirname "$DIR")"
done

PYTHON="${VENV_PY:-python3}"
exec "$PYTHON" "$SCRIPT_DIR/compress.py" "$@"
