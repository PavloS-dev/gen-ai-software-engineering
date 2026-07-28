# Test Report: context/bugs/001

## Tests Generated

- `tests/test_001_generated.py::test_list_tasks_filters_by_todo_status` — Regression test for status filter fix; verifies `==` operator (vs inverted `!=`) correctly filters tasks to only those matching the requested status. Uses in-memory DB and asserts both count and content match (Fast, Repeatable).

- `tests/test_001_generated.py::test_list_tasks_filters_by_in_progress_status` — Additional coverage for status filter across a different status value ("in_progress"), ensuring the fix generalizes to all VALID_STATUSES (Independent).

- `tests/test_001_generated.py::test_list_tasks_status_filter_returns_empty_when_no_match` — Edge case: status filter with no matching tasks returns empty list, confirming boundary behavior and preventing silent failures when filtering yields no results (Independent).

- `tests/test_001_generated.py::test_is_overdue_with_multiple_days_past` — Boundary test beyond the immediate "yesterday" case; verifies tasks multiple days past due date return True, ensuring `<` comparison is consistent across the range (Repeatable with injected `today=`).

- `tests/test_001_generated.py::test_is_overdue_far_in_future` — Boundary test at the far end; verifies distant future dates are not overdue, confirming the fix doesn't have an upper-bound regression (Repeatable with injected `today=`).

- `tests/test_001_generated.py::test_search_tasks_with_sql_keywords_in_keyword` — SQL injection regression test; verifies that SQL keywords (SELECT, INSERT) embedded in search terms are treated as literal string content, not parsed as SQL (parameterized query prevents this). Uses in-memory DB (Fast, Repeatable).

- `tests/test_001_generated.py::test_search_tasks_with_parentheses_in_keyword` — SQL injection regression test; verifies parentheses in search terms don't break the parameterized query, confirming special characters are safely bound as parameters (Self-validating with explicit count assertion).

- `tests/test_001_generated.py::test_search_tasks_case_insensitive` — Edge case: verifies LIKE search is case-insensitive across different casings of the same keyword, ensuring consistency and covering a subtle search behavior (Fast, Independent).

- `tests/test_001_generated.py::test_search_tasks_with_multiple_matches` — Edge case: search term matching multiple tasks returns all matches in order, confirming the query retrieves the full result set and doesn't truncate or filter unexpectedly (Independent).

- `tests/test_001_generated.py::test_search_tasks_with_single_quote_in_keyword` — SQL injection regression test; verifies single quotes in search terms (common in book titles, possessives) are safely escaped by parameterization and don't cause query syntax errors (Repeatable, Self-validating).

- `tests/test_001_generated.py::test_search_tasks_with_empty_keyword` — Edge case: empty keyword expands to `LIKE %%`, matching all tasks. Confirms boundary behavior at the minimal input and prevents logic errors around string matching (Independent).

## Test Run

- **Command**: `.venv/bin/python -m pytest -q`
- **Result**: `19 passed in 0.02s` — all tests (8 pre-existing + 11 new) pass; no failures.

## FIRST Compliance

✓ **Fast**: All new tests use `get_connection(":memory:")` for in-memory SQLite, avoiding disk I/O, network calls, or `sleep()`.

✓ **Independent**: Each test receives a fresh `conn` fixture yielded from a function-scoped fixture, ensuring no shared state or test-order dependencies. Tests do not rely on previous tests' insertions.

✓ **Repeatable**: Date-dependent tests (`is_overdue`) inject the `today=` parameter explicitly rather than calling `date.today()`, eliminating wall-clock dependence. No randomization or locale/timezone assumptions.

✓ **Self-validating**: Every test ends in one or more `assert` statements that check specific values (length, equality, membership) or boolean conditions. No tests that merely verify "no exception was raised" without asserting the expected result.

✓ **Timely**: Tests are written now, immediately after the fixes are applied and passing, as regression tests to prevent reintroduction of the bugs. They cover only the three changed functions (`list_tasks`, `is_overdue`, `search_tasks`) and their edge cases.
