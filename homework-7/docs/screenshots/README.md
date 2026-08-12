# Screenshots

Required screenshots for the Homework 6 capstone submission — all six were generated and verified
while building this homework (see `HOWTORUN.md` for how to reproduce each one). The Homework 7
screenshots below follow the same convention.

- ✅ `pipeline-run.png` — output of a real `python orchestrator.py` run, rendered as a terminal-style
  image from the actual captured `stdout`
- ✅ `frontend.png` — the FastAPI dashboard at `http://127.0.0.1:8000/`, captured live in a browser
  after a real pipeline run
- ✅ `test-coverage.png` — the `pytest --cov-report=html` coverage report (`htmlcov/index.html`),
  100% coverage, captured live in a browser
- ✅ `hook-trigger.png` — the coverage-gate hook (`scripts/coverage_gate_hook.py`) blocking a
  simulated `git push` after coverage was deliberately dropped below 80%, rendered as a
  terminal-style image from the actual captured stdout/exit code of that run
- ✅ `skill-run-pipeline.png` — the `/run-pipeline` skill's steps (check input exists, clear
  `shared/`, run the orchestrator, report rejections) executed for real and rendered as a
  Claude-Code-session-style image from the actual output. This session couldn't invoke the literal
  `/run-pipeline` slash command (it's scoped to a Claude Code session rooted at `homework-6/`, not
  the one used to build this), so if you want a screenshot of the slash command itself firing in
  the assistant UI, run `/run-pipeline` yourself from a session rooted here.
- ✅ `mcp-interaction.png` — a real context7 query result (FastMCP tool/resource docs, used while
  building `mcp/server.py` — see `research-notes.md`) plus real output from
  `get_transaction_status` and `list_pipeline_results` (called directly against the actual server
  module), rendered as an MCP-session-style image. As with the skill screenshot, this session
  didn't have the `pipeline-status` MCP server connected (it's configured in `.mcp.json` but only
  loads when Claude Code starts with `homework-6/` as the project root), so for a screenshot of the
  literal MCP tool-call UI, reconnect (`/mcp`) from a session rooted here and call a tool yourself.

## Homework 7 — dynamic microservices pipeline

- ✅ `demo-run.png` — a real `./demo.sh` run: all 4 microservices + the gateway starting, passing
  their health checks, the loaded `config/pipeline-spec.json`, and the resulting outcome counts and
  rejection table — rendered as a terminal-style image from the actual captured stdout.
- ✅ `dynamic-spec-hotswap.png` — real `curl`/`jq` output proving `PUT /pipeline-spec` is a genuine
  runtime hot-swap: the pipeline is run once with `compliance` enabled (2 `requires_review`), the
  spec is patched to disable it via the REST API with no restart, and the very next run shows both
  transactions flip to `approved` (0 `requires_review`).
- ✅ `pipeline-spec-api.png` — `GET /pipeline-spec` viewed live in a browser, pretty-printed, showing
  the four uniform HTTP steps (validator/fraud_detector/compliance/custom_rules) the gateway routes
  between.
- ✅ `frontend-gateway.png` — the same dashboard as `frontend.png`, captured live after clicking
  **Run Pipeline** — now round-tripping through the gateway's `POST /pipeline/run` instead of an
  in-process `orchestrator.run_pipeline()` call, with identical results.
- ✅ `test-coverage-gateway.png` — a real `pytest -q` run against the Homework 7 codebase: 130 tests,
  100% coverage across `pipeline`, `services`, and `gateway` (in addition to the original `frontend`,
  `mcp`, and `orchestrator` modules), rendered as a terminal-style image from the actual captured
  stdout.
