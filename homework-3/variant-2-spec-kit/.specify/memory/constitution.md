---
author: Pavlo Svyntsytskyi
version: 1.0.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Virtual Card Lifecycle — Project Constitution

**Ratified**: 2026-07-28 · **Version**: 1.0.0

This constitution governs every feature built under this project, starting with `specs/001-virtual-card-lifecycle/`. It is the non-negotiable layer: a plan or task list that conflicts with an Article below must either change or be explicitly justified in that feature's `plan.md` Complexity Tracking table — it may not silently override this document.

## Article I — Security-First Data Handling (NON-NEGOTIABLE)

Full PAN and CVV are never logged, never returned in an error payload, and never persisted in plaintext, in any environment including local development and test fixtures. PAN is tokenized at rest. CVV exists only for a one-time reveal and is not stored past its reveal window. Every surface (API, UI, support tooling, logs) defaults to masked-last-4 display. Any new field that touches PAN/CVV/full account number requires human compliance review before it is added to a data model.

**Rationale**: this is a card-data feature in a regulated environment; a single leaked PAN/CVV is a reportable incident, not a bug.

## Article II — Auditability Is Not Optional

Every state-changing action — whether it succeeds, is denied, or is blocked by a hold — produces exactly one immutable audit record with actor, role, reason (where applicable), before/after state, and a server-generated timestamp. Audit records are append-only: a bug that produced a bad event is corrected with a new corrective event, never by deleting or editing history.

**Rationale**: "we can prove what happened and who authorized it" is the core deliverable of a compliance-facing feature; an audit trail with gaps is equivalent to no audit trail.

## Article III — Fail-Closed by Default

Any ambiguity, timeout, exception, or partial-failure condition during issuance or authorization resolves to deny/no-op. A feature may not add a fallback path that turns an error into an implicit allow, active, or approved state.

**Rationale**: in a payments-adjacent system, an availability failure that degrades to "decline" is recoverable; one that degrades to "silently approve" is not.

## Article IV — Compliance Precedence

A compliance hold overrides every cardholder-initiated action, without exception. The hold check runs before any other business rule in every mutation and authorization path, implemented once as a shared guard and reused — never re-derived per endpoint.

**Rationale**: an override authority that can be routed around by a code path that "forgot" to check it is not an override authority.

## Article V — Idempotent & Reliable by Construction

Every mutating endpoint requires an idempotency key and dedupes retries for 24 hours. Outbound calls to external systems of record (e.g., an issuing processor) use at-least-once delivery with retry and a dead-letter queue; the local system never advances a resource to a confirmed state on an unconfirmed upstream response.

**Rationale**: retries are a certainty over a feature's lifetime (client bugs, network blips, mobile connectivity); the feature must be correct under retry from day one, not patched for it later.

## Article VI — Test-First Verification (NON-NEGOTIABLE)

Every documented state transition — valid and invalid — has a corresponding test expectation before the task defining it is considered done. Every edge case enumerated in `spec.md` has a corresponding test expectation. Every permission boundary has a negative-path test expectation. A task that only covers the happy path is not done.

**Rationale**: in this domain the edge cases and denial paths are the feature's actual value; skipping them to "finish faster" ships the wrong feature.

## Article VII — Simplicity & Traceability

Every low-level task traces to a functional requirement or mid-level objective in `spec.md`. No speculative abstraction, no config option, no extensibility hook is added without a named present-day requirement driving it.

**Rationale**: unrequested flexibility in a regulated data model is unreviewed surface area — it has to be justified like everything else, not assumed free.

---

## Governance

- This constitution supersedes ad hoc conventions in any individual `plan.md` or `tasks.md`.
- Amendments require a documented rationale and, for Articles I, II, III, IV, and VI (marked or implied NON-NEGOTIABLE), a compliance sign-off — recorded as a dated entry appended below.
- Every `plan.md` must include a Constitution Check section confirming compliance (or documenting an explicitly approved deviation) before Phase 0 research begins, and again after Phase 1 design.
- Versioning: MAJOR for removing/redefining an Article, MINOR for adding an Article or materially expanding guidance, PATCH for wording/clarity fixes.

**Amendment log**: none since ratification.
