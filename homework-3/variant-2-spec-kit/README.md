---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-28T19:28:31Z
last-modified: 2026-07-28T19:28:31Z
---

# Variant 2 — Same Feature, Built with GitHub Spec Kit's Artifact Structure

This is an alternate take on the Homework 3 deliverable, using the layout produced by [GitHub Spec Kit](https://github.com/github/spec-kit) — `/constitution` → `/specify` → `/clarify` → `/plan` → `/tasks` — instead of one combined `specification.md`. It covers the **identical feature** (virtual card lifecycle) as the primary submission in `../specification.md`, `../agents.md`, and `../.claude/CLAUDE.md`, so the two are directly comparable as two methodologies for the same problem.

## Why explore this as a second variant

Homework 3 is explicitly about specification-*driven* design, and Spec Kit is a real, widely-used toolkit built around exactly that workflow (constitution → spec → plan → tasks, with an explicit "what/why, not how" separation between `spec.md` and `plan.md`). Building a second variant this way tests whether the single-document layered approach in Variant 1 and a multi-artifact, phase-gated approach converge on the same substance — they do, which is itself evidence that the underlying requirements (compliance-hold precedence, audit-on-every-outcome, fail-closed defaults) are load-bearing rather than an artifact of one document's structure.

## Directory map

```
variant-2-spec-kit/
├── README.md                                    # this file
├── CLAUDE.md                                     # agent context file (Spec Kit's auto-generated style)
├── .specify/memory/constitution.md               # non-negotiable project principles
└── specs/001-virtual-card-lifecycle/
    ├── spec.md          # WHAT/WHY — user scenarios, functional requirements, edge cases
    ├── plan.md          # HOW — tech stack, Constitution Check gate, project structure
    ├── research.md       # Phase 0 — decisions & rationale for open design questions
    ├── data-model.md      # Phase 1 — entities, fields, state machine
    ├── contracts/
    │   └── cards-api.md  # Phase 1 — per-endpoint request/response/error contracts
    ├── quickstart.md      # Phase 1 — scenario-driven validation narrative
    └── tasks.md            # Phase 2 — dependency-ordered, executable task list (T001-T035)
```

## Mapping to the Homework 3 rubric

The assignment requires four things "in `homework-3/`"; the primary submission satisfies them directly at the top level, and this variant demonstrates the same coverage through Spec Kit's own artifact set:

| Homework 3 requirement | Variant 1 (primary submission) | Variant 2 (this folder) |
|---|---|---|
| `specification.md` — layered spec | `../specification.md` (single document, all layers) | `spec.md` (what/why) + `plan.md` (how) + `data-model.md` + `contracts/cards-api.md` + `research.md` + `quickstart.md` (design and verification detail) |
| `agents.md` — domain/agent rules | `../agents.md` | `.specify/memory/constitution.md` (durable, versioned governance) |
| Editor / AI rules | `../.claude/CLAUDE.md` | `CLAUDE.md` (Spec Kit's auto-generated-style agent context file) |
| `README.md` — rationale & best practices | `../README.md` | this file |

Cross-cutting requirements (edge cases, verification, performance) are not a separate document in either variant — in Variant 2 they are distributed exactly the way Spec Kit distributes them: edge cases live in `spec.md`, verification lives in `quickstart.md` (scenario narrative) plus the per-task acceptance framing in `tasks.md`, and performance targets live in `plan.md`'s Technical Context with sourcing in `research.md`.

## What differs from Variant 1, concretely

- **Separation of "what" from "how"**: `spec.md` in this variant contains zero implementation details (no endpoints, no frameworks, no schemas) — a constraint Spec Kit enforces structurally. Variant 1's `specification.md` deliberately blends objectives and implementation notes in one document, per the homework's own template shape.
- **A versioned, amendable constitution** rather than a single `agents.md`: `.specify/memory/constitution.md` is explicitly governance (Articles + amendment log), separate from the per-feature technical rules that live in `plan.md`/`CLAUDE.md`. Variant 1's `agents.md` folds both together.
- **An explicit research log**: `research.md` records *why* each ambiguous decision (performance numbers, consistency model, dual-control mechanics) was resolved the way it was, as a standalone artifact — Variant 1 puts the same rationale inline in `specification.md` and expands on it in `../README.md`'s Rationale section instead of a dedicated file.
- **Task IDs with explicit dependency/parallel metadata**: `tasks.md` here uses `T001…T035` with a `Dependencies` graph and a `[P]` parallel-execution marker (with a footnote on the file-sharing caveat, since several artifacts are combined single documents for this homework rather than one-file-per-entity as a real Spec Kit-driven repo would have). Variant 1's Group A–H tasks are dependency-ordered by grouping but don't carry machine-checkable IDs.
- **A Constitution Check gate in `plan.md`**: `plan.md` explicitly re-verifies compliance with every Article before and after design, producing an auditable "PASS" table — a structural analog to Variant 1's review checkpoints (`specification.md` §8.1), but tied to named, numbered principles rather than a prose checklist.

## What's identical on purpose

The feature scope, the 20 functional requirements, the state machine, the entities, the performance targets, and the edge-case list are the same substance in both variants — only re-projected through a different document structure. That was deliberate: this exercise is about comparing *specification methodologies*, not designing two different features.
