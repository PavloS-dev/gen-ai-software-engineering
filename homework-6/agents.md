# agents.md — Transaction Processing Pipeline

This file gives any AI coding agent (Claude Code, Copilot, etc.) working in `homework-6/` the
project-specific context it needs, in addition to whatever generic instructions it already has.

## Project summary

A file-based transaction processing pipeline (validation → fraud detection → compliance) for a
banking capstone assignment. See `specification.md` for the full spec — treat it as the source of
truth for behavior. Sample input lives in `sample-transactions.json`.

## The four workflow agents

This project is built and reviewed as four distinct roles. When asked to act as one of them, stay
in that role rather than doing everything at once:

| Agent | Role | Primary output |
|-------|------|-----------------|
| **Agent 1 — Specification** | Turns requirements into `specification.md` | `specification.md`, invoked via the `/write-spec` skill |
| **Agent 2 — Code generation** | Implements pipeline stages, orchestrator, front-end | `pipeline/`, `orchestrator.py`, `frontend/`, using context7 for framework lookups (log queries in `research-notes.md`) |
| **Agent 3 — Unit tests** | Writes tests and keeps the coverage gate green | `tests/`, must not merge/push below 80% coverage |
| **Agent 4 — Documentation** | Produces README/HOWTORUN/presentation | `README.md`, `HOWTORUN.md`, `docs/` |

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

## Where things live

```
homework-6/
├── specification.md          # source of truth for behavior
├── agents.md                 # this file
├── orchestrator.py           # runs the 3-stage pipeline
├── pipeline/                 # validator, fraud_detector, compliance, currency, messages, audit
├── frontend/                 # FastAPI dashboard
├── mcp/server.py             # custom FastMCP server (get_transaction_status, list_pipeline_results, pipeline://summary)
├── tests/                    # pytest suite, isolated from real shared/
├── research-notes.md         # context7 queries used while building pipeline/frontend
├── .claude/commands/         # /write-spec, /run-pipeline, /validate-transactions
├── .claude/settings.json     # coverage-gate pre-push hook
└── docs/                     # screenshots + presentation.pdf
```

## When extending this pipeline

- New pipeline stages go in `pipeline/`, get wired into `orchestrator.py`'s stage sequence, and get
  their own `tests/test_<stage>.py` before being considered done.
- If you add a new required field to the transaction schema, update `specification.md` first, then
  `pipeline/validator.py`, then the tests — in that order.
