---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Phase 1 Data Model: Virtual Card Lifecycle

Derived from the Key Entities in `spec.md` and the decisions in `research.md`. Money fields are always integer minor units + ISO 4217 currency code (never float) — see Constitution Article VII (no unrequested complexity) and homework `agents.md` conventions for the same rule applied to Variant 1.

## Card

| Field | Type | Notes |
|---|---|---|
| `id` | ULID, `card_` prefix | Primary key |
| `accountId` | ULID (FK, external Account service) | Owning account; read-only dependency |
| `panToken` | opaque token | Never the raw PAN; resolved only through the reveal flow (FR-003) |
| `last4` | string(4) | Display value for all masked surfaces (FR-016) |
| `expiry` | `MM/YY` | |
| `status` | enum: `PENDING`, `ACTIVE`, `FROZEN`, `COMPLIANCE_HOLD`, `CLOSED`, `REPLACED`, `ISSUANCE_FAILED` | Single authoritative field — see `research.md` item 2 |
| `replacedByCardId` | ULID, nullable | Set only when `status = REPLACED`; points to the successor card (FR-011) |
| `createdAt` | timestamp, UTC | Server-generated only |
| `closedAt` | timestamp, nullable | Non-null iff `status = CLOSED` |

**Invariants**:
- `closedAt` is non-null if and only if `status == CLOSED`.
- `replacedByCardId` is non-null if and only if `status == REPLACED`.
- No row may ever transition `status` away from `CLOSED`, `REPLACED`, or `ISSUANCE_FAILED` (terminal states — Constitution Article, state machine below).

**State machine** (closed set — no transition outside this table is valid):

```
PENDING            → ACTIVE               (issuance confirmed)
ACTIVE              → FROZEN               (cardholder freeze)
FROZEN              → ACTIVE               (cardholder unfreeze, only if no active hold)
ACTIVE | FROZEN      → COMPLIANCE_HOLD      (compliance placement, FR-009)
COMPLIANCE_HOLD      → ACTIVE               (compliance release, dual control, FR-010)
ACTIVE|FROZEN|COMPLIANCE_HOLD → CLOSED       (cardholder or compliance closure, FR-012 — terminal)
ACTIVE|FROZEN|COMPLIANCE_HOLD → REPLACED     (cardholder replacement, FR-011 — terminal for this row)
PENDING             → ISSUANCE_FAILED       (fail-closed resolution, research.md item 6)
```

## CardLimit

| Field | Type | Notes |
|---|---|---|
| `cardId` | ULID (FK → Card) | One active row per card |
| `dailyLimitMinor` | int (minor units) | |
| `monthlyLimitMinor` | int (minor units) | Must be ≥ `dailyLimitMinor` (`INVALID_LIMIT_RANGE` otherwise) |
| `currency` | ISO 4217 | Matches the account's currency |
| `updatedAt` | timestamp, UTC | |
| `updatedBy` | actor reference | Cardholder only, per FR-006 |

**Invariant**: `dailyLimitMinor <= monthlyLimitMinor`. A limit change applies **prospectively only** (FR-007) — it is never evaluated against already-authorized, unsettled transactions.

## ComplianceHold

| Field | Type | Notes |
|---|---|---|
| `id` | ULID, `hold_` prefix | |
| `cardId` | ULID (FK → Card) | |
| `placedBy` | actor reference (`compliance_officer` or `ops_analyst`) | |
| `reason` | enum: `SUSPECTED_FRAUD`, `AML_REVIEW`, `DISPUTE_IN_PROGRESS`, `OTHER` | Never shown verbatim to the cardholder |
| `note` | free text | Internal only |
| `placedAt` | timestamp, UTC | |
| `releaseRequestedBy` | actor reference, nullable | First of the two required identities (FR-010) |
| `releaseApprovedBy` | actor reference, nullable | Second, distinct identity — must differ from `releaseRequestedBy` |
| `releasedAt` | timestamp, nullable | Non-null iff both release fields are set |

**Invariant**: `releaseApprovedBy != releaseRequestedBy` when both are present.

## CardStatusHistory

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | |
| `cardId` | ULID (FK → Card) | |
| `fromStatus` | enum (Card.status) | |
| `toStatus` | enum (Card.status) | |
| `transitionedAt` | timestamp, UTC | |
| `retainUntil` | timestamp | Regulatory retention marker — 7 years post-closure (FR-020) |

## AuditEvent

| Field | Type | Notes |
|---|---|---|
| `id` | ULID, `audit_` prefix | |
| `cardId` | ULID (FK → Card) | |
| `actorId` | actor reference | Never inferred from a global/thread-local — always explicit (per `agents.md` equivalent guidance) |
| `actorRole` | enum: `cardholder`, `support_agent`, `ops_analyst`, `compliance_officer` | |
| `action` | string | e.g. `FREEZE`, `UNFREEZE`, `SET_LIMIT`, `PLACE_HOLD`, `RELEASE_HOLD`, `REPLACE`, `CLOSE`, `ISSUE` |
| `reason` | string, nullable | Populated for hold placement/release |
| `beforeState` | JSON snapshot (non-sensitive fields only) | Never includes PAN/CVV/full account number |
| `afterState` | JSON snapshot (non-sensitive fields only) | Same restriction |
| `outcome` | enum: `SUCCESS`, `DENIED`, `BLOCKED` | Written even when the action did not change state (FR-013) |
| `createdAt` | timestamp, UTC | Server-generated only |

**Invariant**: no field on this entity may ever contain a full PAN, CVV, or full account number — enforced by Constitution Article I and Article II jointly.
