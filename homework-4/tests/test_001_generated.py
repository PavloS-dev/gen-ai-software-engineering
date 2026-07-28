"""Generated tests for bug fix 001: status filter, overdue boundary, and SQL injection."""

from __future__ import annotations

import pytest

from src.db import get_connection
from src.tasks import add_task, is_overdue, list_tasks, search_tasks


@pytest.fixture
def conn():
    """Fresh in-memory connection per test (I, F)."""
    connection = get_connection(":memory:")
    yield connection
    connection.close()


# Tests for list_tasks status filter fix (Change 1)


def test_list_tasks_filters_by_todo_status(conn):
    """Verify status filter works correctly for 'todo' status (regression for == vs !=)."""
    add_task(conn, "Task 1", status="todo")
    add_task(conn, "Task 2", status="done")
    add_task(conn, "Task 3", status="todo")

    result = list_tasks(conn, status="todo")

    assert len(result) == 2
    assert all(row["status"] == "todo" for row in result)
    assert {row["title"] for row in result} == {"Task 1", "Task 3"}


def test_list_tasks_filters_by_in_progress_status(conn):
    """Verify status filter works correctly for 'in_progress' status."""
    add_task(conn, "Task 1", status="todo")
    add_task(conn, "Task 2", status="in_progress")
    add_task(conn, "Task 3", status="done")

    result = list_tasks(conn, status="in_progress")

    assert len(result) == 1
    assert result[0]["status"] == "in_progress"
    assert result[0]["title"] == "Task 2"


def test_list_tasks_status_filter_returns_empty_when_no_match(conn):
    """Verify status filter returns empty list when no tasks match (I)."""
    add_task(conn, "Task 1", status="todo")
    add_task(conn, "Task 2", status="todo")

    result = list_tasks(conn, status="in_progress")

    assert result == []


# Tests for is_overdue boundary fix (Change 2)


def test_is_overdue_with_multiple_days_past(conn=None):
    """Verify tasks several days overdue return True (< vs <=, broader boundary)."""
    assert is_overdue("2026-07-20", today="2026-07-28") is True


def test_is_overdue_far_in_future(conn=None):
    """Verify tasks far in future are not overdue (R, no real date)."""
    assert is_overdue("2099-12-31", today="2026-07-28") is False


# Tests for search_tasks SQL injection fix (Change 3)


def test_search_tasks_with_sql_keywords_in_keyword(conn):
    """Verify SQL keywords in search term are treated as literal text."""
    add_task(conn, "SELECT all tasks")
    add_task(conn, "INSERT new record")
    add_task(conn, "Regular task")

    result = search_tasks(conn, "SELECT")

    assert len(result) == 1
    assert result[0]["title"] == "SELECT all tasks"


def test_search_tasks_with_parentheses_in_keyword(conn):
    """Verify parentheses in search term don't break parameterized query."""
    add_task(conn, "Fix bug (critical)")
    add_task(conn, "Regular task")

    result = search_tasks(conn, "(critical)")

    assert len(result) == 1
    assert result[0]["title"] == "Fix bug (critical)"


def test_search_tasks_case_insensitive(conn):
    """Verify search is case-insensitive (LIKE behavior in SQLite)."""
    add_task(conn, "Write Quarterly Report")
    add_task(conn, "quarterly budget review")

    result = search_tasks(conn, "QUARTERLY")

    assert len(result) == 2


def test_search_tasks_with_multiple_matches(conn):
    """Verify search returns all matching tasks when multiple match."""
    add_task(conn, "Deploy frontend")
    add_task(conn, "Deploy backend")
    add_task(conn, "Deploy database")
    add_task(conn, "Test frontend")

    result = search_tasks(conn, "Deploy")

    assert len(result) == 3
    assert all("Deploy" in row["title"] for row in result)


def test_search_tasks_with_single_quote_in_keyword(conn):
    """Verify single quotes in search term don't break parameterized query."""
    add_task(conn, "O'Reilly book review")
    add_task(conn, "Other books")

    result = search_tasks(conn, "O'Reilly")

    assert len(result) == 1
    assert result[0]["title"] == "O'Reilly book review"


def test_search_tasks_with_empty_keyword(conn):
    """Verify empty keyword matches all tasks (% prefix and suffix match all)."""
    add_task(conn, "Task 1")
    add_task(conn, "Task 2")

    result = search_tasks(conn, "")

    assert len(result) == 2
