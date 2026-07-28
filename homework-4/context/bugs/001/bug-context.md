---
author: Pavlo Svyntsytskyi
version: 0.1.0
---

# Bug Context: 001 — Task Tracker filtering, overdue, and search issues

## Application

`src/` — a small stdlib-only Python "Task Tracker" (SQLite-backed, CLI entry point
`python -m src.cli`). Core logic lives in `src/tasks.py` and `src/db.py`.

## Reported symptoms

1. **Status filter returns the wrong tasks.** Filtering the task list by a single
   status (e.g. "show me only my `done` tasks") does not reliably return just
   that status — users report seeing tasks mixed in that don't match the filter
   they asked for, and/or missing tasks that should be there.

2. **Tasks due "today" are being flagged as overdue.** A task whose due date is
   today should not yet be considered overdue (it's still due today, not past
   due) — but the app currently reports some same-day tasks as overdue.

3. **Search behaves strangely with unusual input.** When a search keyword
   contains punctuation like a single quote (`'`), the results returned are not
   what a keyword substring search should produce — sometimes far more rows
   come back than the keyword should match, regardless of task titles. This
   should be treated as a potential security issue, not just a UX quirk.

## Scope

- Existing test suite: `tests/test_tasks.py` (run via `pytest`). Some tests in
  this suite already encode the expected correct behavior for the symptoms
  above and currently fail — that failure is the reproduction, not a fluke.
- Affected module: `src/tasks.py` (functions `list_tasks`, `is_overdue`,
  `search_tasks`). `src/db.py` and `src/cli.py` are supporting code and are in
  scope only if the investigation shows they contribute to a symptom.

## Not in scope

- No new features, no schema changes, no UI/CLI changes beyond what's needed to
  fix the above.
