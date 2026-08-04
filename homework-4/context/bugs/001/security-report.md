# Security Report: context/bugs/001

Scope reviewed: `context/bugs/001/fix-summary.md` (3 changes, all in
`src/tasks.py`), the full changed file `src/tasks.py`, and its immediate call
sites and tests — `src/cli.py`, `src/db.py`, `tests/test_tasks.py`,
`requirements.txt`.

## Findings

### [MEDIUM] `due_date` is never validated as an ISO date, and `is_overdue` compares it lexically
- **Location**: `src/tasks.py:55` (`is_overdue`), reached with unvalidated data
  written at `src/tasks.py:27-30` (`add_task`) via `src/cli.py:34` (`--due`)
- **Issue**: `add_task` validates `title`, `status`, and `priority` against
  allowlists but accepts any string for `due_date` and stores it verbatim.
  Change 2 tightened the comparison to `due_date_str < today_str`, but that is
  still a plain string comparison, not a date comparison — it is only correct
  for well-formed, zero-padded `YYYY-MM-DD` values. A user-controllable value
  that is not in that form silently produces a wrong answer instead of an
  error, and it fails **open** (not overdue), which is the unsafe direction for
  a control that is meant to flag missed deadlines:
  - `is_overdue("9999-99-99", today="2026-07-28")` → `False` — a task that can
    never be reported overdue.
  - `is_overdue("26-07-28", today="2026-07-28")` → `True` — `"2"` < `"2026…"`,
    so an unpadded date is misreported as overdue.
  - `is_overdue("not-a-date", today="2026-07-28")` → `True`.
  This is a missing-input-validation defect on a user-controllable value, not a
  memory-safety or injection one; impact is integrity of the overdue report
  (`python -m src.cli overdue`), so MEDIUM rather than HIGH.
- **Remediation**: validate at the trust boundary and compare as dates, not
  strings. In `add_task`, reject malformed input with
  `datetime.date.fromisoformat(due_date)` inside a `try`/`except ValueError` →
  `raise ValueError("due_date must be ISO YYYY-MM-DD")` (only when `due_date`
  is not `None`). In `is_overdue`, parse both sides with `date.fromisoformat()`
  and compare the resulting `date` objects, so stored legacy garbage raises
  rather than silently returning `False`.

### [LOW] `search_tasks` passes `%` and `_` through to `LIKE` unescaped
- **Location**: `src/tasks.py:45-46`
- **Issue**: Change 3 correctly removed the SQL injection — the keyword is now
  bound as a parameter, so it can no longer alter the statement's structure
  (verified: `tests/test_tasks.py:70` covers the tautology payload, and no
  string-built SQL remains anywhere in `src/`). What remains is a lesser
  wildcard-injection issue: the keyword is interpolated into the *pattern*
  (`f"%{keyword}%"`) without escaping `LIKE`'s metacharacters. `search_tasks(conn, "%")`
  returns every row, and `search_tasks(conn, "a_c")` matches titles the caller
  did not ask for. This is unintended data disclosure relative to the caller's
  filter (all rows are visible to this CLI user anyway, so impact is low) plus
  a mild DoS surface, since patterns of the form `%a%a%a%a…` make SQLite's
  `LIKE` matcher backtrack.
- **Remediation**: escape the metacharacters and declare the escape character:
  ```python
  pattern = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
  return conn.execute(
      "SELECT * FROM tasks WHERE title LIKE ? ESCAPE '\\'", (f"%{pattern}%",)
  ).fetchall()
  ```
  Optionally also cap `len(keyword)` (e.g. 200 chars) to bound pattern cost.

### [LOW] Task titles are echoed to the terminal unsanitized (ANSI/control-character injection)
- **Location**: `src/cli.py:25` (unchanged call site of the changed
  `list_tasks`/`search_tasks`)
- **Issue**: `add_task` only checks that `title` is non-empty after `strip()`;
  it accepts control characters, ANSI escape sequences, and unbounded length.
  `_print_rows` then writes those bytes straight to stdout, so a stored title
  containing e.g. `\x1b[2J\x1b[1;1H` or `\r` can clear or overwrite the
  operator's terminal and forge output lines from other tasks. Exploitability
  requires the attacker to be able to add a task, so in a single-user local CLI
  this is low; it becomes meaningful if the DB is ever shared or populated by
  an import path.
- **Remediation**: reject or strip non-printable characters in `add_task`
  (e.g. `if any(ch < " " or ch == "\x7f" for ch in title): raise ValueError(...)`)
  and enforce a maximum length (e.g. 500). Escaping at print time with
  `title.encode("unicode_escape").decode()` in `_print_rows` is a defensible
  second layer but does not fix the stored-data problem.

### [INFO] No injection, secrets, insecure-secret-comparison, or dependency issues introduced
- **Location**: `src/tasks.py:1-56`, `src/db.py:1-34`, `requirements.txt:1`
- **Issue**: Each category was checked explicitly, with no defect found:
  - **Injection**: all three SQL statements in `src/tasks.py` are now static
    strings with `?` placeholders (`:28`, `:37`, `:46`); `db.py:31` executes a
    constant `SCHEMA`. No f-string or concatenation reaches `execute()`. No
    `os.system`/`subprocess`/`eval`/`exec` anywhere, so no command or template
    injection surface.
  - **Hardcoded secrets**: none in `src/` or `tests/`. The only literals are
    the status/priority allowlists and the DB path; the SQLite connection is
    unauthenticated by design.
  - **Insecure comparisons**: the `==` restored at `tasks.py:39` compares a
    non-secret status label, so constant-time comparison is not required, and
    no `is`/`==` confusion was introduced — `tasks.py:55` returns a real `bool`,
    which is what `tests/test_tasks.py:45` asserts with `is False`.
  - **Unsafe dependencies**: the fix added no imports and no requirements;
    `requirements.txt` still pins only `pytest>=7.0`, a test-only dependency.
  - **XSS/CSRF**: not applicable — there is no HTML, template, or web-facing
    surface in this codebase (see the separate terminal-output finding above,
    which is the CLI analogue).
- **Remediation**: none required.

### [INFO] On-disk database is created with default umask permissions
- **Location**: `src/db.py:26-29`
- **Issue**: `data/tasks.db` and its parent directory are created without an
  explicit mode, so on a multi-user host they may be world-readable. Outside
  the changed lines and low impact for local single-user use, noted for
  completeness.
- **Remediation**: if the data is ever sensitive, create the directory with
  `mode=0o700` and `os.chmod(path, 0o600)` after first creation.

## Summary

- CRITICAL: 0
- HIGH: 0
- MEDIUM: 1 (unvalidated `due_date` + lexical date comparison in `is_overdue`)
- LOW: 2 (`LIKE` wildcard passthrough in `search_tasks`; unsanitized title
  echoed to terminal)
- INFO: 2

**Verdict**: no CRITICAL or HIGH findings remain. The SQL injection this bug
context targeted (`search_tasks`) is genuinely fixed — the query is
parameterized and no string-built SQL survives anywhere in `src/`, and the
other two changes are security-neutral correctness fixes. The one MEDIUM is a
pre-existing validation gap that Change 2 touched but did not close: `is_overdue`
still trusts the caller to supply a well-formed ISO date and fails open when it
does not. That should be addressed before this is treated as production-ready;
the two LOW findings are hardening and can follow.

*Report-only stage — no code was modified.*
