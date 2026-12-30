#!/usr/bin/env bash
# Print scanner tool versions, or a clear error and a non-zero exit status.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${ROOT}/.venv"
status=0

missing() {
    echo "$1: ERROR $2 (run make setup)"
    status=1
}

check_venv_bin() {
    name="$1"
    if [ -x "${VENV}/bin/${name}" ]; then
        version="$("${VENV}/bin/${name}" --version 2>&1 | head -n 1)"
        echo "${name}: ${version}"
    else
        missing "${name}" "missing ${VENV}/bin/${name}"
    fi
}

if [ -x "${VENV}/bin/python" ]; then
    echo "python: $("${VENV}/bin/python" --version 2>&1)"
else
    missing "python" "missing ${VENV}/bin/python"
fi

check_venv_bin semgrep
check_venv_bin bandit
check_venv_bin pytest

if [ -x "${VENV}/bin/python" ]; then
    if version="$("${VENV}/bin/python" -c 'import yaml; print(yaml.__version__)' 2>/dev/null)"; then
        echo "PyYAML: ${version}"
    else
        missing "PyYAML" "module yaml is not importable"
    fi
fi

if [ -x "${ROOT}/tools/bin/gitleaks" ]; then
    echo "gitleaks: $("${ROOT}/tools/bin/gitleaks" version 2>&1)"
elif command -v gitleaks >/dev/null 2>&1; then
    echo "gitleaks: $(gitleaks version 2>&1)"
else
    missing "gitleaks" "missing ${ROOT}/tools/bin/gitleaks"
fi

exit "${status}"
