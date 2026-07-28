# Verified Research: context/bugs/001

## Verification Summary
- **Result**: PASS
- **Research Quality**: Good

All three reported symptoms are traced to real, currently-present defects in
`src/tasks.py`. Every `file:line` reference in the source research doc was
opened and checked against the live source; all three code snippets match the
current source character-for-character. Zero blocking discrepancies, so the
Bug Planner can act on this document directly.

**Verification method note**: snippet, line-range, and root-cause claims were
verified by reading the actual source. The three "current code returns X"
runtime claims were verified by re-deriving the behaviour from the source by
hand — `pytest` execution was declined by the sandbox in this run, so they are
confirmed analytically rather than observed. Each derivation is shown below and
is unambiguous.

## Verified Claims

| # | Claim | Reference | Status |
|---|---|---|---|
| 1 | `list_tasks` is defined at lines 35–40 | `src/tasks.py:35-40` | Confirmed accurate |
| 2 | Quoted `list_tasks` snippet matches source | `src/tasks.py:35-40` | Confirmed accurate (exact match) |
| 3 | Root cause is `!=` where `==` is required (inverted filter) | `src/tasks.py:39` | Confirmed accurate |
| 4 | `test_list_tasks_filters_by_exact_status` at lines 34–41 | `tests/test_tasks.py:34-41` | Confirmed accurate (name and range both match) |
| 5 | Current code returns `["Write report", "Deploy"]` for `status="done"` | derived from `src/tasks.py:37-39` + `tests/test_tasks.py:35-37` | Confirmed accurate |
| 6 | `is_overdue` is defined at lines 49–54 | `src/tasks.py:49-54` | Confirmed accurate |
| 7 | Quoted `is_overdue` snippet matches source | `src/tasks.py:49-54` | Confirmed accurate (exact match) |
| 8 | Docstring says "strictly before" but implementation uses `<=` | `src/tasks.py:50` vs `src/tasks.py:54` | Confirmed accurate |
| 9 | ISO `YYYY-MM-DD` strings sort lexicographically == chronologically | `src/tasks.py:54` | Confirmed accurate (reasoning re-derived) |
| 10 | `test_task_due_today_is_not_overdue` at lines 44–45 | `tests/test_tasks.py:44-45` | Confirmed accurate (name and range both match) |
| 11 | Current code returns `True` for `is_overdue("2026-07-28", today="2026-07-28")` | derived from `src/tasks.py:51-54` | Confirmed accurate |
| 12 | `search_tasks` is defined at lines 43–46 | `src/tasks.py:43-46` | Confirmed accurate |
| 13 | Quoted `search_tasks` snippet matches source | `src/tasks.py:43-46` | Confirmed accurate (exact match) |
| 14 | Root cause is raw string concatenation instead of a `?` placeholder | `src/tasks.py:45` | Confirmed accurate |
| 15 | Injection walkthrough: `'1'='1'` is always true, `--` comments out the tail, all rows returned | `src/tasks.py:45-46` | Confirmed accurate (query string and parse re-derived) |
| 16 | `test_search_tasks_is_not_vulnerable_to_sql_injection` at lines 70–77 | `tests/test_tasks.py:70-77` | Confirmed accurate (name and range both match) |
| 17 | `src/db.py` and `src/cli.py` do not contribute to any symptom | `src/db.py:1-33`, `src/cli.py:1-64` | Confirmed accurate |
| 18 | "schema, connection setup, and status constants in `src/db.py` and `src/tasks.py:8-9` are correct and unrelated" | `src/db.py:10-18`, `src/tasks.py:8-9` | Confirmed **with caveats** — see Minor D-1 |

### Derivations for the runtime claims (5, 11, 15)

- **Claim 5**: the test seeds `todo` / `done` / `in_progress`
  (`tests/test_tasks.py:35-37`). `SELECT * FROM tasks ORDER BY id`
  (`src/tasks.py:37`) preserves insertion order, and `row["status"] != "done"`
  (`src/tasks.py:39`) keeps rows 1 and 3 → `["Write report", "Deploy"]`, while
  the test asserts `["Review PR"]`. Test fails as claimed.
- **Claim 11**: `due_date_str` is truthy, so line 52 does not return; `today`
  is supplied, so `today_str == "2026-07-28"` (line 53); line 54 evaluates
  `"2026-07-28" <= "2026-07-28"` → `True`, while the test asserts `False`.
  Test fails as claimed.
- **Claim 15**: with `keyword = "nonexistent' OR '1'='1' --"`, line 45 builds
  `SELECT * FROM tasks WHERE title LIKE '%nonexistent' OR '1'='1' --%'`. SQLite
  parses the `WHERE` as `title LIKE '%nonexistent' OR '1'='1'` with `--%'` as a
  line comment. `'1'='1'` is a true literal comparison, so the predicate is
  unconditionally true and every seeded row is returned, while the test asserts
  `[]`. Test fails as claimed. This is a single statement, so `conn.execute`
  accepts it (no multi-statement error masks the injection).

## Discrepancies Found

**D-1 — Minor (cosmetic wording).** `codebase-research.md:75-77` states that
"schema, connection setup, and status constants in `src/db.py` and
`src/tasks.py:8-9` are correct and unrelated." `src/db.py` contains no status
*constants* — it has a schema-level default (`status TEXT NOT NULL DEFAULT
'todo'`, `src/db.py:14`). The status constants live only in `src/tasks.py:8-9`
(`VALID_STATUSES`, `VALID_PRIORITIES`), which is correct as claimed. Read
distributively (schema and connection setup in `db.py`; status constants in
`tasks.py:8-9`) the sentence is accurate; read strictly it misattributes the
constants. Classified **Minor**: it changes nothing about where or how any of
the three fixes should be made, and no fix touches `src/db.py`.

No blocking discrepancies were found. No snippet mismatch, no wrong-file or
wrong-function reference, and no line-number drift in any of the six code and
test ranges cited.

## Research Quality Assessment
- **Level**: Good
- **Reasoning**:
  - **Verified rate**: 17/18 claims confirmed accurate (94.4%), 1 confirmed
    with caveats. Meets the Good threshold of ≥ 90%.
  - **Blocking discrepancies**: 0. All three symptom locations, all three
    snippets, and all three failing-test references resolve exactly to the
    current source, so nothing can send the Bug Planner at the wrong code.
    (Zero blocking is what keeps this out of "Poor".)
  - **Minor discrepancies**: 1 (D-1, cosmetic misattribution of the status
    constants to `src/db.py` in the Unresolved section).
  - **Reference completeness**: Complete. Every factual claim carries a
    concrete `file:line` reference — each symptom cites both its source range
    in `src/tasks.py` and the specific failing test range in
    `tests/test_tasks.py`. There are no unreferenced assertions.
  - **Why not Excellent**: Excellent requires a 100% verified rate; the one
    minor wording discrepancy (D-1) caps this at Good. The distinction is
    presentational only — per the rubric, Good is still safe to plan from
    directly.

## Notes for the Bug Planner

Not discrepancies — two facts confirmed during verification that the fix
should account for:

- `search_tasks`'s docstring promises a **case-insensitive substring match**
  (`src/tasks.py:44`), and `tests/test_tasks.py:60-67` asserts that
  `search_tasks(conn, "report")` still matches `"Write quarterly report"`. The
  parameterized fix must therefore keep `LIKE` semantics — e.g.
  `conn.execute("SELECT * FROM tasks WHERE title LIKE ?", (f"%{keyword}%",))`
  — rather than switching to `=`, or it will break a currently-passing test.
- `src/cli.py:57` consumes `is_overdue` for the `overdue` subcommand. It does
  not cause the bug, but the off-by-one boundary fix in `src/tasks.py:54`
  changes CLI output for tasks due today. No change to `src/cli.py` is needed.

## References

Every location below was opened and checked during verification.

| File / range | Purpose | Outcome |
|---|---|---|
| `context/bugs/001/research/codebase-research.md:1-77` | Source document under verification | Read in full |
| `src/tasks.py:1-55` | Read in full (whole file) | — |
| `src/tasks.py:8-9` | `VALID_STATUSES` / `VALID_PRIORITIES` | Confirmed |
| `src/tasks.py:35-40` | `list_tasks` — Symptom 1 | Confirmed |
| `src/tasks.py:39` | Inverted `!=` filter predicate | Confirmed (root cause) |
| `src/tasks.py:43-46` | `search_tasks` — Symptom 3 | Confirmed |
| `src/tasks.py:44` | Docstring promising case-insensitive substring match | Confirmed (planner note) |
| `src/tasks.py:45` | Raw string concatenation into `LIKE` | Confirmed (root cause) |
| `src/tasks.py:49-54` | `is_overdue` — Symptom 2 | Confirmed |
| `src/tasks.py:50` | Docstring "strictly before today" | Confirmed |
| `src/tasks.py:54` | `<=` where `<` is required | Confirmed (root cause) |
| `tests/test_tasks.py:1-77` | Read in full (whole file) | — |
| `tests/test_tasks.py:34-41` | `test_list_tasks_filters_by_exact_status` | Confirmed |
| `tests/test_tasks.py:44-45` | `test_task_due_today_is_not_overdue` | Confirmed |
| `tests/test_tasks.py:60-67` | `test_search_tasks_finds_matching_title` | Confirmed (planner note) |
| `tests/test_tasks.py:70-77` | `test_search_tasks_is_not_vulnerable_to_sql_injection` | Confirmed |
| `src/db.py:1-33` | Read in full — schema and connection setup | Confirmed not a contributor |
| `src/db.py:10-18` | `SCHEMA` (incl. `DEFAULT 'todo'` at line 14) | Flagged — Minor D-1 |
| `src/cli.py:1-64` | Read in full — argument parsing and dispatch | Confirmed not a contributor |
| `src/cli.py:57` | `overdue` subcommand consuming `is_overdue` | Confirmed (planner note) |
