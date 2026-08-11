# How to Run — Transaction Processing Pipeline

All commands assume you're in the `homework-6/` directory. Requires Python 3.11+ (FastMCP needs
≥ 3.10; the repo's `.venv` was built with 3.11).

## 1. Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Run the pipeline

```bash
python orchestrator.py
```

This clears nothing on its own — see step 6 for a clean re-run. It seeds `shared/input/` from
`sample-transactions.json`, runs validator → fraud_detector → compliance, and prints the run
summary as JSON. Per-transaction outcomes land in `shared/results/<transaction_id>.json`, and the
aggregate summary in `shared/results/_summary.json`.

```bash
cat shared/results/_summary.json
```

## 3. Run the front-end dashboard

```bash
uvicorn frontend.app:app --reload --port 8000
```

Open http://127.0.0.1:8000/ — it shows the latest `shared/results/` summary and a table of
outcomes, and has a **Run Pipeline** button that POSTs to `/api/run` and refreshes.

## 4. Run the custom MCP server

Configured in `.mcp.json` alongside `context7`. If you're using Claude Code from this directory,
it picks up `.mcp.json` automatically — restart Claude Code (or run `/mcp` to reconnect) after
first adding it. To run it standalone for a quick check:

```bash
python mcp/server.py
```

It communicates over stdio per the MCP protocol, so it won't print anything on its own — that's
expected. To exercise it without a full MCP client, use the Python REPL:

```bash
python -c "
import runpy
mod = runpy.run_path('mcp/server.py', run_name='check')
print(mod['list_pipeline_results']())
"
```

## 5. Run the tests

```bash
pytest
```

`pyproject.toml` wires in `pytest-cov` with `--cov-fail-under=80`, so a plain `pytest` run already
enforces the gate and prints the coverage table. Current run: 65 tests, 100% coverage.

For an HTML report:

```bash
pytest --cov-report=html
open htmlcov/index.html
```

## 6. Use the Claude Code skills

From inside Claude Code, with this directory as the project root:

- `/write-spec` — regenerates/updates `specification.md` from the current code.
- `/run-pipeline` — clears `shared/`, runs `orchestrator.py`, and reports rejections.
- `/validate-transactions` — dry-run validation only, no side effects.

To reset `shared/` by hand instead:

```bash
rm -f shared/input/*.json shared/processing/*.json shared/output/*.json shared/results/*.json shared/audit.log
```

## 7. Coverage-gate hook

Two equivalent gates are provided, both running `scripts/check_coverage.sh` (pytest + the 80% gate):

- **Claude Code hook** (`.claude/settings.json`): a `PreToolUse` hook on the `Bash` tool that
  inspects the command, and if it's a `git push`, runs the coverage gate and blocks the push
  (hook exit code 2) when coverage is below 80% or tests fail.
- **Real git hook** (`scripts/pre-push`): install it with
  `git config core.hooksPath homework-6/scripts` (run from the repo root) or copy it to
  `.git/hooks/pre-push`, then `chmod +x` it if needed.

To see it block a push, deliberately drop coverage (e.g. temporarily remove a test file) and try
to push — the hook's output explains what failed and why the push was blocked.

## 8. Regenerate the presentation

`docs/presentation.pptx` and `docs/presentation.pdf` are both built from one shared slide list in
`scripts/build_presentation.py`, so they never drift apart:

```bash
pip install python-pptx fpdf2   # not needed to run the app/tests, only to rebuild the deck
python scripts/build_presentation.py
```

The PDF renderer embeds a system Arial (`/System/Library/Fonts/Supplemental/Arial*.ttf`) since core
PDF fonts don't cover Cyrillic — if you're on Linux/Windows, point `build_pdf()` at a Unicode TTF
you have available (e.g. DejaVu Sans) instead.
