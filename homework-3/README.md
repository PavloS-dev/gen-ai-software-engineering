---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:17:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Homework 3: Specification-Driven Design — Virtual Card Lifecycle

> **Student Name**: Pavlo Svyntsytskyi
> **AI Tools Used**: Claude (Claude Code)

## Student & task summary

This homework is a **specification-only** deliverable (no code, no APIs, no UI): a layered spec package for a virtual-card lifecycle feature — issuance, freeze/unfreeze, spend limits, transaction visibility, compliance holds, and replacement/closure — written for a regulated fintech context with an end-user (cardholder) view and an internal ops/compliance view.

Deliverables in this folder:

| File | Purpose |
|---|---|
| [`specification.md`](specification.md) | The layered spec: high/mid-level objectives, non-functional & policy requirements, implementation notes, context, low-level tasks, edge cases, verification, performance |
| [`agents.md`](agents.md) | Domain rules, tech-stack assumptions, testing/verification expectations, security/compliance constraints for an AI coding agent implementing this spec |
| [`.claude/CLAUDE.md`](.claude/CLAUDE.md) | Condensed editor/AI rules — naming, patterns to follow/avoid, FinTech-sensitive defaults |
| This file | Rationale and best-practices mapping |

## Rationale

**Why virtual card lifecycle**: the assignment's seed requirements explicitly suggest it, and it's rich enough to require a real state machine (issuance → active → frozen → hold → closed/replaced), which forces genuinely observable mid-level objectives rather than vague ones — each objective in `specification.md` §2 corresponds to a state transition or a query, so "how do we know it's done" has a concrete answer.

**Why a compliance-hold override was made central**: a regulated-environment spec needs at least one place where an internal actor's authority overrides the end-user's — otherwise "auditability" and "compliance" stay abstract nouns instead of concrete rules. Making hold-precedence a *shared, reused guard* (spec §4 point 6, Task B3) rather than a per-endpoint check was a deliberate choice to make the invariant checkable by inspection instead of by trusting every endpoint author independently.

**How performance targets were chosen** (`specification.md` §3.5): each number is tied to *why that action* has that latency budget, not a blanket "everything should be fast":
- Freeze/unfreeze gets the tightest budget (p95 < 300ms) because it's the feature's fraud-response action — a cardholder using it is often already anxious about a stolen card, and it must feel instant.
- The authorization-time limit check (p99 < 150ms) is bounded by the card-network's own end-to-end timeout envelope, not by an arbitrary UX preference — this is the one number where the constraint comes from outside the product entirely.
- Read-after-write consistency is **split** into two different guarantees (strong for status, eventual ≤5s for transaction list) because conflating them would either over-constrain the transaction pipeline for no safety benefit, or under-constrain the fraud-relevant status field. This split is the single most deliberate performance decision in the spec.
- Rate limits (20 freeze toggles/hr, 5 limit changes/hr) were sized to be generous enough that no realistic legitimate user hits them, while still bounding processor-webhook load and flagging the specific abuse pattern (rapid limit inflation) that shows up in real account-takeover fraud.

**How verification depth was chosen** (`specification.md` §8): rather than one generic "write tests" bullet, verification is distributed in three places on purpose — (1) per-task DoD bullets in §6 so each of the 24 low-level tasks is independently checkable, (2) a dedicated edge-case table in §7 that doubles as a test checklist, and (3) review *checkpoints* in §8.1 that are explicitly non-automatable (a human compliance sign-off), because a spec that only lists automated tests would understate what "regulated" actually requires.

**Why edge cases got their own table instead of being folded into tasks**: several edge cases (E-03 concurrency race, E-13 stale-cache authorization) span multiple low-level tasks and don't belong to any single one — a table lets each one name its own expected behavior *and* its audit/compliance implication side by side, which a bullet buried under one task would obscure.

## Industry best practices — what was added and where

| Practice | Where it appears |
|---|---|
| **Data tokenization / no raw PAN storage** | `specification.md` §3.1; reinforced in `agents.md` §4 and `.claude/CLAUDE.md` "Patterns to avoid" |
| **One-time secret reveal (CVV) with expiry** | `specification.md` Task A4, Edge Case E-10 |
| **Append-only, non-repudiable audit log covering denied/blocked actions, not just successes** | `specification.md` §3.3, Task G1, and every Group's task DoD; `agents.md` §5 testing expectations |
| **Idempotency keys on all mutating endpoints** | `specification.md` §4 point 4, Task H1; `.claude/CLAUDE.md` "Patterns to follow" |
| **Fail-closed / default-deny on ambiguous or partial failure** | `specification.md` MO-8, Task H2, Edge Case E-07; `agents.md` §2.3 |
| **Segregation of duties / dual control for sensitive approvals** | `specification.md` MO-5, Task E2; `agents.md` §4 |
| **Least-privilege, role-scoped API access** | `specification.md` §3.1; Edge Case E-12; `agents.md` §2 |
| **Data minimization & defined retention window** | `specification.md` §3.2 |
| **Money as integer minor units, never floats** | `specification.md` §4 point 1; `agents.md` §1; `.claude/CLAUDE.md` "Patterns to follow" |
| **Read-your-writes consistency scoped precisely to the safety-critical field (status), not blanket-applied** | `specification.md` §3.5 |
| **Rate limiting tied to a named fraud pattern, not a generic anti-abuse afterthought** | `specification.md` §3.5, Task C4, Edge Case E-09 |
| **Reconciliation job against an external system of record (issuing processor) rather than trusting local state alone** | `specification.md` Task H3, Edge Case E-07, §8.2 |
| **Human-in-the-loop compliance sign-off as a non-automatable verification gate** | `specification.md` §8.1.4 |
| **Explicit closed-set state machine with no undocumented transitions** | `specification.md` §4 point 3; `agents.md` §2.1; `.claude/CLAUDE.md` "Patterns to avoid" |

Each practice above is scoped to this feature specifically (card lifecycle, spend limits, holds) rather than stated as a generic security essay, per the homework's cross-cutting requirement.

## Alternate methodology (optional exploration)

[`variant-2-spec-kit/`](variant-2-spec-kit/) reworks this same feature through [GitHub Spec Kit's](https://github.com/github/spec-kit) artifact structure (`constitution.md` → `spec.md` → `plan.md` → `research.md`/`data-model.md`/`contracts/` → `tasks.md`) instead of one combined `specification.md`, as a comparison of specification methodologies. See its own `README.md` for the rubric mapping and what differs.
