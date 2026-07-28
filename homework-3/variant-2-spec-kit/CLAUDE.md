---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

<!-- AGENT CONTEXT FILE — Spec Kit style. Regenerate this when a new feature plan is added;
     keep it short (token-efficient) — durable governance lives in .specify/memory/constitution.md,
     not here. Manual additions between the markers below are preserved across regeneration. -->

# Virtual Card Lifecycle — Agent Context

## Active Technologies

- Python 3.12+, FastAPI (async), Pydantic v2, SQLAlchemy 2.x (async), Alembic — from `specs/001-virtual-card-lifecycle/plan.md`
- PostgreSQL (primary storage, no cache layer in the authorization-time limit-check path)
- pytest, pytest-asyncio, hypothesis

## Project Structure

```
.specify/memory/constitution.md          # non-negotiable governance — read this first
specs/001-virtual-card-lifecycle/
├── spec.md          # WHAT/WHY, no implementation details
├── plan.md          # HOW, tech stack, Constitution Check gate
├── research.md       # decisions + rationale for open questions
├── data-model.md     # entities, fields, state machine
├── contracts/        # per-endpoint request/response/error contracts
├── quickstart.md     # scenario-driven validation narrative
└── tasks.md           # dependency-ordered, executable task list (T001…)
```

## Commands

This homework does not include an implementation step, so no build/test commands apply yet. When implementation begins, add the actual lint/test/run commands here (kept short — this section should stay a quick reference, not a manual).

## Code Style

- Money: integer minor units + ISO 4217 currency code, never `float`.
- IDs: ULIDs, prefixed by entity type (`card_`, `hold_`, `audit_`).
- Every mutating function takes an explicit `actor` (id + role) parameter — never inferred from a global.
- Business-rule functions are framework-free and independently unit-testable (see `plan.md` future `src/cards/state_machine.py`).

## Non-Negotiables (see `.specify/memory/constitution.md` for full rationale)

- Never log/persist a full PAN or CVV (Article I).
- Every state-changing action — success, denial, or block — writes one audit event (Article II).
- Fail closed on ambiguity/timeout/partial failure (Article III).
- Compliance-hold check runs before every other rule on every mutation (Article IV).
- Every mutating endpoint requires an idempotency key (Article V).

## Recent Changes

- 2026-07-28: Added `001-virtual-card-lifecycle` — spec, plan, research, data model, contracts, quickstart, and tasks completed; Constitution v1.0.0 ratified.

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
