#!/usr/bin/env python3
"""Claude Code PreToolUse hook: blocks `git push` (via the Bash tool) if the
homework-6 test suite's coverage is below the 80% gate.

Reads the standard Claude Code hook JSON payload from stdin. Exits 0 to allow
the tool call, exits 2 with a message on stderr to block it (the Claude Code
hook contract) — see https://docs.claude.com/en/docs/claude-code/hooks.
Any command that isn't a `git push` is allowed through without running the
test suite, so this hook stays cheap on every other Bash call.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

GIT_PUSH_PATTERN = re.compile(r"\bgit\s+push\b")
SCRIPT_DIR = Path(__file__).resolve().parent


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    if payload.get("tool_name") != "Bash":
        return 0

    command = (payload.get("tool_input") or {}).get("command", "")
    if not GIT_PUSH_PATTERN.search(command):
        return 0

    result = subprocess.run(
        ["bash", str(SCRIPT_DIR / "check_coverage.sh")],
        capture_output=True,
        text=True,
    )
    sys.stderr.write(result.stdout)
    sys.stderr.write(result.stderr)

    if result.returncode != 0:
        sys.stderr.write("\nHook: git push blocked by coverage-gate hook.\n")
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
