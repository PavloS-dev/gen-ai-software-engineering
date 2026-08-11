#!/usr/bin/env bash
# Run the homework-6 test suite with coverage and fail if it's below the gate.
# Used by both the Claude Code pre-push hook (.claude/settings.json) and a real
# git pre-push hook (scripts/pre-push). Exit 0 = gate passed, exit 1 = blocked.
set -euo pipefail

HOMEWORK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$HOMEWORK_DIR"

PYTHON="$HOMEWORK_DIR/.venv/bin/python3"
if [ ! -x "$PYTHON" ]; then
  PYTHON="python3"
fi

echo "Running pytest with coverage gate (>= 80%) in $HOMEWORK_DIR ..." >&2

if "$PYTHON" -m pytest -q; then
  echo "Coverage gate passed." >&2
  exit 0
else
  echo "" >&2
  echo "BLOCKED: test suite failed or coverage is below the 80% gate." >&2
  echo "Fix the failing tests / add coverage before pushing." >&2
  exit 1
fi
