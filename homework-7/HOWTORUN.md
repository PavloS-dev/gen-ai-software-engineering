# How to Run — Droids Final Project (Transaction Processing Pipeline)

All commands assume you're in the `homework-7/` directory. Requires Python 3.11+ (FastMCP needs
≥ 3.10; the repo's `.venv` was built with 3.11).

## 1. Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Run the pipeline — file-based (Homework 6 baseline)

```bash
python orchestrator.py
```

This clears nothing on its own — see step 8 for a clean re-run. It seeds `shared/input/` from
`sample-transactions.json`, runs validator → fraud_detector → compliance, and prints the run
summary as JSON. Per-transaction outcomes land in `shared/results/<transaction_id>.json`, and the
aggregate summary in `shared/results/_summary.json`.

```bash
cat shared/results/_summary.json
```

## 3. Run the pipeline — dynamic microservices + gateway (Homework 7)

The one-command version is `./demo.sh` (see step 4). To run it by hand instead:

```bash
python -m uvicorn services.validator_service:app --port 8001 &
python -m uvicorn services.fraud_service:app --port 8002 &
python -m uvicorn services.compliance_service:app --port 8003 &
python -m uvicorn services.rule_engine_service:app --port 8004 &
python -m uvicorn gateway.app:app --port 8080 &

curl http://127.0.0.1:8080/health                    # confirm the gateway is up
curl http://127.0.0.1:8080/pipeline-spec              # inspect the loaded spec
curl -X POST http://127.0.0.1:8080/pipeline/run        # run the full sample-transactions.json batch
curl http://127.0.0.1:8080/summary
```

`config/pipeline-spec.json` defines the step order (`{"name", "url", "enabled"}` per step, all
uniform HTTP calls — validator/fraud_detector/compliance/rule_engine are equally "just a URL" from
the gateway's point of view). `config/rules.json` holds the rule engine's declarative rules. Edit
either file, or `PUT` a new spec to `/pipeline-spec`, and re-run — no restart needed:

```bash
curl -X PUT http://127.0.0.1:8080/pipeline-spec -H 'Content-Type: application/json' \
  -d @config/pipeline-spec.json   # (edit the file first, e.g. set "compliance".enabled to false)
```

Kill the background services when done: `kill %1 %2 %3 %4 %5` (or just use `demo.sh`, which cleans
up after itself).

## 4. Run the full demo (recommended)

```bash
./demo.sh
```

Starts all 4 microservices + the gateway, waits for their health checks, submits every transaction
in `sample-transactions.json` through the gateway's REST API, prints the pipeline spec and a
results table, then shuts everything down. Zero manual steps. Logs for each service land in
`logs/<service>.log` if you need to debug a failed health check.

## 5. Run the front-end dashboard

```bash
uvicorn frontend.app:app --reload --port 8000
```

Open http://127.0.0.1:8000/ — it shows the latest `shared/results/` summary and a table of
outcomes, and has a **Run Pipeline** button. As of Homework 7, that button POSTs to `/api/run`,
which forwards to the gateway's `POST /pipeline/run` — so start the gateway + microservices (step 3
or 4) *before* clicking it, or it'll return a 502. Set `GATEWAY_URL` if the gateway isn't on the
default `http://127.0.0.1:8080`.

## 6. Run the custom MCP server

Configured in `.mcp.json` alongside `context7`. If you're using Claude Code from this directory,
it picks up `.mcp.json` automatically — restart Claude Code (or run `/mcp` to reconnect) after
first adding it. To run it standalone for a quick check:

```bash
python mcp/server.py
```

It communicates over stdio per the MCP protocol, so it won't print anything on its own — that's
expected. It reads `shared/results/` directly, so it works the same way whether those files were
written by `orchestrator.py` or by the gateway. To exercise it without a full MCP client, use the
Python REPL:

```bash
python -c "
import runpy
mod = runpy.run_path('mcp/server.py', run_name='check')
print(mod['list_pipeline_results']())
"
```

## 7. Run the tests

```bash
pytest
```

`pyproject.toml` wires in `pytest-cov` with `--cov-fail-under=80` across `pipeline`, `orchestrator`,
`frontend`, `mcp`, `services`, and `gateway`, so a plain `pytest` run already enforces the gate and
prints the coverage table. Current run: 130 tests, 100% coverage. Gateway/microservice tests use
`httpx.MockTransport` — no real sockets, no need to start any servers first.

For an HTML report:

```bash
pytest --cov-report=html
open htmlcov/index.html
```

## 8. Use the Claude Code skills

From inside Claude Code, with this directory as the project root:

- `/write-spec` — regenerates/updates `specification.md` from the current code.
- `/run-pipeline` — clears `shared/`, runs `orchestrator.py`, and reports rejections.
- `/validate-transactions` — dry-run validation only, no side effects.
- `/run-gateway-demo` — runs `./demo.sh` end-to-end and summarizes the result.
- `/reconfigure-pipeline` — hot-swaps `config/pipeline-spec.json` via `PUT /pipeline-spec` and shows
  the resulting change in outcome counts, proving the spec is live, not read once at startup.

To reset `shared/` by hand instead:

```bash
find shared/input shared/processing shared/output shared/results -type f ! -name '.gitkeep' -delete
rm -f shared/audit.log
```

## 9. Coverage-gate hook

Two equivalent gates are provided, both running `scripts/check_coverage.sh` (pytest + the 80% gate):

- **Claude Code hook** (`.claude/settings.json`): a `PreToolUse` hook on the `Bash` tool that
  inspects the command, and if it's a `git push`, runs the coverage gate and blocks the push
  (hook exit code 2) when coverage is below 80% or tests fail.
- **Real git hook** (`scripts/pre-push`): install it with
  `git config core.hooksPath homework-7/scripts` (run from the repo root) or copy it to
  `.git/hooks/pre-push`, then `chmod +x` it if needed.

To see it block a push, deliberately drop coverage (e.g. temporarily remove a test file) and try
to push — the hook's output explains what failed and why the push was blocked.

## 10. Regenerate the presentation

`scripts/build_presentation.py` builds all four presentation files — English
(`docs/presentation.pptx`/`.pdf`) and Ukrainian (`docs/presentation-ua.pptx`/`.pdf`) — from two
parallel slide lists sharing one renderer, so none of the four ever drift apart visually:

```bash
pip install python-pptx fpdf2   # not needed to run the app/tests, only to rebuild the deck
python scripts/build_presentation.py
```

The PDF renderer embeds a system Unicode TTF (Arial on macOS) since core PDF fonts don't cover
Cyrillic — if you're on Linux/Windows, point `build_pdf()` at a Unicode TTF you have available
(e.g. DejaVu Sans) instead.
