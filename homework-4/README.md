# 🤖 Homework 4: 4-Agent Pipeline

> **Student Name**: Pavlo Svyntsytskyi
> **AI Tools Used**: Claude Code (planning, all agent/skill authoring, pipeline scripting, and the pipeline's own agent runs)

## Overview

A single command runs a 6-stage agent pipeline against a small, intentionally
buggy/insecure sample app (`src/`), producing a full research → verify → plan →
fix → security-review → test-generate trail and leaving the app fixed with a
passing, expanded test suite.

```mermaid
flowchart LR
  R["Bug Researcher"] --> V["Bug Research Verifier"]
  V --> P["Bug Planner"]
  P --> F["Bug Fixer"]
  F --> S["Security Verifier"]
  F --> T["Unit Test Generator"]
```

`Bug Researcher` and `Bug Planner` are the two run-order stages implied by the
assignment's pipeline diagram/run-order but not separately graded; the four
graded, required agents are **Bug Research Verifier**, **Bug Fixer**,
**Security Vulnerabilities Verifier**, and **Unit Test Generator**.

## The sample app

`src/` is a small, stdlib-only Python "Task Tracker" (SQLite-backed, CLI entry
point `python -m src.cli`). It shipped with 2 intentional bugs and 1
intentional security issue, documented (as a bug report, not a fix recipe) in
[`context/bugs/001/bug-context.md`](context/bugs/001/bug-context.md):

1. **Status filter bug** — `list_tasks(status=...)` used `!=` instead of `==`,
   returning every task *except* the requested status.
2. **Overdue off-by-one** — `is_overdue()` used `<=` instead of `<`, so a task
   due *today* was wrongly reported as overdue.
3. **SQL injection** — `search_tasks()` built its query via string
   concatenation instead of a parameterized query.

`tests/test_tasks.py` pre-dates the pipeline run and encodes the correct
behavior for all three — before the fix, 3 of its 8 tests fail (that's the
reproduction); after the fix, all 8 pass.

## How single-command execution works

`./run-pipeline.sh [bug-id]` (default bug-id `001`) runs all 6 stages in order
via non-interactive `claude -p` calls, each scoped to that stage's own
`agents/*.agent.md` role definition, model, and toolset:

- Runs with `homework-4/` as its working directory, so `.claude/skills/`
  auto-loads for every stage — no manual skill invocation.
- Each stage's `--allowedTools` technically restricts what it can do: e.g. the
  **Security Verifier** gets no `Edit` access at all, so "report only" is
  architecturally enforced, not just requested in the prompt.
- The script gates on each stage's output: it aborts if the Research Verifier
  reports a FAIL (per the quality skill below), or if the Bug Fixer's status
  is `STOPPED` rather than `COMPLETED`.
- Everything is logged to `logs/<stage>.log`.

See [`HOWTORUN.md`](HOWTORUN.md) for exact commands.

## Agents and model choices

| Agent | File | Model | Why |
|---|---|---|---|
| Bug Researcher | `agents/bug-researcher.agent.md` | `sonnet` | Codebase exploration and evidence-gathering — solid reasoning at a lower cost than reserving Opus for a stage whose output is fact-checked next anyway. |
| Bug Research Verifier ⭐ | `agents/research-verifier.agent.md` | `opus` | Fact-checking every file:line claim requires adversarial, careful reading — a missed discrepancy here silently corrupts every downstream stage. |
| Bug Planner | `agents/bug-planner.agent.md` | `sonnet` | Turning already-verified findings into concrete before/after edits is mechanical synthesis, not open-ended judgment. |
| Bug Fixer ⭐⭐ | `agents/bug-fixer.agent.md` | `sonnet` | Applying planned edits and running tests needs reliable coding, but not Opus-level judgment — Opus is reserved for the two verification stages. |
| Security Vulnerabilities Verifier ⭐⭐ | `agents/security-verifier.agent.md` | `opus` | The other stage the assignment calls out for stronger reasoning — spotting a subtle injection vector or an under-validated boundary needs more than checklist matching. |
| Unit Test Generator ⭐⭐⭐ | `agents/unit-test-generator.agent.md` | `haiku` | Scaffolding tests against a fixed template (the FIRST skill) for an already-identified diff is the most mechanical stage in the pipeline — fastest/cheapest tier fits, per the assignment's own guidance. |

## Skills

- [`skills/research-quality-measurement.md`](skills/research-quality-measurement.md)
  — the rubric (Excellent/Good/Needs Improvement/Poor, plus a PASS/FAIL gate)
  the Research Verifier uses to score `verified-research.md`.
- [`skills/unit-tests-FIRST.md`](skills/unit-tests-FIRST.md) — Fast /
  Independent / Repeatable / Self-validating / Timely, with concrete
  pytest-level guidance, used by the Unit Test Generator.

Both are mirrored into `.claude/skills/<name>/SKILL.md` so they actually
auto-load at runtime for every pipeline stage; the flat `skills/*.md` copies
are the graded deliverable path from the assignment's expected structure.

## Pipeline outputs (this run)

All under [`context/bugs/001/`](context/bugs/001/):
[`research/codebase-research.md`](context/bugs/001/research/codebase-research.md),
[`research/verified-research.md`](context/bugs/001/research/verified-research.md)
(PASS, Good — 17/18 claims verified, 1 non-blocking minor discrepancy),
[`implementation-plan.md`](context/bugs/001/implementation-plan.md),
[`fix-summary.md`](context/bugs/001/fix-summary.md) (all 3 changes applied,
8/8 pre-existing tests passing),
[`security-report.md`](context/bugs/001/security-report.md) (0
CRITICAL/HIGH — the seeded injection is confirmed closed; 1 MEDIUM + 2 LOW +
2 INFO pre-existing issues documented for follow-up, no code touched by this
stage), and
[`test-report.md`](context/bugs/001/test-report.md) (11 new edge-case tests
in `tests/test_001_generated.py`, full suite 19/19 passing).

## AI usage notes

This entire homework — the sample app's seeded bugs, the 6 agent definitions,
the 2 skills, `run-pipeline.sh`, and this documentation — was built with
Claude Code. The pipeline's own agent stages then ran for real (not
hand-written) against the seeded app via a single `./run-pipeline.sh 001`
invocation, producing every report referenced above from that one run.

## Screenshots

`docs/screenshots/` — pipeline run, `pytest` passing, and the generated
reports. These require capturing your own terminal and are not something I
can generate from here — see the note in `HOWTORUN.md`.
