"""Pre-existing test suite for the Task Tracker app.

Some of these tests document the seeded bugs/vulnerability described in
context/bugs/001/bug-context.md and are expected to FAIL until the pipeline's
Bug Fixer stage applies its fixes -- that is the "before" state. After the
pipeline runs, all tests here must pass -- that is the "after" state.
"""

from __future__ import annotations

import pytest

from src.db import get_connection
from src.tasks import add_task, is_overdue, list_tasks, search_tasks


@pytest.fixture
def conn():
    connection = get_connection(":memory:")
    yield connection
    connection.close()


def test_add_and_list_all_tasks(conn):
    add_task(conn, "Write report")
    add_task(conn, "Review PR", status="done")

    rows = list_tasks(conn)

    assert len(rows) == 2
    assert {row["title"] for row in rows} == {"Write report", "Review PR"}


def test_list_tasks_filters_by_exact_status(conn):
    add_task(conn, "Write report", status="todo")
    add_task(conn, "Review PR", status="done")
    add_task(conn, "Deploy", status="in_progress")

    done_only = list_tasks(conn, status="done")

    assert [row["title"] for row in done_only] == ["Review PR"]


def test_task_due_today_is_not_overdue():
    assert is_overdue("2026-07-28", today="2026-07-28") is False


def test_task_due_yesterday_is_overdue():
    assert is_overdue("2026-07-27", today="2026-07-28") is True


def test_task_due_tomorrow_is_not_overdue():
    assert is_overdue("2026-07-29", today="2026-07-28") is False


def test_task_with_no_due_date_is_not_overdue():
    assert is_overdue(None) is False


def test_search_tasks_finds_matching_title(conn):
    add_task(conn, "Write quarterly report")
    add_task(conn, "Review PR")

    results = search_tasks(conn, "report")

    assert len(results) == 1
    assert results[0]["title"] == "Write quarterly report"


def test_search_tasks_is_not_vulnerable_to_sql_injection(conn):
    add_task(conn, "Write report")
    add_task(conn, "Review PR")

    injected_keyword = "nonexistent' OR '1'='1' --"
    results = search_tasks(conn, injected_keyword)

    assert results == []
