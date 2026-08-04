"""Core Task Tracker business logic: add, list, search, and overdue checks."""

from __future__ import annotations

import sqlite3
from datetime import date

VALID_STATUSES = ("todo", "in_progress", "done")
VALID_PRIORITIES = ("low", "normal", "high")


def add_task(
    conn: sqlite3.Connection,
    title: str,
    due_date: str | None = None,
    priority: str = "normal",
    status: str = "todo",
) -> int:
    """Insert a new task and return its id."""
    if not title or not title.strip():
        raise ValueError("title must not be empty")
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid status: {status}")
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"invalid priority: {priority}")

    cursor = conn.execute(
        "INSERT INTO tasks (title, status, due_date, priority) VALUES (?, ?, ?, ?)",
        (title.strip(), status, due_date, priority),
    )
    conn.commit()
    return cursor.lastrowid


def list_tasks(conn: sqlite3.Connection, status: str | None = None) -> list[sqlite3.Row]:
    """Return all tasks, optionally filtered to a single status."""
    rows = conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    if status:
        return [row for row in rows if row["status"] == status]
    return rows


def search_tasks(conn: sqlite3.Connection, keyword: str) -> list[sqlite3.Row]:
    """Return tasks whose title contains keyword (case-insensitive substring match)."""
    return conn.execute(
        "SELECT * FROM tasks WHERE title LIKE ?", (f"%{keyword}%",)
    ).fetchall()


def is_overdue(due_date_str: str | None, today: str | None = None) -> bool:
    """Return True if due_date_str is strictly before today (ISO 'YYYY-MM-DD' strings)."""
    if not due_date_str:
        return False
    today_str = today or date.today().isoformat()
    return due_date_str < today_str
