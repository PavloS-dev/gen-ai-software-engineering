---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Tasks: Virtual Card Lifecycle

**Input**: Design documents from `specs/001-virtual-card-lifecycle/` (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/cards-api.md`, `quickstart.md`)
**Prerequisites**: `plan.md` Constitution Check = PASS (see `plan.md`)

`[P]` = can be worked in parallel (touches a different artifact/file, no dependency on another pending task in this list). Tasks without `[P]` either share a file with another task or depend on one listed under "Dependencies" below.

> **Note on `[P]` and shared files**: `data-model.md`, `contracts/cards-api.md`, and `quickstart.md` are each single documents for this homework's readability. In a real implementation these entities/contracts would live in separate source files (see `plan.md` future `src/` layout) and the corresponding tasks would be genuinely file-parallel. `[P]` below marks tasks that *would* be parallel-safe under that real layout, even though they land in a shared doc here.

## Phase 3.1: Setup

- **T001** Confirm the documentation skeleton (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`) exists under `specs/001-virtual-card-lifecycle/`.
- **T002 [P]** Confirm `.specify/memory/constitution.md` v1.0.0 is ratified and cited by `plan.md`'s Constitution Check.
- **T003 [P]** Document the read-only external dependencies (Account service, AuthN/AuthZ, settled-transaction pipeline, audit-log service, notification service) in `plan.md` Technical Context.

## Phase 3.2: Acceptance Scenarios First (Constitution Article VI — define before core)

- **T004 [P]** Write Story 1 (issue → freeze → unfreeze) in `quickstart.md` — validates FR-001, FR-003, FR-004, FR-013, FR-015.
- **T005 [P]** Write Story 2 (spend limits apply prospectively) in `quickstart.md` — validates FR-006, FR-007.
- **T006 [P]** Write Story 3 (compliance hold overrides cardholder, dual control) in `quickstart.md` — validates FR-009, FR-010, FR-013, FR-019.
- **T007 [P]** Write Story 4 (replacement preserves limits/history) in `quickstart.md` — validates FR-011, FR-020.
- **T008 [P]** Write Story 5 (closure is terminal) in `quickstart.md` — validates FR-012.
- **T009 [P]** Write Story 6 (transaction staleness disclosure) in `quickstart.md` — validates FR-008, FR-017, NFR-002.
- **T010 [P]** Write Story 7 (permission boundaries) in `quickstart.md` — validates FR-019.

## Phase 3.3: Core — Entities & Shared Guards

- **T011 [P]** Define `Card` entity + closed-set state machine in `data-model.md` — serves MO/FR-001, FR-004, FR-005, FR-011, FR-012.
- **T012 [P]** Define `CardLimit` entity in `data-model.md` — serves FR-006, FR-007.
- **T013 [P]** Define `ComplianceHold` entity in `data-model.md` — serves FR-009, FR-010.
- **T014 [P]** Define `CardStatusHistory` entity in `data-model.md` — serves FR-020.
- **T015 [P]** Define `AuditEvent` entity in `data-model.md` — serves FR-013.
- **T016** Define the shared idempotency-key guard (dedupe window, conflict behavior) referenced by every mutating contract in Phase 3.4 — serves FR-015. *Depends on: none.*
- **T017** Define the shared compliance-hold precondition guard, evaluated first by every mutating contract except hold placement/release — serves Constitution Article IV. *Depends on: T011, T013.*

## Phase 3.4: Core — Contracts

*All tasks below add a section to `contracts/cards-api.md`.*

- **T018** `POST /cards` issuance contract — FR-001, FR-002, FR-003. *Depends on: T011, T016.*
- **T019** `GET /cards/{id}/reveal` contract — FR-003. *Depends on: T011.*
- **T020** `POST /cards/{id}/freeze` contract (idempotent no-op case) — FR-004. *Depends on: T011, T016, T017.*
- **T021** `POST /cards/{id}/unfreeze` contract (hold precedence) — FR-005. *Depends on: T011, T013, T016, T017.*
- **T022** `PUT /cards/{id}/limits` contract (range validation, rate limit) — FR-006, FR-007, FR-018. *Depends on: T012, T016, T017.*
- **T023** Authorization-time check pseudo-flow (ordered evaluation) — FR-007. *Depends on: T012, T013.*
- **T024** `GET /cards/{id}/transactions` contract (`as_of` disclosure) — FR-008, FR-017. *Depends on: T011.*
- **T025** `POST /cards/{id}/compliance-hold` contract — FR-009. *Depends on: T013, T016.*
- **T026** `POST /cards/{id}/compliance-hold/release` contract (dual approval) — FR-010, FR-019. *Depends on: T013, T016.*
- **T027** `GET /cards/{id}/audit-events` contract (role restriction) — FR-013, FR-019. *Depends on: T015.*
- **T028** `POST /cards/{id}/replace` contract (atomic token swap, limit carry-forward) — FR-011. *Depends on: T011, T012, T014, T016, T017.*
- **T029** `POST /cards/{id}/close` contract (terminal, no reversal) — FR-012. *Depends on: T011, T014, T016, T017.*

## Phase 3.5: Integration

- **T030** Define the processor webhook retry/DLQ contract (at-least-once, backoff, DLQ + alert) — FR-014, `research.md` item 6. *Depends on: T018.*
- **T031** Define the cardholder notification template for hold placement (non-sensitive copy only) — FR-009. *Depends on: T025.*

## Phase 3.6: Polish

- **T032 [P]** Traceability pass: confirm every FR-0XX in `spec.md` is referenced by at least one task above; fix any gap.
- **T033 [P]** Cross-check: confirm every edge case in `spec.md` maps to a `quickstart.md` story or a `contracts/cards-api.md` error code.
- **T034 [P]** Finalize the performance-budget table in `plan.md` against the rationale in `research.md`.
- **T035** Run the full Review & Acceptance Checklist in `spec.md`; record sign-off (spec review + threat-model review + PCI-scope review + compliance review, per Variant 1 `specification.md` §8.1 for the equivalent checkpoints).

## Dependencies

```
T011-T015 (entities)        → T016, T017 (guards) → T018-T029 (contracts) → T030-T031 (integration) → T032-T035 (polish)
T004-T010 (acceptance)      → independent of T011-T029, but T035 cross-checks against them
T002, T003 (setup)          → no downstream code dependency, but T016/T017 assume the constitution and external deps are settled first
```

## Parallel Execution Example

```
# T011-T015 together (independent entities, would be separate files in a real repo):
Task: "Define Card entity + state machine in data-model.md"
Task: "Define CardLimit entity in data-model.md"
Task: "Define ComplianceHold entity in data-model.md"
Task: "Define CardStatusHistory entity in data-model.md"
Task: "Define AuditEvent entity in data-model.md"

# T004-T010 together (independent acceptance stories):
Task: "Write Story 1 in quickstart.md"
Task: "Write Story 2 in quickstart.md"
...
```
