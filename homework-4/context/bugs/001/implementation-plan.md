# Implementation Plan: context/bugs/001

## Test command
`.venv/bin/python -m pytest -q`

## Change 1: Fix inverted status filter in `list_tasks`
- **File**: `src/tasks.py`
- **Before**:
  ```python
  def list_tasks(conn: sqlite3.Connection, status: str | None = None) -> list[sqlite3.Row]:
      """Return all tasks, optionally filtered to a single status."""
      rows = conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()
      if status:
          return [row for row in rows if row["status"] != status]
      return rows
  ```
- **After**:
  ```python
  def list_tasks(conn: sqlite3.Connection, status: str | None = None) -> list[sqlite3.Row]:
      """Return all tasks, optionally filtered to a single status."""
      rows = conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()
      if status:
          return [row for row in rows if row["status"] == status]
      return rows
  ```
- **Rationale**: Verified claim 3 (`src/tasks.py:39`) identifies `!=` as the
  root cause of the inverted filter — it keeps every row that does *not*
  match `status` instead of the rows that do. Flipping `!=` to `==` is the
  minimal change; it makes `list_tasks(conn, "done")` return `["Review PR"]`
  as asserted by `test_list_tasks_filters_by_exact_status`
  (`tests/test_tasks.py:34-41`), matching the derivation in verified claim 5.
  No other line in the function needs to change.

## Change 2: Fix off-by-one boundary in `is_overdue`
- **File**: `src/tasks.py`
- **Before**:
  ```python
  def is_overdue(due_date_str: str | None, today: str | None = None) -> bool:
      """Return True if due_date_str is strictly before today (ISO 'YYYY-MM-DD' strings)."""
      if not due_date_str:
          return False
      today_str = today or date.today().isoformat()
      return due_date_str <= today_str
  ```
- **After**:
  ```python
  def is_overdue(due_date_str: str | None, today: str | None = None) -> bool:
      """Return True if due_date_str is strictly before today (ISO 'YYYY-MM-DD' strings)."""
      if not due_date_str:
          return False
      today_str = today or date.today().isoformat()
      return due_date_str < today_str
  ```
- **Rationale**: Verified claim 8 (`src/tasks.py:50` vs `src/tasks.py:54`)
  shows the docstring promises "strictly before today" but the code uses
  `<=`, so a task due today is wrongly reported overdue. Verified claim 9
  confirms ISO `YYYY-MM-DD` strings sort lexicographically the same as
  chronologically, so a plain string `<` is a correct and sufficient fix —
  no date parsing is needed. This makes
  `is_overdue("2026-07-28", today="2026-07-28")` return `False`, satisfying
  `test_task_due_today_is_not_overdue` (`tests/test_tasks.py:44-45`) per the
  derivation in verified claim 11. Per the Bug Planner notes, `src/cli.py:57`
  consumes `is_overdue` but requires no change — this fix intentionally
  changes its output for tasks due today, which is the desired behavior.

## Change 3: Parameterize `search_tasks` query to remove SQL injection
- **File**: `src/tasks.py`
- **Before**:
  ```python
  def search_tasks(conn: sqlite3.Connection, keyword: str) -> list[sqlite3.Row]:
      """Return tasks whose title contains keyword (case-insensitive substring match)."""
      query = "SELECT * FROM tasks WHERE title LIKE '%" + keyword + "%'"
      return conn.execute(query).fetchall()
  ```
- **After**:
  ```python
  def search_tasks(conn: sqlite3.Connection, keyword: str) -> list[sqlite3.Row]:
      """Return tasks whose title contains keyword (case-insensitive substring match)."""
      return conn.execute(
          "SELECT * FROM tasks WHERE title LIKE ?", (f"%{keyword}%",)
      ).fetchall()
  ```
- **Rationale**: Verified claims 14 and 15 (`src/tasks.py:45`) trace the SQL
  injection to raw string concatenation into the `LIKE` clause — a keyword
  like `nonexistent' OR '1'='1' --` turns the predicate into an
  unconditionally-true tautology. Replacing concatenation with a `?`
  placeholder and passing `f"%{keyword}%"` as a bound parameter makes the
  keyword inert data rather than SQL syntax, satisfying
  `test_search_tasks_is_not_vulnerable_to_sql_injection`
  (`tests/test_tasks.py:70-77`). Per the Bug Planner notes, the fix keeps
  `LIKE` (not `=`) so the case-insensitive substring match required by
  `test_search_tasks_finds_matching_title` (`tests/test_tasks.py:60-67`)
  still passes.
