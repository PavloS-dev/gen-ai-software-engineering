---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Feature Specification: Virtual Card Lifecycle

**Feature Branch**: `001-virtual-card-lifecycle`
**Created**: 2026-07-28
**Status**: Draft — clarified, ready for planning
**Input**: "As a cardholder of a regulated fintech account, I want to request a virtual debit card, freeze/unfreeze it, set spend limits, view my transactions, and replace or close it — while internal ops/compliance can place a hold that overrides my own actions and everything is auditable."

## Execution Flow (main)

1. Parse the user description above → identified: actors (cardholder, ops/compliance), the resource lifecycle (card), and an override authority (compliance hold).
2. Extract key concepts → issuance, freeze/unfreeze, spend limits, transaction visibility, hold precedence, replacement, closure, audit trail.
3. Ambiguities were resolved during clarification (see Clarifications below) rather than left as `[NEEDS CLARIFICATION]` markers, since this feature has a known regulatory shape (card lifecycle management is a well-precedented domain).
4. User scenarios defined below are independently testable.
5. Functional requirements are testable and implementation-agnostic (no endpoints, schemas, or frameworks named here — those belong in `plan.md`, `data-model.md`, and `contracts/`).
6. Review checklist run — see bottom of this document.

## Clarifications

**Session 2026-07-28**:

- Q: Should a compliance hold be a separate boolean alongside card status, or a status value itself? → A: a first-class status value (`COMPLIANCE_HOLD`) in the same enum as `ACTIVE`/`FROZEN`, so a card has exactly one authoritative state at any time — no combined/ambiguous states.
- Q: Does releasing a compliance hold require more than one approver? → A: yes, two distinct compliance identities (requester ≠ approver) — single-approver release is out of scope for this feature.
- Q: Is the transaction list required to be perfectly real-time? → A: no — up to 5 seconds of eventual consistency is acceptable and must be disclosed to the caller; card **status** (frozen/active/hold), by contrast, must always read back immediately and correctly.
- Q: What happens to card history when a card is replaced or closed? → A: history is retained and remains queryable against the original card's identifier; replacement links old → new but never deletes the old record.

---

## User Scenarios & Testing *(mandatory)*

### Primary User Story

A cardholder with a verified, active account requests a virtual card for everyday spending. They can freeze it instantly if they misplace their phone, set a monthly budget limit, and review their transactions at any time. If ops/compliance suspects fraud or an AML concern, they can place a hold that the cardholder cannot override — and every one of these actions, successful or not, is recorded for audit.

### Acceptance Scenarios

1. **Given** a cardholder with `kycStatus = VERIFIED` and `isActive = true`, **When** they request a new card, **Then** they receive card details (masked, plus a one-time full reveal) and the card is usable for authorization.
2. **Given** a cardholder with an `ACTIVE` card, **When** they freeze it, **Then** the card immediately shows `FROZEN` and any subsequent authorization attempt is declined.
3. **Given** a `FROZEN` card, **When** the cardholder unfreezes it, **Then** the card returns to `ACTIVE` and authorizations resume.
4. **Given** an `ACTIVE` card, **When** the cardholder sets a daily and monthly spend limit, **Then** future authorization attempts are evaluated against those limits, and limit changes never retroactively decline an already-pending authorization.
5. **Given** a card with settled transactions, **When** the cardholder requests their transaction history with a date filter, **Then** they receive a paginated, accurate list, with any replication lag disclosed rather than hidden.
6. **Given** any card, **When** a compliance officer places a hold, **Then** the card immediately becomes non-actionable by the cardholder (freeze/unfreeze/limit-change attempts are all blocked) regardless of the cardholder's own status changes.
7. **Given** a card under a compliance hold, **When** a single compliance officer attempts to release it, **Then** the release is rejected until a second, distinct compliance officer approves it.
8. **Given** a lost or stolen card, **When** the cardholder requests replacement, **Then** the old card stops working, a new card is issued with the same spend limits, and the old card's transaction history remains accessible.
9. **Given** a closed card, **When** anyone (including compliance) attempts any further state change on it, **Then** the request is rejected — closure is terminal.
10. **Given** any of the actions above, **When** it succeeds, is denied, or is blocked, **Then** an audit record is created that a compliance reviewer can later retrieve.

### Edge Cases

- What happens when a cardholder freezes an already-`FROZEN` card? → Treated as a successful no-op, not an error; still audited, so the attempt is provably recorded.
- What happens when a cardholder tries to unfreeze a card that is under compliance hold? → Rejected; the block itself is audited as a potential bypass signal for compliance to review.
- What happens when a freeze and an in-flight authorization race each other? → The authorization service must consult current card status at decision time; a freeze that lands first always wins over a not-yet-settled authorization.
- What happens when card issuance is requested for an account whose KYC is still pending? → Rejected before any card record is created, with a specific denial reason distinguishing it from other issuance failures.
- What happens when a new, lower spend limit is set while authorizations are already outstanding (pending, unsettled)? → The new limit applies prospectively only; it does not retroactively cancel or decline transactions that were already authorized under the prior limit.
- What happens on a duplicate issuance request (e.g., a retried client call)? → The original card is returned unchanged; a second card/PAN must never be generated from a retried request.
- What happens if an external issuing processor confirms card creation but the local system fails to persist that confirmation? → The card is left in a distinct "issuance failed / needs reconciliation" state rather than being marked active on unconfirmed data; a reconciliation process later resolves it against the processor's record.
- What happens when transaction data has replication lag? → The response must disclose how current the data is rather than presenting a possibly-stale view as authoritative.
- What happens under rapid, repeated freeze/unfreeze toggling or repeated limit increases? → Legitimate use up to a generous threshold is unaffected; beyond it, the action is rate-limited and/or flagged for fraud review, but the cardholder is never silently locked out without an explanation.
- What happens when someone without the compliance role attempts to release a hold? → Rejected on role grounds, and the attempt itself is audited as a permission-boundary event.
- What happens to a brand-new account with zero cards? → Listing returns an empty result, never an error.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow a cardholder to request a new virtual card only when their account is active and KYC-verified.
- **FR-002**: System MUST enforce a maximum number of active cards per account (assumed default: 5) and reject issuance beyond that limit with a distinguishable reason.
- **FR-003**: System MUST return full card details (PAN + CVV) to the requesting cardholder exactly once, via a time-boxed reveal mechanism, and never again after the window closes or after first use.
- **FR-004**: System MUST allow a cardholder to freeze their own card, and freezing MUST take effect for authorization decisions immediately (no propagation delay).
- **FR-005**: System MUST allow a cardholder to unfreeze their own card, UNLESS the card is under a compliance hold, in which case the request MUST be rejected.
- **FR-006**: System MUST allow a cardholder to set and update a daily and a monthly spend limit per card.
- **FR-007**: System MUST enforce the current spend limit at authorization time, not only display it — limit changes apply prospectively and never retroactively affect already-authorized, unsettled transactions.
- **FR-008**: System MUST allow a cardholder to list and filter their card's transaction history by date range and status, with pagination, without ever omitting or misstating a settled transaction.
- **FR-009**: System MUST allow an authorized compliance actor to place a hold on any card, which overrides all cardholder-initiated freeze/unfreeze/limit-change actions on that card until released.
- **FR-010**: System MUST require two distinct compliance identities (a requester and a separate approver) to release a compliance hold.
- **FR-011**: System MUST allow a cardholder to request replacement of a card (lost/stolen/damaged); the prior card MUST stop authorizing immediately, a new card MUST be issued carrying forward the prior spend limits, and prior transaction history MUST remain retrievable.
- **FR-012**: System MUST allow a cardholder to permanently close a card; closure MUST be terminal — no further state changes (including by compliance) are permitted on a closed card.
- **FR-013**: System MUST record an audit event for every state-changing action — successful, denied, or blocked — capturing actor, role, reason where applicable, before/after state, and timestamp.
- **FR-014**: System MUST default to denying or no-op-ing any action affected by ambiguity, timeout, or partial failure — an error condition MUST NOT resolve into an implicit approval or active state.
- **FR-015**: System MUST treat a retried request (same idempotency key, same payload) as a single logical operation, returning the original result rather than creating a duplicate card, hold, or limit change.
- **FR-016**: System MUST mask card numbers to the last 4 digits by default across every surface, revealing the full number only through the mechanism in FR-003.
- **FR-017**: System MUST disclose, on every transaction-history response, how current the returned data is, so a caller can distinguish "no transactions" from "data may be briefly stale."
- **FR-018**: System MUST apply a rate limit to freeze/unfreeze toggling and to spend-limit changes, flagging (not necessarily blocking) unusually rapid patterns for fraud review.
- **FR-019**: System MUST restrict compliance-hold placement and release to compliance-authorized roles; a caller without that role MUST be rejected, and the attempt MUST be audited.
- **FR-020**: System MUST retain a closed or replaced card's full history and audit trail, queryable by its original identifier, for a defined regulatory retention period (assumed: 7 years post-closure).

### Non-Functional Requirements (assumed targets — see `research.md` for rationale)

- **NFR-001**: Freeze/unfreeze status changes MUST be readable back correctly and immediately after the write (strong consistency) — this property must never be relaxed for performance.
- **NFR-002**: Transaction-history reads MAY lag writes by up to ~5 seconds, provided that lag is disclosed per FR-017.
- **NFR-003**: Card issuance MUST complete, end-to-end, within a few seconds under normal operation; freeze/unfreeze MUST complete under one second.
- **NFR-004**: The feature MUST support a nightly reconciliation process capable of covering the full active card population within a single maintenance window.

### Key Entities

- **Card** — a single virtual card belonging to one account, with exactly one authoritative status at any time.
- **CardLimit** — the current daily/monthly spend limit configuration for a card.
- **ComplianceHold** — an override record placed on a card by compliance, with its own placement/release audit trail.
- **CardStatusHistory** — the ordered record of every status transition a card has gone through.
- **AuditEvent** — an immutable record of any state-changing attempt against a card, regardless of outcome.

*(Field-level shapes for these entities belong in `data-model.md`, produced during planning — not in this document.)*

---

## Review & Acceptance Checklist

- [x] No implementation details (languages, frameworks, endpoints, schemas) appear in this document.
- [x] Every functional requirement is testable and unambiguous.
- [x] Scope is bounded (see "Out of scope" below); no speculative future features are implied.
- [x] All mandatory sections are completed.
- [x] Edge cases are enumerated with resolved expected behavior, not left open.
- [x] Success criteria (acceptance scenarios) are independent of any particular technology choice.

### Out of scope

Physical card issuance/shipping, KYC/onboarding itself (assumed already complete), dispute intake/chargebacks, card-present POS terminal integration beyond a stub authorization check, and any actual code/API/UI implementation (this homework produces specification artifacts only).
