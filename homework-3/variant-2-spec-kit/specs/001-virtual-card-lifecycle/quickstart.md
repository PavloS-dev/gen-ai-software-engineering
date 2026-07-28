---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Quickstart Validation: Virtual Card Lifecycle

A scenario-driven walkthrough that exercises the acceptance scenarios in `spec.md` end to end. In a real implementation this becomes the backbone of the e2e test suite (`tests/e2e/`, per `plan.md` Project Structure); here it documents exactly how each mid-level objective would be validated.

## Story 1 — Issue, freeze, and unfreeze a card

1. Seed an account with `kycStatus = VERIFIED`, `isActive = true`.
2. `POST /cards` with a fresh `Idempotency-Key` → expect `201`, `status: ACTIVE`, a `revealToken`.
3. `GET /cards/{id}/reveal?token=…` → expect the full PAN/CVV exactly once; repeat the same call → expect `410 REVEAL_TOKEN_EXPIRED`.
4. `POST /cards/{id}/freeze` → expect `200`, `status: FROZEN`; assert an `AuditEvent` with `outcome: SUCCESS` exists.
5. Repeat step 4 → expect `200` no-op, a second `AuditEvent` still written (Edge Case E-01).
6. `POST /cards/{id}/unfreeze` → expect `200`, `status: ACTIVE`.
7. **Validates**: FR-001, FR-003, FR-004, FR-013, FR-015.

## Story 2 — Spend limits apply prospectively

1. On the card from Story 1, `PUT /cards/{id}/limits` with `dailyLimitMinor: 10000, monthlyLimitMinor: 200000`.
2. Simulate an authorization request under the limit → expect approve.
3. Simulate an authorization request that would exceed the daily limit → expect decline with a limit-specific reason.
4. Lower the daily limit below an already-pending (unsettled) authorization's amount → expect the pending authorization is **not** retroactively declined (Edge Case E-05).
5. **Validates**: FR-006, FR-007.

## Story 3 — Compliance hold overrides the cardholder

1. As `compliance_officer` A, `POST /cards/{id}/compliance-hold` with `reason: SUSPECTED_FRAUD`.
2. As the cardholder, attempt `POST /cards/{id}/unfreeze` (or freeze) → expect `403 COMPLIANCE_HOLD_ACTIVE`; assert the `AuditEvent` has `outcome: BLOCKED`.
3. As `compliance_officer` A (same identity), attempt `POST /cards/{id}/compliance-hold/release` with themselves as approver → expect `403 DUAL_APPROVAL_REQUIRED`.
4. As `compliance_officer` B (distinct identity), approve the release → expect `200`, card returns to `ACTIVE`.
5. **Validates**: FR-009, FR-010, FR-013, FR-019.

## Story 4 — Replacement preserves limits and history

1. On an `ACTIVE` card with an existing `CardLimit` and settled transactions, `POST /cards/{id}/replace`.
2. Assert: old card → `REPLACED`, new card created with the same `dailyLimitMinor`/`monthlyLimitMinor`.
3. `GET /cards/{oldId}/transactions` → expect the historical transactions are still returned (Edge Case: history retained).
4. Attempt authorization against the old card's PAN token → expect decline (invalidated).
5. **Validates**: FR-011, FR-020.

## Story 5 — Closure is terminal

1. `POST /cards/{id}/close` on an `ACTIVE` card → expect `200`, `status: CLOSED`.
2. As `compliance_officer`, attempt `POST /cards/{id}/compliance-hold` on the closed card → expect `400 INVALID_STATE_TRANSITION`.
3. **Validates**: FR-012.

## Story 6 — Transaction visibility discloses staleness

1. Insert a transaction directly into the (simulated) settled-transaction pipeline without waiting for full replication.
2. `GET /cards/{id}/transactions` immediately → response includes `as_of` timestamp; if the new transaction isn't yet visible, the response is not treated as wrong, only as current-as-of that timestamp.
3. Re-query after 5s → transaction is present.
4. **Validates**: FR-008, FR-017, NFR-002.

## Story 7 — Permission boundaries hold

1. As `support_agent`, attempt `POST /cards/{id}/compliance-hold/release` → expect `403 PERMISSION_DENIED`.
2. As `support_agent`, attempt `GET /cards/{id}/audit-events` → expect `403 PERMISSION_DENIED`.
3. **Validates**: FR-019.

Every story above ends with an implicit assertion that matches Constitution Article II: no step that changes state completes without a corresponding `AuditEvent`, including the denied/blocked ones in Stories 3, 5, and 7.
