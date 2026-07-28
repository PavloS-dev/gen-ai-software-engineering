---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Phase 1 Contracts: Cards API

Derived from `spec.md` functional requirements and `data-model.md`. Every mutating contract shares two preconditions, checked in this order, before its own logic runs:

1. **Idempotency guard** (Constitution Article V): `Idempotency-Key` header required; a replay of `(endpoint, key, sha256(body))` within 24h returns the original response. Same key + different body → `409 IDEMPOTENCY_KEY_CONFLICT`.
2. **Compliance-hold guard** (Constitution Article IV): if the target card is `COMPLIANCE_HOLD`, the request is rejected with `403 COMPLIANCE_HOLD_ACTIVE` before any other rule below is evaluated — except the guard's own placement/release endpoints (E1/E2 below).

All error responses share the envelope `{ "error_code": string, "message": string, "request_id": string }`; `message` never contains PAN/CVV/full account number (Constitution Article I).

## Issuance

### `POST /cards` — FR-001, FR-002, FR-003

- **Request**: `{ accountId, idempotencyKey }`
- **Response 201**: `{ cardId, last4, expiry, status: "ACTIVE", revealToken }`
- **Errors**: `403 ACCOUNT_NOT_VERIFIED` (account not KYC-verified/active) · `409 CARD_LIMIT_REACHED` (FR-002 cap) · `502 ISSUANCE_FAILED` (processor/fail-closed path, `research.md` item 6)
- **Eligibility check order** (first failure wins — no aggregated multi-error response): account active → KYC verified → active-card count under cap.

### `GET /cards/{id}/reveal?token=…` — FR-003

- **Response 200**: `{ pan, cvv }`, single use, 5-minute window.
- **Errors**: `410 REVEAL_TOKEN_EXPIRED` for both an expired and an already-used token (must not distinguish the two, to avoid leaking token state).

## Freeze / Unfreeze

### `POST /cards/{id}/freeze` — FR-004

- **Response 200**: idempotent no-op if already `FROZEN` (still emits an `AuditEvent`, `outcome: SUCCESS`).

### `POST /cards/{id}/unfreeze` — FR-005

- **Errors**: `403 COMPLIANCE_HOLD_ACTIVE` via the shared guard above — no separate check needed here.

## Spend limits

### `PUT /cards/{id}/limits` — FR-006, FR-007

- **Request**: `{ dailyLimitMinor, monthlyLimitMinor, currency }`
- **Errors**: `422 INVALID_LIMIT_RANGE` (`dailyLimitMinor > monthlyLimitMinor`)
- **Behavior**: applies prospectively only (FR-007); does not touch already-pending authorizations.
- **Rate limit**: > 5 changes/card/rolling hour → request still succeeds, but emits a `FraudSignal` audit event (FR-018).

### Authorization-time check (internal hook, not externally callable — documented for completeness)

Ordered evaluation: (1) compliance-hold guard → (2) card status must be `ACTIVE` → (3) remaining daily/monthly limit → (4) approve/decline. Steps 1–2 short-circuit before reaching 3 (NFR-003 latency budget applies to this whole chain).

## Transactions

### `GET /cards/{id}/transactions` — FR-008, FR-017

- **Query params**: `from`, `to`, `status`, `cursor`, `limit` (max 100, default 25).
- **Response 200**: `{ items: [...], nextCursor, as_of }` — `as_of` discloses data currency per FR-017/NFR-002.

## Compliance hold

### `POST /cards/{id}/compliance-hold` — FR-009 (role: `ops_analyst` or `compliance_officer`)

- **Request**: `{ reason: enum, note }`
- **Behavior**: bypasses the compliance-hold guard above by design (this is the endpoint that sets it); still checked for role.

### `POST /cards/{id}/compliance-hold/release` — FR-010 (role: `compliance_officer`, dual control)

- **Request**: `{ approverId }` (must differ from the original requester's actor id)
- **Errors**: `403 DUAL_APPROVAL_REQUIRED` (single approver attempt) · `403 PERMISSION_DENIED` (wrong role, FR-019)

### `GET /cards/{id}/audit-events` — FR-013 (role: `ops_analyst`+)

- **Errors**: `403 PERMISSION_DENIED` for `support_agent` and `cardholder`.

## Replacement & closure

### `POST /cards/{id}/replace` — FR-011

- **Behavior**: old card → `REPLACED` (terminal); new card created with limits copied from `CardLimit`; PAN-token invalidation on the old card and activation of the new card happen atomically — no window where both or neither authorize.
- **Errors**: `400 INVALID_STATE_TRANSITION` if the source card is already `CLOSED` or `REPLACED`.

### `POST /cards/{id}/close` — FR-012

- **Behavior**: terminal; no role, including compliance, can reverse it.

### `GET /cards/{id}/transactions` on a `REPLACED`/`CLOSED` card — FR-020

- **Behavior**: still returns historical transactions; closure/replacement never deletes history.
