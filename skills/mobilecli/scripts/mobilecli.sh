#!/usr/bin/env bash
# ==========================================
# Script: mobilecli.sh
# Description: POSIX 薄封装，转发到同目录 mobilecli.py
# Version: 1.0.0
# ==========================================
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY=""

for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "❌ 需要 Python 3.8+，未找到 python3 / python" >&2
  exit 1
fi

exec "$PY" "$HERE/mobilecli.py" "$@"
