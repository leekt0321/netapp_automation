#!/usr/bin/env bash
# netapp_automation local launcher (Linux / macOS): bash run_local.sh
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"
VENV_PY="$ROOT_DIR/.venv/bin/python"

find_python() {
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 && \
       "$candidate" -c 'import sys, venv, ensurepip; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

if [[ ! -x "$VENV_PY" ]]; then
  echo "[1/2] Python 가상환경(.venv)을 준비합니다..."
  if PY_CMD="$(find_python)"; then
    "$PY_CMD" -m venv "$ROOT_DIR/.venv"
  else
    echo "Python 3.10 이상(venv 포함)을 찾지 못해 uv로 Python 3.12를 받습니다..."
    if ! command -v uv >/dev/null 2>&1; then
      export PATH="$HOME/.local/bin:$PATH"
    fi
    if ! command -v uv >/dev/null 2>&1; then
      curl -LsSf https://astral.sh/uv/install.sh | sh
      export PATH="$HOME/.local/bin:$PATH"
    fi
    rm -rf "$ROOT_DIR/.venv"
    uv venv --seed --python 3.12 "$ROOT_DIR/.venv"
  fi
fi

echo "[2/2] 패키지를 확인하고 서버를 시작합니다..."
exec "$VENV_PY" "$ROOT_DIR/scripts/run_local_server.py" "$@"
