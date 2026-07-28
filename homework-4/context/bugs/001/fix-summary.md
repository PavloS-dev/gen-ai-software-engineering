# Fix Summary: context/bugs/001

## Changes Made
### Change 1: Fix inverted status filter in `list_tasks`
- **File**: `src/tasks.py`
- **Location**: line 39
- **Before**: ```python
  if status:
      return [row for row in rows if row["status"] != status]
  ```
- **After**: ```python
  if status:
      return [row for row in rows if row["status"] == status]
  ```
- **Test result**: PASS (`.venv/bin/python -m pytest -q` — `test_list_tasks_filters_by_exact_status` now passes; 2 failures remained at this point)

### Change 2: Fix off-by-one boundary in `is_overdue`
- **File**: `src/tasks.py`
- **Location**: line 54
- **Before**: ```python
  today_str = today or date.today().isoformat()
  return due_date_str <= today_str
  ```
- **After**: ```python
  today_str = today or date.today().isoformat()
  return due_date_str < today_str
  ```
- **Test result**: PASS (`.venv/bin/python -m pytest -q` — `test_task_due_today_is_not_overdue` now passes; 1 failure remained at this point)

### Change 3: Parameterize `search_tasks` query to remove SQL injection
- **File**: `src/tasks.py`
- **Location**: lines 45-46
- **Before**: ```python
  query = "SELECT * FROM tasks WHERE title LIKE '%" + keyword + "%'"
  return conn.execute(query).fetchall()
  ```
- **After**: ```python
  return conn.execute(
      "SELECT * FROM tasks WHERE title LIKE ?", (f"%{keyword}%",)
  ).fetchall()
  ```
- **Test result**: PASS (`.venv/bin/python -m pytest -q` — `test_search_tasks_is_not_vulnerable_to_sql_injection` now passes; full suite green)

## Overall Status
COMPLETED

## Manual Verification
1. Run `.venv/bin/python -m pytest -q` from the repo root — expect `8 passed`.
2. Status filter: in a Python shell, insert tasks with mixed statuses and call
   `list_tasks(conn, "done")` — expect only the `done` tasks returned (not the
   inverse).
3. Overdue boundary: call `is_overdue("2026-07-28", today="2026-07-28")` —
   expect `False`. Call `is_overdue("2026-07-27", today="2026-07-28")` —
   expect `True`.
4. SQL injection: call `search_tasks(conn, "nonexistent' OR '1'='1' --")` on a
   connection with existing tasks — expect `[]` (no tautology-based
   disclosure).

## References
- Files touched: `src/tasks.py` (`list_tasks`, `is_overdue`, `search_tasks`)
- Plan sections applied: Change 1, Change 2, Change 3 (all from
  `context/bugs/001/implementation-plan.md`)
