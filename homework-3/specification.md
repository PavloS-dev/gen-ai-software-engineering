---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:17:31Z
last-modified: 2026-07-28T19:17:31Z
---

# Virtual Card Lifecycle — Specification

> Ingest the information from this file, implement the Low-Level Tasks, and generate the code that will satisfy the High and Mid-Level Objectives.

## 0. Domain & Stakeholders

**Feature**: Virtual card lifecycle management for a regulated neobank/fintech product — issuance, freeze/unfreeze, spend-limit management, transaction viewing, replacement, and closure of virtual (card-not-present) debit cards linked to an already-KYC'd deposit account.

**Stakeholders**:

| Stakeholder | Role in this spec |
|---|---|
| **Cardholder** (end-user) | Requests cards, freezes/unfreezes their own card, sets limits, views their transactions, requests replacement/closure |
| **Compliance/Ops Analyst** | Places and releases compliance holds, investigates flagged cards, pulls audit trails |
| **Fraud Analyst** | Consumes fraud signals from limit-change velocity and hold events (read-only in this scope) |
| **Support Agent** | Views (masked) card state and transaction history to assist cardholders; cannot change limits or release compliance holds |

**Out of scope**: physical card issuance/shipping, KYC/onboarding (assumed already complete before a card can be requested), dispute intake/chargebacks, card-present POS terminal integration beyond a stub authorization hook, actual code/API implementation.

**Scope boundary in one sentence**: This spec covers the full state machine and control surface of a single virtual card from request through closure, and the guardrails (audit, limits, holds) a regulated environment requires around it — nothing about how funds are onboarded or disputed.

---

## 1. High-Level Objective

Enable a KYC-verified cardholder to self-serve the entire lifecycle of a virtual debit card — issuance, freeze/unfreeze, spend-limit configuration, transaction visibility, replacement, and closure — while giving compliance/ops an override authority (compliance hold) that always wins over the cardholder, with every state-changing action producing an immutable, reviewable audit record.

---

## 2. Mid-Level Objectives

Each objective below is **observable**: a reviewer can check it happened by looking at system state, not by reading intent.

1. **MO-1 — Issuance**: A cardholder with an active, KYC-verified account can request a new virtual card and receive masked card details plus a one-time PAN/CVV reveal, without exceeding their card-count limit.
2. **MO-2 — Freeze/Unfreeze**: A cardholder can toggle their own card between `ACTIVE` and `FROZEN`, and a `FROZEN` card immediately blocks new authorizations (subsequent authorization attempts are declined, not queued).
3. **MO-3 — Spend limits**: A cardholder can set/update a daily and monthly spend limit per card, and the limit is enforced at authorization time — not just displayed in the UI.
4. **MO-4 — Transaction visibility**: A cardholder can list and filter their card's transaction history (date range, status) with pagination, and the response never silently omits or misrepresents a settled transaction.
5. **MO-5 — Compliance hold precedence**: Compliance/Ops can place a hold on any card that overrides all cardholder-initiated state changes; only compliance (with dual approval) can release it.
6. **MO-6 — Replacement & closure**: A cardholder can replace a lost/stolen/damaged card (old card deactivated, new card issued, history linked) or close a card permanently (terminal state, irreversible).
7. **MO-7 — Auditability**: Every state-changing action — successful, denied, or blocked — produces an append-only audit event with actor, reason, before/after state, and timestamp.
8. **MO-8 — Fail-safe defaults**: Any ambiguous, partial-failure, or missing-data condition in the authorization or state-transition path resolves to **deny/no-op**, never to an implicit allow.

---

## 3. Non-Functional & Policy Requirements

### 3.1 Security & data handling

- **PAN/CVV**: full PAN and CVV are never logged, never appear in error payloads, and are never stored in plaintext. PAN is tokenized at rest; CVV is generated for one-time reveal only and is not persisted after the reveal window closes.
- **Masking default**: every API response, UI surface, support tool, and log line shows only the last 4 digits of the PAN (`•••• 4242`) unless the caller is inside the one-time reveal flow (MO-1, see §5 Task A4).
- **Encryption**: card data encrypted at rest (field-level for PAN token) and in transit (TLS 1.2+ everywhere).
- **Least privilege**: role-based access — `cardholder` (own cards only), `support_agent` (read-only, masked), `ops_analyst` (holds, audit read), `compliance_officer` (hold release, dual-approval). No role has raw-PAN read access via the card-lifecycle API.

### 3.2 Privacy & retention

- Data minimization: only fields required for issuance/authorization/audit are stored on the `Card` record.
- Retention: closed cards and their audit trail are retained for **7 years** post-closure (regulatory record-keeping), then purged per the data-retention job (out of scope to implement here, but the field `retain_until` must exist on `card_status_history`).

### 3.3 Audit & logging

- Every mutating action (issue, freeze, unfreeze, limit change, hold, release, replace, close) — whether it **succeeds, is denied, or is blocked by a hold** — writes one immutable `AuditEvent` (see §5 Task G1).
- Audit events never contain PAN, CVV, or full account number; they reference the card by its internal ID plus masked PAN.

### 3.4 Reliability

- All mutating endpoints are **idempotent** via a required `Idempotency-Key` header; duplicate requests (same key + same request body hash) within 24h return the original result rather than re-executing.
- Outbound calls to the card-issuing processor use **at-least-once delivery with retry + dead-letter queue**; the local system never marks a card `ACTIVE` on an unconfirmed processor response (see MO-8 / Task H2).

### 3.5 Performance (assumed targets — see rationale below and README §Rationale)

| Operation | Target | Why this number |
|---|---|---|
| Freeze / unfreeze (local state change, excludes processor ack) | p95 < 300 ms | Cardholder expects near-instant feedback for a "stop the bleeding" fraud action; this is the single most latency-sensitive action in the feature |
| Card issuance (request → masked details returned) | p95 < 2 s | Involves a synchronous call to the issuing processor; 2s is a reasonable UX ceiling for a one-time setup action |
| Authorization-time limit check (hypothetical real-time hook) | p99 < 150 ms | Sits in the card-network authorization path, which has hard timeout budgets (typically ~500ms end-to-end across all parties) |
| Transaction list (≤90 days, ≤10k txns, paginated) | p95 < 500 ms | Read-heavy, non-blocking path; generous enough to include a DB round trip with filters |
| Read-after-write consistency for card **status** (freeze/unfreeze/hold) | immediate (strongly consistent read) | A cardholder who just froze a card must never see it read back as `ACTIVE` — this is a fraud-safety property, not a UX nicety |
| Read-after-write consistency for **transaction list** | ≤ 5 s eventual | Transactions arrive from the processor asynchronously; a short eventual-consistency window here is acceptable and disclosed via `as_of` (see Edge Case E-08) |
| Pagination | cursor-based, max page size 100, default 25 | Bounds worst-case query cost and payload size |
| Rate limit: freeze/unfreeze toggles | 20 per card per rolling hour | Prevents abuse and processor webhook storms; see Edge Case E-09 |
| Rate limit: limit changes | 5 per card per rolling hour, then soft-flag for fraud review | Rapid limit inflation is a known account-takeover pattern |
| Nightly reconciliation job throughput | 100k cards processed within a 2-hour maintenance window | Must complete before daily settlement cutover |

All numbers above are **assumed targets**, chosen to be realistic for a consumer fintech card-management surface and explained further in `README.md`.

---

## 4. Implementation Notes (guardrails for builders/agents)

1. **Money**: always represented as **integer minor units** (cents) + ISO 4217 currency code. Never use `float` for any monetary field. Limit values follow the same rule.
2. **IDs**: ULIDs, prefixed by type — `card_…`, `hold_…`, `audit_…`, `txn_…` (transactions are read-only references into the existing settled-transaction store, not owned by this feature).
3. **State machine** (canonical — no transition outside this table is valid):

   ```
   PENDING → ACTIVE → FROZEN → ACTIVE            (cardholder-driven, reversible)
   ACTIVE|FROZEN → COMPLIANCE_HOLD                (ops/compliance only)
   COMPLIANCE_HOLD → ACTIVE                       (compliance only, dual approval)
   ACTIVE|FROZEN|COMPLIANCE_HOLD → CLOSED         (terminal, irreversible)
   ACTIVE|FROZEN|COMPLIANCE_HOLD → REPLACED       (terminal for the old card; spawns a new card)
   PENDING → ISSUANCE_FAILED                      (compensating state, see Task H1 / Edge Case E-07)
   ```

   `CLOSED`, `REPLACED`, and `ISSUANCE_FAILED` are terminal — no outbound transitions.
4. **Idempotency**: every mutating endpoint requires `Idempotency-Key`; server dedupes on `(endpoint, key, sha256(body))` for 24h. A key reused with a **different** body is a `409 IDEMPOTENCY_KEY_CONFLICT`.
5. **Error semantics**: all errors return `{ "error_code": string, "message": string, "request_id": string }`. `error_code` is a stable machine-readable enum (e.g. `CARD_FROZEN`, `LIMIT_EXCEEDED`, `COMPLIANCE_HOLD_ACTIVE`, `PERMISSION_DENIED`). Never interpolate PAN/CVV into `message`.
6. **Compliance-hold precedence**: authorization and every cardholder-initiated mutation must check hold status **first**, before any other business rule; a hold short-circuits with `COMPLIANCE_HOLD_ACTIVE` regardless of what the cardholder requested.
7. **Timestamps**: UTC, ISO 8601, generated server-side only (never trust a client-supplied timestamp for audit ordering).
8. **Feature flags**: new limit types (e.g., per-merchant-category limits) ship behind a flag; the base daily/monthly limit is not flagged.
9. **No silent fallback**: if the issuing processor is unreachable during issuance, the request fails closed (`ISSUANCE_FAILED`) — it does not fall back to issuing a card without processor confirmation.

---

## 5. Context

### 5.1 Beginning context (hypothetical, treated as already existing)

- **Account service**: `accountId`, `kycStatus` (`VERIFIED`/`PENDING`/`REJECTED`), `currency`, `isActive` — read-only dependency for this feature.
- **AuthN/AuthZ**: JWT-based auth with roles `cardholder`, `support_agent`, `ops_analyst`, `compliance_officer`.
- **Settled-transaction store**: an existing pipeline that ingests card-network transactions and exposes them by card reference (this feature reads from it; does not own it).
- **Audit-log service**: existing append-only internal API (`POST /audit-events`), already used by other features.
- **Notification service**: existing push/email dispatch, template-based.
- **No card domain yet**: no `Card`, `CardLimit`, or `CardStatusHistory` tables/models exist before this work begins.

### 5.2 Ending context (artifacts this spec produces / implies)

- Data model: `Card`, `CardLimit`, `CardStatusHistory`, `ComplianceHold` (all as documented shapes, not implemented code).
- API surface: documented endpoints for issuance, freeze/unfreeze, limits, transactions, holds, replace/close (contracts only — see §6).
- Audit event catalog: one entry per mutating action (§5, Task G1).
- `agents.md`, editor/AI rules, and this `specification.md` — the deliverables of this homework.
- No running service, no database, no UI is created — this is a specification package only.

---

## 6. Low-Level Tasks

Each task ties back to a Mid-Level Objective (`MO-#`) and ends with acceptance criteria (Definition of Done, "DoD").

### Group A — Issuance (MO-1)

**A1. Define `Card` data model & status enum**
- What: Fields — `id`, `accountId`, `panToken`, `last4`, `expiry`, `status` (enum per §4.3), `createdAt`, `closedAt?`.
- DoD: every field has a type, nullability, and an owning invariant (e.g., `closedAt` is non-null iff `status == CLOSED`) documented.

**A2. Define `POST /cards` issuance contract**
- What: Request (`accountId`, `idempotencyKey`), response (`cardId`, `last4`, `expiry`, `status`, `revealToken`).
- DoD: contract lists every error code (`ACCOUNT_NOT_VERIFIED`, `CARD_LIMIT_REACHED`, `ISSUANCE_FAILED`) and the HTTP status for each.

**A3. Define eligibility checks**
- What: account `isActive == true`, `kycStatus == VERIFIED`, active-card count < configured max (assumed default: 5 per account).
- DoD: checks are listed in evaluation order; first failing check determines the error code returned (no aggregation of multiple failures into one ambiguous message).

**A4. Define one-time PAN/CVV reveal flow**
- What: `revealToken` from A2 is single-use, expires in 5 minutes, and `GET /cards/{id}/reveal?token=…` returns full PAN+CVV exactly once.
- DoD: spec states what happens on token replay (must be `410 REVEAL_TOKEN_EXPIRED`, must **not** leak whether the token ever existed vs. already used).

### Group B — Freeze / Unfreeze (MO-2)

**B1. Define `POST /cards/{id}/freeze`**
- DoD: idempotent (freezing an already-frozen card is a `200` no-op, not an error — see Edge Case E-01); writes an audit event even on no-op.

**B2. Define `POST /cards/{id}/unfreeze`**
- DoD: explicitly blocked (`403 COMPLIANCE_HOLD_ACTIVE`) when a compliance hold exists, regardless of who calls it.

**B3. Define compliance-hold precedence check as a shared pre-condition**
- What: a single reusable rule description, referenced (not re-derived) by B1, B2, C2, F1, F2.
- DoD: rule is stated once and cross-referenced by task ID from every task that depends on it.

### Group C — Spend limits (MO-3)

**C1. Define `CardLimit` data model**
- What: `cardId`, `dailyLimitMinor`, `monthlyLimitMinor`, `currency`, `updatedAt`, `updatedBy`.
- DoD: model enforces `dailyLimitMinor <= monthlyLimitMinor` as a validation rule, documented with the error code (`INVALID_LIMIT_RANGE`) it produces when violated.

**C2. Define `PUT /cards/{id}/limits`**
- DoD: contract states the limit applies **prospectively only** (does not retroactively decline already-authorized-but-unsettled transactions — see Edge Case E-05).

**C3. Define authorization-time enforcement pseudo-flow**
- What: sequence — (1) check hold, (2) check card status is `ACTIVE`, (3) check remaining daily/monthly limit, (4) approve/decline.
- DoD: pseudo-flow is expressed as an ordered list with the exact decline reason surfaced at each step; states that steps 1–2 short-circuit before reaching 3.

**C4. Define limit-change velocity / anti-abuse rule**
- What: > 5 limit changes per card per rolling hour → request still succeeds, but a `FraudSignal` audit event is emitted for the fraud analyst queue.
- DoD: rule specifies the threshold, the window, and that it never blocks the cardholder (soft-flag only, per MO-3's "not just displayed" intent still favoring UX over false positives — final block authority stays with compliance via a hold).

### Group D — Transaction visibility (MO-4)

**D1. Define `GET /cards/{id}/transactions`**
- What: query params `from`, `to`, `status`, `cursor`, `limit` (max 100, default 25).
- DoD: contract documents the `as_of` field in the response envelope (see §3.5 eventual-consistency target) so callers can distinguish "no transactions yet" from "data may be up to 5s stale."

**D2. Define stale-data / read-after-write behavior**
- What: see Edge Case E-08.
- DoD: spec states the UI/API must never show a **wrong** balance/status, only a **possibly-delayed** one, and must label it as such.

### Group E — Compliance hold (MO-5)

**E1. Define `POST /cards/{id}/compliance-hold`** (role: `ops_analyst` or `compliance_officer`)
- DoD: requires a `reason` enum (`SUSPECTED_FRAUD`, `AML_REVIEW`, `DISPUTE_IN_PROGRESS`, `OTHER`) + free-text note; both are stored on the audit event, never shown to the cardholder verbatim (cardholder sees a generic "your card is under review" notice only).

**E2. Define `POST /cards/{id}/compliance-hold/release`** (dual approval)
- DoD: spec requires two distinct `compliance_officer` identities (requester ≠ approver) before the hold clears; a single-approver attempt returns `403 DUAL_APPROVAL_REQUIRED`.

**E3. Define cardholder notification on hold placement**
- What: templated notification via the existing notification service, no sensitive reason detail.
- DoD: template ID and the exact non-sensitive copy are specified; notification dispatch failure does not roll back the hold (hold takes effect regardless of notification delivery).

### Group F — Replacement & closure (MO-6)

**F1. Define `POST /cards/{id}/replace`**
- What: old card → `REPLACED` (terminal), new `Card` created with fresh PAN token, `CardLimit` copied from old card, `CardStatusHistory` cross-references both card IDs.
- DoD: spec states the old card's PAN token is invalidated for authorization **atomically** with the new card becoming active — no window where both or neither are valid.

**F2. Define `POST /cards/{id}/close`**
- DoD: terminal, irreversible; spec explicitly forbids any transition out of `CLOSED` (not even by compliance).

**F3. Define history linkage for replaced cards**
- DoD: `GET /cards/{id}/transactions` on a `REPLACED` card's ID still returns its historical transactions (closure/replacement never deletes history).

### Group G — Audit (MO-7)

**G1. Define `AuditEvent` schema**
- What: `id`, `cardId`, `actorId`, `actorRole`, `action`, `reason?`, `beforeState`, `afterState`, `outcome` (`SUCCESS`/`DENIED`/`BLOCKED`), `createdAt`.
- DoD: schema explicitly excludes PAN/CVV/full-account-number fields; includes masked `last4` only.

**G2. Define audit-query API for ops/compliance**
- What: `GET /cards/{id}/audit-events`, `ops_analyst`+ only.
- DoD: contract states support agents get `403` on this endpoint (read-only masked card view is a separate, narrower endpoint not covered here).

### Group H — Reliability & fail-safe defaults (MO-8, §3.4)

**H1. Define idempotency-key handling as a shared middleware contract**
- DoD: dedupe window (24h), conflict behavior (`409 IDEMPOTENCY_KEY_CONFLICT` on same key + different body hash) stated once and referenced by every mutating task above.

**H2. Define default-deny / fail-closed behavior for issuance and authorization**
- What: any exception, timeout, or missing dependency response during issuance or authorization resolves to `ISSUANCE_FAILED` / `DECLINED`, never `ACTIVE` / `APPROVED`.
- DoD: spec lists the three failure classes (processor timeout, DB write failure post-processor-success, ambiguous/partial response) and the resolved state for each, matching Edge Case E-07.

**H3. Define processor webhook retry/DLQ contract**
- What: at-least-once delivery, exponential backoff, max 8 retries over 24h, then DLQ + ops alert.
- DoD: spec states webhook handlers must be idempotent on their end too (processor may redeliver), tying back to H1's dedupe pattern.

---

## 7. Edge Cases & Failure Modes

| ID | Scenario | Expected behavior | Audit/compliance implication |
|---|---|---|---|
| E-01 | Freeze request on an already-`FROZEN` card | `200` no-op, state unchanged | Audit event still written (`outcome: SUCCESS`, no state delta) — proves the action was received, not silently dropped |
| E-02 | Cardholder attempts `unfreeze` on a `COMPLIANCE_HOLD` card | `403 COMPLIANCE_HOLD_ACTIVE` | Audit event with `outcome: BLOCKED`, visible to compliance as an attempted-bypass signal |
| E-03 | Concurrent freeze + in-flight authorization race | Authorization service reads current status at decision time; if `FROZEN` wins the race, decline. Freeze always takes priority over an in-flight, not-yet-settled authorization | Both the freeze and the decline are independently audited with their own timestamps for reconciliation |
| E-04 | Card issuance requested while `kycStatus == PENDING` | `403 ACCOUNT_NOT_VERIFIED`, no card record created | Audit event on the account, not a card (no card ID exists yet) |
| E-05 | New limit set below currently-outstanding **pending** (unsettled) authorizations | Request succeeds; new limit applies **prospectively only**; already-pending authorizations are not retroactively declined | Audit event notes the prior outstanding total at time of change, for compliance traceability |
| E-06 | Duplicate issuance request (same `Idempotency-Key`) | Returns the original card's response unchanged; no second PAN generated | No new audit event; original event stands |
| E-07 | Processor confirms issuance, but local DB write fails before card reaches `ACTIVE` | Card is left in `ISSUANCE_FAILED` (never silently promoted to `ACTIVE`); reconciliation job later reconciles against processor truth and either completes or flags for manual review | Reconciliation outcome is itself an audited event |
| E-08 | Transaction list requested during processor replication lag | Response includes `as_of` timestamp; data is disclosed as possibly up to 5s stale, never presented as authoritative-and-current | N/A (read path, no state change) |
| E-09 | Rapid repeated freeze/unfreeze toggling (> rate limit) | `429 RATE_LIMITED` after the 20/hour threshold (§3.5); does not block the *first* 20 legitimate toggles | Rate-limit breaches themselves generate a `FraudSignal` audit event |
| E-10 | PAN/CVV reveal requested after the 5-minute window | `410 REVEAL_TOKEN_EXPIRED`; cardholder must re-initiate issuance-adjacent reveal flow (not full re-issuance) | Reveal attempts (success or expired) are always audited, since they touch sensitive data |
| E-11 | New account, zero cards | `GET /cards` (list) returns `200` with an empty array, never a `404` | N/A |
| E-12 | Support agent attempts `compliance-hold/release` | `403 PERMISSION_DENIED` (role mismatch — only `compliance_officer`, and only in pairs per E2) | Audited as a permission-boundary attempt |
| E-13 | Limit-check read during an authorization uses a stale cache instead of the authoritative store | Not permitted by design — the authorization-time limit check (Task C3) **must** read the strongly-consistent primary store, never a cache, precisely to prevent this class of bug | If ever detected in reconciliation, treated as a P1 incident, not a normal edge case |
| E-14 | Replacement requested on a card that is already `CLOSED` | `400 INVALID_STATE_TRANSITION` — closure is terminal, no card can be replaced after closure | Audited as a rejected request |

---

## 8. Verification

### 8.1 Review checkpoints

1. **Spec review** — engineering + compliance jointly sign off on this document before any implementation task begins.
2. **Threat-model review** — specifically walks the state machine (§4.3) and confirms no transition bypasses the compliance-hold precedence rule (Task B3).
3. **PCI-scope review** — confirms the tokenization boundary (§3.1) keeps raw PAN/CVV handling outside the systems this spec describes, or explicitly scopes them in with the additional controls that would require.
4. **Pre-go-live manual compliance review** — a human compliance sign-off gate, independent of automated tests, before the feature is enabled for real cardholders.

### 8.2 Test categories (documented expectations, not implemented here)

| Category | Coverage expectation |
|---|---|
| **Unit** | Every state-machine transition in §4.3, including every *invalid* transition (must reject); all validators (limit range, idempotency-key format, ID prefix format) |
| **Integration** | API contract ↔ audit-log service (every mutating call produces exactly one audit event); API ↔ notification service (hold placement triggers the correct template) |
| **End-to-end** | Full lifecycle: issue → freeze → unfreeze → set limit → view transactions → replace → close, asserting audit trail completeness at each step |
| **Fixtures** | Sandbox PAN/BIN ranges from the issuing processor's test environment; seeded accounts in each `kycStatus`; seeded cards in each terminal and non-terminal status |
| **Reconciliation checks** | Nightly job (per Task H3/E-07) diffs local card status against processor-reported status; any mismatch is flagged, never auto-corrected silently |
| **Manual compliance review** | Sampling of `COMPLIANCE_HOLD` placements/releases reviewed monthly for dual-approval integrity |

### 8.3 Acceptance criteria placement

Section 6's per-task DoD bullets are the primary "how do we know this is done" mechanism; §7's table doubles as a verification checklist (every row should have a corresponding test).

---

## 9. Expected Performance

See §3.5 for the full table of assumed targets (latency, consistency, pagination, rate limits, and reconciliation throughput) and the README for the rationale behind each number.
