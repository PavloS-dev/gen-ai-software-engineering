---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Implementation Plan: Virtual Card Lifecycle

**Branch**: `001-virtual-card-lifecycle` | **Date**: 2026-07-28 | **Spec**: [`spec.md`](spec.md)
**Input**: Feature specification from `spec.md`

## Summary

A self-service virtual card lifecycle (issuance, freeze/unfreeze, spend limits, transaction visibility, replacement, closure) with a compliance-hold override authority and a full audit trail, for a regulated fintech account. Technical approach: a single backend service exposing a card-domain API over an existing account/authN and settled-transaction pipeline, backed by PostgreSQL, with every mutating path routed through a shared idempotency + compliance-hold guard before any business rule executes.

## Technical Context

| Dimension | Value |
|---|---|
| Language/Version | Python 3.12+ |
| Primary Dependencies | FastAPI (async), Pydantic v2, SQLAlchemy 2.x (async), Alembic |
| Storage | PostgreSQL (primary), no cache layer in the authorization-time limit-check path (see Constitution Article IV / `research.md`) |
| Testing | pytest, pytest-asyncio, hypothesis (state-machine property tests) |
| Target Platform | Containerized Linux service, deployed behind the existing API gateway |
| Project Type | Single backend service (web API) — no new frontend in this feature |
| Performance Goals | See NFR-001..004 in `spec.md`; concrete budgets in the table below |
| Constraints | PCI-DSS scope boundary (tokenized PAN, no CVV persistence); fail-closed on ambiguity (Constitution Article III); dual control on hold release (Constitution Article IV) |
| Scale/Scope | Assumed 5 active cards/account max; nightly reconciliation must cover up to 100k cards within a 2-hour window |

**Performance budgets** (assumed targets, rationale in `research.md`):

| Operation | Target |
|---|---|
| Freeze / unfreeze (local state change) | p95 < 300 ms |
| Card issuance (incl. processor round trip) | p95 < 2 s |
| Authorization-time limit check | p99 < 150 ms |
| Transaction list (≤90 days, ≤10k txns, paginated) | p95 < 500 ms |
| Card status read-after-write | immediate, strongly consistent |
| Transaction list read-after-write | ≤ 5 s eventual, disclosed via response metadata |
| Freeze/unfreeze rate limit | 20 / card / rolling hour |
| Limit-change rate limit | 5 / card / rolling hour, then soft fraud-flag |
| Nightly reconciliation throughput | 100k cards / 2-hour window |

## Constitution Check

*Gate: must pass before Phase 0 research, and re-checked after Phase 1 design.*

| Article | Compliance in this plan | Status |
|---|---|---|
| I — Security-First Data Handling | PAN tokenized at rest; CVV one-time reveal only; masked-last-4 default everywhere (`data-model.md` Card entity) | PASS |
| II — Auditability Is Not Optional | Every mutating contract in `contracts/cards-api.md` documents its audit event; `AuditEvent` entity covers success/deny/block | PASS |
| III — Fail-Closed by Default | Issuance/authorization failure modes explicitly resolve to `ISSUANCE_FAILED`/decline (`data-model.md`, `research.md` item 6) | PASS |
| IV — Compliance Precedence | Shared hold-check guard defined once, referenced by every mutating contract, not re-implemented per endpoint | PASS |
| V — Idempotent & Reliable by Construction | `Idempotency-Key` required on all mutating contracts; processor calls use retry + DLQ (`contracts/cards-api.md`) | PASS |
| VI — Test-First Verification | `tasks.md` places contract/acceptance test definitions before core task definitions | PASS |
| VII — Simplicity & Traceability | Every task in `tasks.md` cites the FR(s)/entity it serves; no unrequested config surface introduced | PASS |

**Initial Constitution Check (pre-research)**: PASS — no deviations required.
**Post-Design Constitution Check (post Phase 1)**: PASS — `data-model.md` and `contracts/` did not introduce anything outside the Articles above.

## Project Structure

### Documentation (this feature)

```
specs/001-virtual-card-lifecycle/
├── spec.md              # WHAT/WHY — functional requirements, scenarios, edge cases
├── plan.md              # this file — HOW, technical context, constitution gate
├── research.md          # Phase 0 — decisions & rationale for open design questions
├── data-model.md         # Phase 1 — entities, fields, validation, state machine
├── quickstart.md        # Phase 1 — scenario-driven validation walkthrough
├── contracts/
│   └── cards-api.md     # Phase 1 — endpoint-level contracts (request/response/errors)
└── tasks.md              # Phase 2 output (generated after /tasks) — dependency-ordered task list
```

### Source (future implementation — not created by this homework; shown for planning context only)

```
src/
├── cards/
│   ├── models.py         # Card, CardLimit, CardStatusHistory, ComplianceHold ORM models
│   ├── state_machine.py  # pure transition-validation logic, framework-free
│   ├── service.py        # issuance/freeze/limits/replace/close business logic
│   ├── authorization.py   # authorization-time limit + hold check
│   ├── audit.py           # AuditEvent emission helper
│   └── api.py             # FastAPI routes, thin — delegates to service.py
└── shared/
    ├── idempotency.py     # shared idempotency-key middleware
    └── guards.py           # shared compliance-hold precondition guard
tests/
├── unit/                  # state machine, validators
├── integration/           # API + audit-log + notification
└── e2e/                   # full lifecycle scenarios from quickstart.md
```

**Structure Decision**: single-service project (no separate frontend/mobile split needed for this feature) — matches "Project Type: single backend service" above.

## Phase 0: Outline & Research

Unknowns and design choices worth recording before committing to a data model: performance-target sourcing, state-representation for holds, consistency-model split, idempotency window sizing, dual-control mechanics, and the account-level card-count cap. All resolved in [`research.md`](research.md); no unresolved `NEEDS CLARIFICATION` markers remain.

## Phase 1: Design & Contracts

*Prerequisite: `research.md` complete.*

1. Entities and the closed-set state machine extracted from `spec.md` → [`data-model.md`](data-model.md).
2. Per-endpoint contracts (request/response/error codes) derived from the functional requirements → [`contracts/cards-api.md`](contracts/cards-api.md).
3. Acceptance scenarios from `spec.md` translated into an executable validation narrative → [`quickstart.md`](quickstart.md).
4. Constitution re-checked post-design (table above) — PASS.

## Phase 2: Task Planning Approach

*This section describes what `/tasks` will do — it does not execute it. `tasks.md` is a separate, already-generated artifact in this package for homework purposes.*

The task-generation strategy: load `.specify/templates/tasks-template.md` (implied), derive one task per contract endpoint (marked `[P]` where contracts touch independent files), one task per entity in `data-model.md`, one task per acceptance scenario in `quickstart.md`, and one task per edge case in `spec.md` — ordered so contract/acceptance-test *definitions* precede the core task definitions they validate (TDD ordering, per Constitution Article VI), and so entity tasks precede endpoint tasks that depend on them.

## Complexity Tracking

*No entries — no Constitution Article required a deviation in this plan.*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| — | — | — |
