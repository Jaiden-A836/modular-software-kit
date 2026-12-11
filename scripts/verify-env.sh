#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
PYTHON_EXEC="${ROOT_DIR}/.venv/bin/python"
if [[ ! -x "${PYTHON_EXEC}" ]]; then
    PYTHON_EXEC="python3"
fi

"${PYTHON_EXEC}" "${ROOT_DIR}/msk.py" version --json
"${PYTHON_EXEC}" "${ROOT_DIR}/msk.py" components --json
