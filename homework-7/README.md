# Droids Final Project — Dynamic Transaction Processing Pipeline

*(Homework 6 capstone baseline + Homework 7 microservices extension)*

Created by **Pavlo Svyntsytskyi**

## What this is

A file-based, multi-stage transaction processing pipeline for a fictional bank. It ingests raw
transaction records, validates them, scores each one for fraud risk, and runs a compliance check —
producing an auditable outcome (`approved`, `requires_review`, or `rejected` with a reason) for
every transaction, plus an aggregate run summary.

The pipeline stages never call each other directly. In the Homework 6 baseline they communicated
only through JSON files dropped in `shared/{input,processing,output,results}/`, following the
message envelope described in `specification.md`. **Homework 7 turns those same stages into
independent HTTP microservices behind a gateway** (see below) without changing a single line of
their internal logic — `pipeline/validator.py`, `fraud_detector.py`, and `compliance.py` are
byte-for-byte the code from Homework 6. `orchestrator.py` (the original file-based runner) still
works unmodified, too.

## Pipeline stage responsibilities

- **Validator** (`pipeline/validator.py`) — checks required fields are present, parses `amount` as
  a positive `decimal.Decimal`, and validates the currency code against an ISO 4217 allow-list.
  Anything that fails here is written straight to `shared/results/` as `rejected`.
- **Fraud Detector** (`pipeline/fraud_detector.py`) — scores validated transactions 0–100 on three
  factors (high value ≥ $10,000, unusual timing 00:00–05:59 UTC, cross-border currency/country
  mismatch), derives a `risk_level`, and flags transactions for manual review.
- **Compliance** (`pipeline/compliance.py`) — rejects transactions whose destination country is on
  a restricted list, routes fraud-flagged transactions to `requires_review`, and otherwise approves.
- **Rule Engine** (`pipeline/rule_engine.py`, *new in Homework 7*) — evaluates declarative
  condition/action rules from `config/rules.json` against the accumulated pipeline context (e.g.
  "amount ≥ $50,000 → flag for secondary review"). New business rules are added by editing that JSON
  file, not by writing Python.
- **Orchestrator** (`orchestrator.py`) — the original file-based runner: seeds `shared/input/`,
  drives each stage over the file protocol in order, writes results + `_summary.json`. Still works,
  still tested, unchanged from Homework 6 — this is the preserved Baseline.

## Homework 7: dynamic microservices pipeline

Two capabilities were added on top of the Homework 6 baseline, per the assignment brief ("take your
homework-6 project and add: a new agent + configurable rule engine, and a REST API gateway"):

1. **Every pipeline stage is now its own independently-deployable HTTP microservice** —
   `services/validator_service.py` (port 8001), `services/fraud_service.py` (8002),
   `services/compliance_service.py` (8003), `services/rule_engine_service.py` (8004). Each is a thin
   FastAPI wrapper (`GET /health`, `POST /process`) around one unchanged pure function from
   `pipeline/`. Nothing about the underlying logic changed — only the transport.
2. **A REST API gateway** (`gateway/app.py`, port 8080) replaces the file-drop orchestrator as the
   entry point. It holds **no business logic of its own** — it loads a dynamic spec
   (`config/pipeline-spec.json`), calls each configured microservice's URL in order
   (`gateway/pipeline_runner.py`), threads one `context` dict through every step, and persists
   results to `shared/results/` in the exact same shape `orchestrator.py` always used — so
   `frontend/` and `mcp/server.py` keep working unchanged, reading the same files.
3. **The spec is genuinely dynamic**: `PUT /pipeline-spec` hot-swaps the step order/selection at
   runtime — no restart. Steps can be reordered, disabled, or have their URL pointed elsewhere,
   entirely by editing JSON.
4. **`demo.sh`** starts all 5 processes (4 microservices + gateway), waits for health checks,
   submits the full `sample-transactions.json` batch through the gateway's REST API, prints a
   results table, and tears everything down — one command, zero manual steps.

### Before / after: how a transaction gets processed

**Homework 6 (file-based):**
```bash
python orchestrator.py
# orchestrator writes shared/input/TXN001.json, moves it through
# shared/processing/ and shared/output/ as validator -> fraud_detector -> compliance
# each read/wrote the file directly, and the final verdict lands in shared/results/TXN001.json
```

**Homework 7 (HTTP microservices via the gateway):**
```bash
curl -X POST http://127.0.0.1:8080/transactions \
  -H 'Content-Type: application/json' \
  -d @sample-transactions.json   # (one record; see demo.sh for the full batch)
# gateway reads config/pipeline-spec.json, POSTs the transaction context to
# http://127.0.0.1:8001/process (validator), then :8002 (fraud_detector),
# :8003 (compliance), :8004 (rule_engine) — in whatever order the spec says —
# and writes the same shared/results/TXN001.json orchestrator.py would have.
```

### Architecture

```
sample-transactions.json
        │
        ▼
┌────────────────┐   PUT /pipeline-spec (hot-swap, no restart)
│    gateway     │◄───────────────────────────────────────────
│  :8080         │        config/pipeline-spec.json  (ordered, mixable steps)
└──────┬─────────┘        config/rules.json           (declarative custom rules)
       │ gateway/pipeline_runner.py walks spec["steps"] in the *configured*
       │ order, threading one `context` dict through each step's HTTP call
       │ and merging the response back in under the step's name.
       ▼
┌─────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│ validator_   │   │ fraud_       │   │ compliance_  │   │ rule_engine_ │
│ service:8001 │   │ service:8002 │   │ service:8003 │   │ service:8004 │
│ POST /process│   │ POST /process│   │ POST /process│   │ POST /process│
└──────┬───────┘   └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
       │ calls pipeline.validator   │ calls pipeline.fraud_   │ calls
       │ .validate_transaction()   │ detector.score_          │ pipeline.
       ▼ — UNCHANGED file          ▼ fraud_risk() — UNCHANGED │ rule_engine
                                                                │ .evaluate_
                                                                ▼ rules()

Gateway persists final results to shared/results/<id>.json + _summary.json — SAME format
Homework 6 always used — so frontend/ and mcp/server.py read results unchanged.
                 ┌────────────┴─────────────┐
                 ▼                           ▼
      frontend/ (FastAPI dashboard)   mcp/server.py (FastMCP)
      "Run Pipeline" button now      get_transaction_status
      POSTs to gateway :8080/        list_pipeline_results
      pipeline/run instead of        resource pipeline://summary
      calling orchestrator() in-process
```

### Try it: prove the spec is actually dynamic

```bash
curl http://127.0.0.1:8080/pipeline-spec                    # see the default step order
curl -X PUT http://127.0.0.1:8080/pipeline-spec -d '{...}'   # disable "compliance", reorder steps, etc.
curl -X POST http://127.0.0.1:8080/pipeline/run              # re-run — behavior changes immediately
```
Disabling the `compliance` step, for example, turns both `requires_review` transactions in the
sample batch into `approved` — no code change, no restart.

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.11 |
| Pipeline / orchestrator | Standard library (`decimal`, `pathlib`, `json`) — no framework needed for file-based stages |
| Microservices + gateway *(Homework 7)* | FastAPI per service, `httpx.Client` for gateway→service calls, `httpx.MockTransport` for network-free tests |
| Front-end | FastAPI + `StaticFiles`, plain HTML/CSS/JS dashboard (no build step) |
| Custom MCP server | FastMCP |
| Tests | pytest + pytest-cov (100% coverage; hard gate at 80%) |
| Coverage gate | Claude Code `PreToolUse` hook + a real `git pre-push` hook, both running `scripts/check_coverage.sh` |
| Skills | `.claude/commands/write-spec.md`, `run-pipeline.md`, `validate-transactions.md`, `run-gateway-demo.md`, `reconfigure-pipeline.md` |

## Repository layout

See `agents.md` for the full layout and conventions (money as `Decimal`, no PII in logs, file-based
stage protocol, the microservice/gateway architecture, etc.).

## How to run it

See `HOWTORUN.md` for setup, running the pipeline (file-based *or* microservices), the front-end,
the MCP server, `demo.sh`, and the tests.

## AI-assisted development notes

- `specification.md` was produced first (Agent 1) for the Homework 6 baseline, then extended with a
  new section for the Homework 7 microservices/rule-engine work, following the same template.
- `research-notes.md` documents the context7 queries used while building the FastAPI front-end and
  FastMCP server (Homework 6), plus new queries made while building the multi-service gateway
  architecture (Homework 7).
- **Different models for different roles (Homework 7):** the specification/architecture write-up
  and `agents.md` extension (Agent 5 — Pipeline Configuration) were delegated to an Opus-tier agent
  for the reasoning-heavy work; mechanical test scaffolding (`tests/test_services.py`) was delegated
  to a Haiku-tier agent and reviewed; the gateway/services/rule-engine implementation itself was
  written directly for consistency with the existing code style. See `research-notes.md` for details.
- `tests/` targets ≥ 90%; the actual run is 100% coverage across all modules (pipeline, orchestrator,
  frontend, mcp, services, gateway), enforced by the coverage-gate hook described above.
- `README.md` / `HOWTORUN.md` / the presentation (Agent 4) were updated last, once the working
  system existed to document accurately.
- `docs/presentation.pdf`/`.pptx` (English) and `docs/presentation-ua.pdf`/`.pptx` (Ukrainian) are a
  modern, investor-pitch-style Homework 7 summary — architecture, the dynamic rule engine, the API
  gateway, a real architecture-diagram slide, and the multi-model build workflow — both built from
  one shared renderer in `scripts/build_presentation.py` so all four files stay in sync. See
  `HOWTORUN.md` §10 to regenerate them.
