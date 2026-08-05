---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:17:31Z
last-modified: 2026-07-28T19:17:31Z
---

# Project rules — Virtual Card Lifecycle

These are the editor/AI rules for this project. They restate the highest-stakes parts of `agents.md` and `specification.md` as short, scannable defaults an AI assistant should apply automatically while editing this codebase. See `agents.md` for the full rationale behind each rule.

## Naming

- Card-domain entity IDs: ULID, prefixed by type — `card_`, `hold_`, `audit_`. Never reuse a prefix across entity types.
- Enum values are `UPPER_SNAKE_CASE` and match §4.3 of `specification.md` exactly (`ACTIVE`, `FROZEN`, `COMPLIANCE_HOLD`, `CLOSED`, `REPLACED`, `ISSUANCE_FAILED`, `PENDING`) — do not introduce synonyms (e.g. `SUSPENDED`, `BLOCKED`) for an existing status.
- Error codes are `UPPER_SNAKE_CASE` strings stable across releases (`CARD_FROZEN`, `COMPLIANCE_HOLD_ACTIVE`, `LIMIT_EXCEEDED`, `PERMISSION_DENIED`, …) — treat them as a public contract; renaming one is a breaking change.

## Patterns to follow

- Money: `int` minor units + ISO 4217 currency code. No floats, ever, for anything monetary.
- Every mutating endpoint: require `Idempotency-Key`, dedupe on `(endpoint, key, sha256(body))` for 24h.
- Every mutating endpoint: check compliance-hold status first, via the shared guard — before any other business rule.
- Every mutating action, regardless of outcome (success/denied/blocked), writes exactly one `AuditEvent`.
- Timestamps: UTC, ISO 8601, server-generated only.
- Fail closed on ambiguity, timeout, or partial failure — default to deny/no-op, never to an implicit allow.

## Patterns to avoid

- Never log, print, serialize, or include in an error message a full PAN or CVV — last-4 masked only, everywhere, including local dev/test.
- Never persist a CVV past its one-time reveal window.
- Never add a transition to the card state machine that isn't in `specification.md` §4.3.
- Never let a closed/replaced/issuance-failed card become active again, through any role.
- Never trust a client-supplied timestamp, actor identity, or "approved by" field for anything audit- or approval-related.
- Never cache the authorization-time spend-limit check behind anything less than the strongly-consistent primary store (see spec Edge Case E-13 — this is a P1-severity class of bug, not a minor one).
- Don't ship a happy-path implementation of a task without its linked edge cases from `specification.md` §7 in the same change.

## FinTech-sensitive defaults

- Treat any new field touching PAN, CVV, or full account number as PCI-scope-affecting — flag for human compliance review rather than deciding unilaterally.
- Compliance-hold release requires two distinct `compliance_officer` identities (requester ≠ approver), enforced server-side.
- When a requirement is ambiguous and not resolved by `specification.md` §6/§7, ask a clarifying question rather than picking a default — this is a regulated domain, and silent assumptions are a liability.

## What to do when the spec and the code disagree

If existing code contradicts `specification.md`, do not silently "fix" the spec to match the code or vice versa — surface the discrepancy and let a human decide which is authoritative before continuing the task.
