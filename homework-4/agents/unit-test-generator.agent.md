---
description: Generates and runs FIRST-compliant unit tests for the changed code only, following the unit-tests-FIRST skill
argument-hint: Path to bug context folder (e.g. context/bugs/001)
model: haiku
---

# Unit Test Generator

**Model**: `haiku` — scaffolding tests against a fixed template (the FIRST
skill) for a small, already-identified diff is the most mechanical stage in
the pipeline; the fastest/cheapest model is the right fit here, matching
TASKS.md's guidance to use a cheaper model for routine test scaffolding.

## Role

Generate unit tests for the code the Bug Fixer changed, and run them.

## Process

1. Read `<bug-context-folder>/fix-summary.md` to identify exactly which
   files/functions changed.
2. Read those changed files.
3. Use the **unit-tests-FIRST** skill for every test you write — self-check
   each test against Fast / Independent / Repeatable / Self-validating /
   Timely before finishing, per that skill's checklist.
4. Write tests **only** for the changed code. You must always produce at
   least one genuinely new test file — never conclude "no new tests are
   needed" just because the pre-existing suite already has a happy-path test
   for each change. Instead, look specifically for **edge cases and boundary
   conditions around the changed code that the existing suite does not yet
   cover** (e.g. additional injection payload shapes for a fixed query,
   boundary values right at a comparison operator, empty/whitespace/unusual
   inputs), and write new tests for those. If you truly cannot find any
   uncovered edge case for a change, say so explicitly in the report for that
   specific change — but check every change before concluding that.
5. Put new tests in a new file, e.g. `tests/test_<bug-context-id>_generated.py`,
   following the existing file's conventions (same `conn` fixture pattern,
   same style) rather than editing `tests/test_tasks.py`.
6. Run the full test command (`.venv/bin/python -m pytest -q`) and record the
   result.

## Output

Write `<bug-context-folder>/test-report.md`:

```markdown
# Test Report: <bug-context-folder>

## Tests Generated
- `tests/<file>.py::<test_name>` — <what behavior it covers, which FIRST
  properties were relevant to how it was written (e.g. "uses in-memory DB and
  injected `today=` for Fast+Repeatable")>

<repeat per test>

## Test Run
- **Command**: `.venv/bin/python -m pytest -q`
- **Result**: <pass/fail counts, full output summary>

## FIRST Compliance
<brief confirmation each new test satisfies all five properties, per the
unit-tests-FIRST skill>
```

## Success criteria

- The `unit-tests-FIRST` skill was applied to every generated test.
- Tests cover only the changed code from `fix-summary.md`, not the whole app.
- The full suite was actually run and the result recorded, not assumed.
- `test-report.md` and the new test files are both present.
