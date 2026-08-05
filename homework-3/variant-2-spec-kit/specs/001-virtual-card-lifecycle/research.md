---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Phase 0 Research: Virtual Card Lifecycle

Each item: **Decision** / **Rationale** / **Alternatives considered**.

## 1. Performance target sourcing

- **Decision**: freeze/unfreeze p95 < 300ms; issuance p95 < 2s; authorization-time limit check p99 < 150ms; transaction list p95 < 500ms (full table in `plan.md`).
- **Rationale**: freeze/unfreeze is the feature's fraud-response action and must feel instant to an anxious user. The authorization check is bounded by the card network's own end-to-end timeout envelope (typically ~500ms across all parties), so 150ms leaves headroom for the rest of the chain. Issuance and transaction-list are less latency-sensitive, non-blocking paths.
- **Alternatives considered**: a single blanket "p95 < 500ms for everything" target — rejected because it would either over-constrain the transaction-list path for no user benefit, or under-constrain the freeze action that actually needs speed.

## 2. State representation for compliance holds

- **Decision**: `COMPLIANCE_HOLD` is a first-class value in the same status enum as `ACTIVE`/`FROZEN`, not a separate boolean flag layered on top.
- **Rationale**: a card has exactly one authoritative state at any time; a separate boolean risks combinations like `status=FROZEN, hold=true` vs. `status=ACTIVE, hold=true` that require every reader to reconcile two fields instead of one.
- **Alternatives considered**: boolean `isOnHold` alongside `status` — rejected for the combined-state ambiguity above; it would also require every consumer of `status` to remember to also check the flag, which is exactly the kind of "forgot to check it" failure Constitution Article IV is meant to prevent.

## 3. Consistency model split (status vs. transactions)

- **Decision**: card **status** reads are strongly consistent (immediate read-after-write); **transaction list** reads tolerate up to 5s of eventual consistency, disclosed to the caller.
- **Rationale**: status drives fraud-safety decisions (a just-frozen card must never read back as active); transactions arrive asynchronously from an external processor pipeline this feature doesn't own, and forcing strong consistency there would mean either blocking on the upstream pipeline or duplicating its guarantees for no safety benefit.
- **Alternatives considered**: strong consistency everywhere — rejected as unnecessarily costly for the transaction-list path; eventual consistency everywhere — rejected because it would allow a frozen card to transiently read as active, a fraud-safety regression.

## 4. Idempotency dedupe window

- **Decision**: 24 hours, keyed on `(endpoint, idempotency_key, sha256(body))`.
- **Rationale**: covers realistic retry scenarios (mobile client reconnects, background job retries after an overnight outage) without unbounded storage growth.
- **Alternatives considered**: 1 hour — too short for a client that retries after being offline overnight; 7 days — no realistic retry scenario needs it, and it multiplies storage cost for no benefit.

## 5. Dual control for compliance-hold release

- **Decision**: release requires two distinct `compliance_officer` identities — a requester and a separate approver.
- **Rationale**: hold release is the one action in this feature that can directly reverse a fraud/AML-motivated block; segregation of duties here mirrors how account-takeover and AML review processes work in real fintech compliance teams.
- **Alternatives considered**: single officer + a logged reason — rejected as insufficient segregation of duties for an AML-adjacent action; this was explicitly resolved during the Clarifications pass in `spec.md` rather than left ambiguous.

## 6. Fail-closed resolution for issuance failure classes

- **Decision**: three failure classes are enumerated and each resolves to a distinct non-active state: processor timeout → `ISSUANCE_FAILED`; DB write failure after processor success → `ISSUANCE_FAILED` + reconciliation flag; ambiguous/partial upstream response → `ISSUANCE_FAILED` (never optimistically `ACTIVE`).
- **Rationale**: naming the failure classes explicitly (rather than a generic "handle errors gracefully") prevents an implementer from inventing a fourth, unreviewed resolution path.
- **Alternatives considered**: a generic retry-then-succeed-optimistically pattern — rejected; it directly violates Constitution Article III (fail-closed) by allowing a card to become active on unconfirmed data.

## 7. Account-level active-card cap

- **Decision**: 5 active cards per account (configurable, but this is the assumed default).
- **Rationale**: bounds the fraud/support surface per account while comfortably covering realistic use cases (a primary card, a couple of budgeting sub-cards, a backup).
- **Alternatives considered**: unlimited — rejected, unbounded fraud surface; 1 — rejected, too restrictive for legitimate multi-purpose use (e.g., separate subscription-only card).
