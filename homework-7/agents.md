# agents.md — Transaction Processing Pipeline

This file gives any AI coding agent (Claude Code, Copilot, etc.) working in `homework-7/` the
project-specific context it needs, in addition to whatever generic instructions it already has.

## Project summary

A file-based transaction processing pipeline (validation → fraud detection → compliance) for a
banking capstone assignment. See `specification.md` for the full spec — treat it as the source of
truth for behavior. Sample input lives in `sample-transactions.json`.

## The workflow agents

This project is built and reviewed as four distinct roles (plus a fifth added in homework 7). When
asked to act as one of them, stay in that role rather than doing everything at once:

| Agent | Role | Primary output |
|-------|------|-----------------|
| **Agent 1 — Specification** | Turns requirements into `specification.md` | `specification.md`, invoked via the `/write-spec` skill |
| **Agent 2 — Code generation** | Implements pipeline stages, orchestrator, front-end | `pipeline/`, `orchestrator.py`, `frontend/`, using context7 for framework lookups (log queries in `research-notes.md`) |
| **Agent 3 — Unit tests** | Writes tests and keeps the coverage gate green | `tests/`, must not merge/push below 80% coverage |
| **Agent 4 — Documentation** | Produces README/HOWTORUN/presentation | `README.md`, `HOWTORUN.md`, `docs/` |
| **Agent 5 — Pipeline Configuration** | Designs the dynamic pipeline spec schema and the declarative rule engine; turns hardcoded stage sequencing into data-driven configuration | `gateway/pipeline_spec.py`, `pipeline/rule_engine.py`, `config/pipeline-spec.json`, `config/rules.json` |

## Conventions to follow

- **Money is `Decimal`, always.** Never introduce a `float` for an amount. Parse amounts from the
  original string (`Decimal("1500.00")`, not `Decimal(1500.00)`).
- **Currency codes** are validated against `pipeline/currency.py`'s allow-list — do not accept
  arbitrary 3-letter strings.
- **No PII in logs.** `source_account`, `destination_account`, and `description` must never be
  written to `shared/audit.log` or printed to stdout by pipeline stages. They may exist in
  `shared/results/*.json` since that's the traceable record store, not a log.
- **File-based protocol.** Stages communicate only through `shared/{input,processing,output,results}`
  using the message envelope in `pipeline/messages.py`. Don't have one stage call another directly
  in-process — that defeats the point of the exercise (stages should be independently testable and
  swappable).
- **Every stage function is pure-ish**: it takes a `dict` (plus, for compliance, the prior stage's
  result) and returns a `dict`. No stage reads `shared/` itself except the orchestrator — this keeps
  unit tests trivial (no filesystem needed to test `validate_transaction`, etc.).
- **Tests must isolate `shared/`.** Use `tmp_path` and pass `base_dir=tmp_path` into
  `orchestrator.run_pipeline`; never let tests write into the repo's real `shared/` directory.
- **Coverage gate is 80%, hard.** Aim for ≥ 90%. The pre-push hook in `.claude/settings.json` runs
  `pytest --cov` and blocks the push below the gate — don't work around it, fix coverage instead.
- **Every stage is an independent HTTP microservice** (homework 7), not just file-protocol-isolated.
  `services/validator_service.py` (8001), `services/fraud_service.py` (8002),
  `services/compliance_service.py` (8003), and `services/rule_engine_service.py` (8004) each expose
  exactly `GET /health` and `POST /process`, and each is a thin wrapper around one unchanged pure
  function from `pipeline/`. A new stage means: a pure function in `pipeline/`, a service module
  built with `services/common.py`'s `make_service_app()`, a step entry in
  `config/pipeline-spec.json`, and tests — never new logic in `gateway/`.
- **The gateway holds no business logic.** `gateway/` only loads the spec (`pipeline_spec.py`),
  walks it (`pipeline_runner.py`), calls services (`client.py`), and persists results (`app.py`).
  Every step is an identical HTTP call from the gateway's point of view — that uniformity is what
  makes the pipeline reorderable. If you find yourself adding an `if step["name"] == ...` branch to
  the gateway, the logic belongs in a service instead.
- **Step-response protocol.** `POST /process` receives `{"context": {...}}` and returns a partial
  update that the runner merges into `context` under the step's spec `name`. A response with **no**
  `status` key means "not yet decided" and the pipeline continues; a `status` records the outcome
  (later steps override earlier ones); `terminal: true` short-circuits the remaining steps. Steps
  must tolerate missing context keys (dotted-path misses, absent `context["fraud_detector"]`) as
  no-ops, because the spec may reorder or disable the step they'd otherwise depend on.
- **Pipeline shape is data, not code.** Step order and enable/disable live in
  `config/pipeline-spec.json` (`{"steps": [{"name", "url", "enabled"}, ...]}` — uniform steps, no
  `type` field) and can be hot-swapped at runtime via `PUT /pipeline-spec`. Business rules live in
  `config/rules.json` and are re-read on every request. Don't hardcode a stage sequence in Python
  again.
- **Decimal stays Decimal across the HTTP boundary too.** `Decimal` isn't JSON-serializable, so
  services emit `str(amount)` and comparisons re-coerce with `Decimal(str(x))`
  (`pipeline/rule_engine.py`). Never let a `float` in at the serialization boundary.
- **Test services and the gateway without real sockets.** Services go through
  `fastapi.testclient.TestClient`; the gateway path goes through
  `httpx.Client(transport=httpx.MockTransport(handler))` injected in place of
  `gateway.app.get_client()`. No test may bind a port or depend on `demo.sh` being up.

## Where things live

```
homework-7/
├── specification.md          # source of truth for behavior
├── agents.md                 # this file
├── orchestrator.py           # runs the 3-stage pipeline (file-based, homework-6 path)
├── pipeline/                 # validator, fraud_detector, compliance, rule_engine, currency, messages, audit
├── services/                 # one FastAPI microservice per stage: validator (8001), fraud (8002),
│                             #   compliance (8003), rule_engine (8004) + common.py app factory
├── gateway/                  # REST gateway (8080): app.py, pipeline_spec.py, pipeline_runner.py, client.py
├── config/                   # pipeline-spec.json (step order/enable), rules.json (declarative rules)
├── demo.sh                   # one-command end-to-end demo: services + gateway + batch run + teardown
├── scripts/demo_client.py    # the HTTP half of demo.sh (prints spec, POSTs /pipeline/run, reports)
├── frontend/                 # FastAPI dashboard (POST /api/run now proxies the gateway's /pipeline/run)
├── mcp/server.py             # custom FastMCP server (get_transaction_status, list_pipeline_results, pipeline://summary)
├── tests/                    # pytest suite, isolated from real shared/ (TestClient + httpx.MockTransport)
├── research-notes.md         # context7 queries used while building pipeline/frontend/services/gateway
├── .claude/commands/         # /write-spec, /run-pipeline, /validate-transactions, /run-gateway-demo,
│                             #   /reconfigure-pipeline
├── .claude/settings.json     # coverage-gate pre-push hook
└── docs/                     # screenshots + presentation.pdf
```

## When extending this pipeline

- New pipeline stages go in `pipeline/`, get wired into `orchestrator.py`'s stage sequence, and get
  their own `tests/test_<stage>.py` before being considered done.
- If you add a new required field to the transaction schema, update `specification.md` first, then
  `pipeline/validator.py`, then the tests — in that order.
- To change *when* logic applies rather than *what* it does, edit `config/pipeline-spec.json`
  (step order / `enabled`) or `config/rules.json` (a new condition/action pair) — both take effect
  without a code change, and the spec can be swapped live with `PUT /pipeline-spec`. Reach for
  Python only when a genuinely new computation is needed, and then add it as a new microservice.
