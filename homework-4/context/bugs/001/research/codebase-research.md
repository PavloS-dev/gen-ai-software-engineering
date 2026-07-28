# Codebase Research: context/bugs/001

## Symptom 1: Status filter returns the wrong tasks
- **Location**: `src/tasks.py:35-40`
- **Current code**:
  ```python
  def list_tasks(conn: sqlite3.Connection, status: str | None = None) -> list[sqlite3.Row]:
      """Return all tasks, optionally filtered to a single status."""
      rows = conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()
      if status:
          return [row for row in rows if row["status"] != status]
      return rows
  ```
- **Root cause**: The filter predicate uses `!=` instead of `==`. When a caller
  passes `status="done"`, the list comprehension keeps every row whose status
  is *not* `"done"` and drops the rows that actually match. This is an
  inverted filter: asking for a single status returns everything else,
  explaining both "tasks mixed in that don't match the filter" (all non-`done`
  tasks are returned) and "missing tasks that should be there" (the actual
  `done` tasks are excluded). Confirmed by the failing test
  `tests/test_tasks.py:34-41` (`test_list_tasks_filters_by_exact_status`),
  which asserts `list_tasks(conn, status="done")` returns only `"Review PR"`
  but the current code returns `["Write report", "Deploy"]` instead.

## Symptom 2: Tasks due "today" are being flagged as overdue
- **Location**: `src/tasks.py:49-54`
- **Current code**:
  ```python
  def is_overdue(due_date_str: str | None, today: str | None = None) -> bool:
      """Return True if due_date_str is strictly before today (ISO 'YYYY-MM-DD' strings)."""
      if not due_date_str:
          return False
      today_str = today or date.today().isoformat()
      return due_date_str <= today_str
  ```
- **Root cause**: The docstring specifies "strictly before today", which
  requires a strict `<` comparison, but the implementation uses `<=`. Since
  ISO 8601 `YYYY-MM-DD` strings sort lexicographically the same as
  chronologically, `due_date_str <= today_str` is `True` when the due date
  equals today, incorrectly classifying same-day tasks as overdue. Confirmed
  by the failing test `tests/test_tasks.py:44-45`
  (`test_task_due_today_is_not_overdue`), which asserts
  `is_overdue("2026-07-28", today="2026-07-28") is False` but the current code
  returns `True`.

## Symptom 3: Search behaves strangely with unusual input (SQL injection)
- **Location**: `src/tasks.py:43-46`
- **Current code**:
  ```python
  def search_tasks(conn: sqlite3.Connection, keyword: str) -> list[sqlite3.Row]:
      """Return tasks whose title contains keyword (case-insensitive substring match)."""
      query = "SELECT * FROM tasks WHERE title LIKE '%" + keyword + "%'"
      return conn.execute(query).fetchall()
  ```
- **Root cause**: The SQL query is built via raw string concatenation of the
  user-supplied `keyword` directly into the `LIKE` clause instead of using a
  parameterized query (`?` placeholder passed to `conn.execute`). Any single
  quote (`'`) in `keyword` terminates the intended string literal early,
  letting the rest of the keyword be interpreted as SQL. For example,
  `keyword = "nonexistent' OR '1'='1' --"` produces the query
  `SELECT * FROM tasks WHERE title LIKE '%nonexistent' OR '1'='1' --%'`, whose
  `WHERE` clause becomes `title LIKE '%nonexistent' OR '1'='1'` (the trailing
  `--` comments out the rest), which is always true and returns every row
  regardless of title — a classic SQL injection vulnerability, matching the
  reported "far more rows come back than the keyword should match" and the
  note that this is a security issue, not just a UX quirk. Confirmed by the
  failing test `tests/test_tasks.py:70-77`
  (`test_search_tasks_is_not_vulnerable_to_sql_injection`), which expects
  `search_tasks(conn, "nonexistent' OR '1'='1' --")` to return `[]` but the
  current code returns all seeded rows.

## Unresolved
None — all three reported symptoms were traced to a specific, confirmed root
cause in `src/tasks.py`, each backed by a currently-failing test in
`tests/test_tasks.py`. `src/db.py` and `src/cli.py` were reviewed and do not
contribute to any of the three symptoms (schema, connection setup, and status
constants in `src/db.py` and `src/tasks.py:8-9` are correct and unrelated).
