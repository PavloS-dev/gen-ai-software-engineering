---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:17:31Z
last-modified: 2026-07-28T19:17:31Z
---

# agents.md — Virtual Card Lifecycle

Guidelines for any AI coding agent (Claude Code, Copilot, Cursor, etc.) working on the Virtual Card Lifecycle feature described in `specification.md`. This file is the **behavioral contract**: when the spec is silent or ambiguous, follow the defaults here rather than guessing.

---

## 1. Tech stack assumptions

- **Language/runtime**: Python 3.12+.
- **API framework**: FastAPI (async), Pydantic v2 for request/response models.
- **Persistence**: PostgreSQL via SQLAlchemy 2.x (async engine); Alembic for migrations.
- **IDs**: ULIDs (`python-ulid` or equivalent), prefixed per §4.2 of the spec (`card_…`, `hold_…`, `audit_…`).
- **Money**: `int` minor-units (cents) + ISO 4217 currency code field. Never `float`, never `Decimal`-as-string-parsed-loosely — if a decimal type is used at the boundary, it is converted to integer minor units immediately and minor units are the only representation that persists or crosses a service boundary.
- **Testing**: pytest + pytest-asyncio; `hypothesis` encouraged for state-machine property tests.
- **Structured logging**: JSON logs via `structlog` or equivalent, with a PII/secret-scrubbing processor installed by default (see §4).

Treat these as defaults for a greenfield implementation of this spec. If the actual repo already has an established stack, **match the existing stack** instead of introducing a new one — do not add a second ORM, framework, or logging library alongside an existing one.

## 2. Domain rules the agent must never violate

1. **State machine is closed.** Only the transitions listed in `specification.md` §4.3 are valid. If a task seems to require a transition not in that table, stop and flag it — do not invent a new transition to make a task pass.
2. **Compliance-hold precedence is absolute.** Any code path that mutates card state or authorizes a transaction must check for an active `COMPLIANCE_HOLD` **before** evaluating any other rule (cardholder intent, limits, freeze status). This check is implemented once, as a shared guard/decorator, and reused — never re-implemented per endpoint.
3. **Fail closed, not open.** On timeout, exception, partial write, or ambiguous upstream response during issuance or authorization, the default outcome is `ISSUANCE_FAILED` / `DECLINED`. An agent must never add a fallback path that resolves an error into an implicit `ACTIVE`/`APPROVED` state.
4. **Idempotency is mandatory on every mutating endpoint.** No new `POST`/`PUT`/`PATCH` endpoint ships without `Idempotency-Key` handling per the shared middleware contract (spec Task H1).
5. **Terminal states stay terminal.** `CLOSED`, `REPLACED`, and `ISSUANCE_FAILED` have no outbound transitions, for any role, including compliance. If a requirement implies reopening a closed card, that is a new card, not a resurrected one.

## 3. Code style & structure

- Type-hint everything; no `Any` in a public function signature without a comment explaining why it's unavoidable.
- One module per bounded concern: card issuance, freeze/status, limits, holds, audit emission — mirrors the task Groups (A–H) in the spec so a reviewer can map code to spec section directly.
- Business-rule functions (eligibility checks, state-transition validation, limit enforcement) are pure and unit-testable in isolation from the web framework — no FastAPI `Request`/DB session threaded into a rule function's signature.
- Every mutating service function takes an explicit `actor` (id + role) parameter — never infer the actor from a global/thread-local, since the actor is required on every audit event.

## 4. Security & compliance constraints (non-negotiable)

- **Never log, print, or serialize a full PAN or CVV**, in any environment, including local dev and test fixtures — use the processor's documented sandbox test PANs, and mask to last-4 in every log statement, fixture repr, and error message.
- **CVV is never persisted** beyond the one-time reveal window (spec Task A4). No "just in case" caching.
- Secrets (processor API keys, encryption keys) come from the existing secrets manager — never hardcoded, never committed, never read from a plain `.env` checked into git.
- Any new field added to a card-related model must be checked against the PCI-scope boundary (spec §8.1.3) before being added — if it's PAN-adjacent cardholder data, escalate to a human compliance reviewer rather than deciding unilaterally.
- Dual-approval logic (compliance-hold release, spec Task E2) must be enforced server-side with two distinct authenticated identities — never trust a client-supplied "approved by" field.

## 5. Testing & verification expectations

- Every new endpoint ships with: at least one happy-path integration test, one test per documented error code, and one permission-boundary test (wrong role → `403`).
- Every state-machine transition (valid and invalid) has a corresponding unit test — an invalid transition attempt must be asserted to raise/reject, not merely "not tested."
- Every mutating action's test suite asserts an `AuditEvent` was written with the correct `outcome` (`SUCCESS`/`DENIED`/`BLOCKED`), not just that the HTTP response looked right.
- Do not mark a task "done" if it only satisfies the happy path from §6 of the spec — the linked Edge Cases in §7 for that objective must also have a corresponding test.
- Minimum coverage bar for new modules in this feature: 85%, matching this course's homework-2 precedent.

## 6. How the agent should treat edge cases and ambiguity

- If a spec task references an edge case (spec §7) that the current implementation doesn't yet handle, **implement the edge-case handling in the same change** — do not ship the happy path and defer the edge case to "later."
- If a requirement is genuinely ambiguous (not covered by spec §6 or §7), the agent should **ask a clarifying question** rather than pick a default silently — this is a regulated-domain feature; silent assumptions about compliance behavior are a liability, not a productivity win.
- When in doubt between "more permissive" and "more restrictive," choose restrictive and flag it for human review — this mirrors the fail-closed principle in §2.3 above, applied to design ambiguity rather than runtime failure.
- Never delete or "clean up" an audit event, even one that looks redundant or generated by a bug — audit records are append-only by design; fixing a bug that caused a bad event means adding a corrective note, not removing history.
