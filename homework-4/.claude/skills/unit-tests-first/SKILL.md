---
name: unit-tests-FIRST
description: Defines the FIRST principles (Fast, Independent, Repeatable, Self-validating, Timely) the Unit Test Generator agent must apply to every generated test
---

# Unit Tests: FIRST Principles

The **Unit Test Generator** agent must write every generated test so it
satisfies all five FIRST properties. Before finishing, it must self-check each
new test against this list and fix any violation rather than submit it.

## F — Fast

- No real network calls, real filesystem I/O beyond a temp path, `sleep()`, or
  waiting on external services.
- For this project: use `src.db.get_connection(":memory:")`, never a real
  on-disk `data/tasks.db`, inside generated tests.

## I — Independent

- A test must not depend on execution order or on state left behind by another
  test (no shared module-level mutable state, no relying on a previous test
  having inserted a row).
- Use a fresh fixture (e.g. a pytest fixture yielding a new in-memory
  connection) per test function, mirroring the existing `conn` fixture in
  `tests/test_tasks.py` rather than reusing a module-level connection.

## R — Repeatable

- Same result every run, on any machine, in any order: no dependence on
  wall-clock "now" unless the time is injected (e.g. pass an explicit
  `today=` argument to `is_overdue` rather than letting it read the real
  system date), no dependence on random data without a fixed seed, no
  dependence on machine-local timezone/locale.

## S — Self-validating

- Every test ends in a boolean pass/fail via `assert` — no test that only
  prints output for a human to eyeball, and no test that "passes" merely
  because it didn't raise (assert the actual expected value, not just that a
  call didn't crash).

## T — Timely

- Tests are written for the changed code **as part of the same change that
  introduced or fixed it** — one test per new/changed behavior described in
  `fix-summary.md`, not deferred to "later," and not written before the fix
  exists to validate against (write regression tests once the fix is applied
  and green, then confirm they'd have failed against the pre-fix code).

## Scope reminder

Generate tests only for the code paths listed as changed in `fix-summary.md`.
Do not regenerate or duplicate coverage for behavior the pre-existing
`tests/test_tasks.py` suite already covers correctly.
