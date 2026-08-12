# Transaction Processing Pipeline — Homework 6 Capstone

Created by **Pavlo Svyntsytskyi**

## What this is

A file-based, multi-stage transaction processing pipeline for a fictional bank. It ingests raw
transaction records, validates them, scores each one for fraud risk, and runs a compliance check —
producing an auditable outcome (`approved`, `requires_review`, or `rejected` with a reason) for
every transaction, plus an aggregate run summary.

The pipeline stages never call each other directly. They only communicate through JSON files
dropped in `shared/{input,processing,output,results}/`, following the message envelope described in
`specification.md`. That keeps each stage independently testable (see `tests/`, 100% coverage) and
means the same protocol could host a stage written in a different language without changing the
others. A small FastAPI dashboard and a custom FastMCP server sit on top, both reading from the
same `shared/results/` files the pipeline produces.

## Pipeline stage responsibilities

- **Validator** (`pipeline/validator.py`) — checks required fields are present, parses `amount` as
  a positive `decimal.Decimal`, and validates the currency code against an ISO 4217 allow-list.
  Anything that fails here is written straight to `shared/results/` as `rejected`.
- **Fraud Detector** (`pipeline/fraud_detector.py`) — scores validated transactions 0–100 on three
  factors (high value ≥ $10,000, unusual timing 00:00–05:59 UTC, cross-border currency/country
  mismatch), derives a `risk_level`, and flags transactions for manual review.
- **Compliance** (`pipeline/compliance.py`) — rejects transactions whose destination country is on
  a restricted list, routes fraud-flagged transactions to `requires_review`, and otherwise approves.
- **Orchestrator** (`orchestrator.py`) — seeds `shared/input/`, drives each stage over the file
  protocol in order, writes the final outcome per transaction to `shared/results/`, and writes
  `shared/results/_summary.json`.

## Architecture

```
                     sample-transactions.json
                              │
                              ▼
                     ┌─────────────────┐
                     │  orchestrator   │  seeds shared/input/
                     └────────┬────────┘
                              ▼
   shared/input/ ──► ┌────────────────┐
                      │   validator    │  required fields, Decimal amount,
                      └───┬────────┬───┘  ISO 4217 currency
                 invalid  │        │ valid
                          │        ▼
                          │  shared/output/ ──► ┌──────────────────┐
                          │                      │  fraud_detector  │  risk score 0-100,
                          │                      └─────────┬────────┘  high-value / timing /
                          │                                │           cross-border factors
                          │                                ▼
                          │                       shared/output/ ──► ┌──────────────┐
                          │                                          │  compliance  │  restricted
                          │                                          └──────┬───────┘  country,
                          │                                                 │          review routing
                          ▼                                                 ▼
                     shared/results/<transaction_id>.json  ◄────────────────┘
                     shared/results/_summary.json  (aggregate counts)
                              │
                 ┌────────────┴─────────────┐
                 ▼                           ▼
      frontend/ (FastAPI dashboard)   mcp/server.py (FastMCP)
      GET /, /api/summary,            get_transaction_status
      /api/results, POST /api/run     list_pipeline_results
                                       resource pipeline://summary
```

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.11 |
| Pipeline / orchestrator | Standard library (`decimal`, `pathlib`, `json`) — no framework needed for file-based stages |
| Front-end | FastAPI + `StaticFiles`, plain HTML/CSS/JS dashboard (no build step) |
| Custom MCP server | FastMCP |
| Tests | pytest + pytest-cov (100% coverage; hard gate at 80%) |
| Coverage gate | Claude Code `PreToolUse` hook + a real `git pre-push` hook, both running `scripts/check_coverage.sh` |
| Skills | `.claude/commands/write-spec.md`, `run-pipeline.md`, `validate-transactions.md` |

## Repository layout

See `agents.md` for the full layout and conventions (money as `Decimal`, no PII in logs, file-based
stage protocol, etc.).

## How to run it

See `HOWTORUN.md` for setup, running the pipeline, the front-end, the MCP server, and the tests.

## AI-assisted development notes

- `specification.md` was produced first (Agent 1), following the template in
  `specification-TEMPLATE-hint.md`-equivalent structure from Homework 3, before any code was written.
- `research-notes.md` documents the context7 queries used while building the FastAPI front-end and
  the FastMCP server (Agent 2).
- `tests/` (Agent 3) targets ≥ 90%; the actual run is 100% coverage across all modules, enforced by
  the coverage-gate hook described above.
- `README.md` / `HOWTORUN.md` / the presentation (Agent 4) were generated last, once the working
  system existed to document accurately.
- `docs/presentation.pdf` (+ `docs/presentation.pptx` source) is a Cars-themed capstone summary in
  Ukrainian, built from `scripts/build_presentation.py` — see `HOWTORUN.md` §8 to regenerate it.
