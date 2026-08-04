# How to Run

All commands assume you're in `gen-ai-software-engineering/homework-4/`.

## 1. Set up the environment

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 2. Run the sample app standalone

```bash
.venv/bin/python -m src.cli add "Write report" --due 2026-08-01 --priority high
.venv/bin/python -m src.cli list
.venv/bin/python -m src.cli list --status todo
.venv/bin/python -m src.cli search "report"
.venv/bin/python -m src.cli overdue
```

This uses an on-disk SQLite DB at `data/tasks.db` (git-ignored, created on
first run).

## 3. Run the test suite

```bash
.venv/bin/python -m pytest -q
```

- `tests/test_tasks.py` — pre-existing suite (8 tests); before any fix, 3 of
  these fail, demonstrating the 2 seeded bugs + 1 seeded vulnerability.
- `tests/test_001_generated.py` — 11 edge-case tests written by the pipeline's
  Unit Test Generator stage after the fix (19 total with the pre-existing suite).

To see the seeded issues reproduce on a clean checkout, `git stash` any local
fix to `src/tasks.py` and re-run — 3 tests should fail.

## 4. Run the full agent pipeline (single command)

```bash
export CLAUDE_BIN=claude   # optional, defaults to `claude` on PATH
./run-pipeline.sh          # runs against context/bugs/001 by default
# or explicitly:
./run-pipeline.sh 001
```

This requires the `claude` CLI (Claude Code) authenticated and on your
`PATH`. It runs all 6 stages non-interactively, in order, printing each
stage's output as it completes and writing full logs to `logs/`. On success
it prints the list of report files under `context/bugs/001/`.

If a gate fails (research verification FAILs, or the Bug Fixer has to stop
partway through), the script exits non-zero with a message pointing at the
report file to read.

## 5. Inspect the results

```bash
cat context/bugs/001/research/verified-research.md
cat context/bugs/001/fix-summary.md
cat context/bugs/001/security-report.md
cat context/bugs/001/test-report.md
.venv/bin/python -m pytest -q   # should now be fully green
```

## Screenshots

`docs/screenshots/` is where the assignment expects screenshots of: the
pipeline running, `pytest` passing, and the security/test reports. Capturing
a real terminal screenshot isn't something that can be done from this
environment — after running the steps above, take your own screenshots of:

1. `./run-pipeline.sh` running to completion.
2. `.venv/bin/python -m pytest -q` showing `19 passed`.
3. `context/bugs/001/security-report.md` and `context/bugs/001/test-report.md`
   open in an editor or printed to the terminal.

Save them into `docs/screenshots/` before submitting the PR.
