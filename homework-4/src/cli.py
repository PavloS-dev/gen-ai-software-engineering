"""Command-line entry point for the Task Tracker app.

Usage:
    python -m src.cli add "Write report" --due 2026-08-01 --priority high
    python -m src.cli list [--status todo|in_progress|done]
    python -m src.cli search "report"
    python -m src.cli overdue
"""

from __future__ import annotations

import argparse
import sys

from src.db import get_connection
from src.tasks import add_task, is_overdue, list_tasks, search_tasks


def _print_rows(rows) -> None:
    if not rows:
        print("(no tasks)")
        return
    for row in rows:
        due = row["due_date"] or "-"
        print(f"[{row['id']}] {row['title']} (status={row['status']}, due={due}, priority={row['priority']})")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="task-tracker")
    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Add a new task")
    add_p.add_argument("title")
    add_p.add_argument("--due", dest="due_date", default=None, help="YYYY-MM-DD")
    add_p.add_argument("--priority", default="normal", choices=["low", "normal", "high"])
    add_p.add_argument("--status", default="todo", choices=["todo", "in_progress", "done"])

    list_p = sub.add_parser("list", help="List tasks")
    list_p.add_argument("--status", default=None, choices=["todo", "in_progress", "done"])

    search_p = sub.add_parser("search", help="Search tasks by title keyword")
    search_p.add_argument("keyword")

    sub.add_parser("overdue", help="List tasks that are overdue")

    args = parser.parse_args(argv)
    conn = get_connection()

    if args.command == "add":
        task_id = add_task(conn, args.title, due_date=args.due_date, priority=args.priority, status=args.status)
        print(f"Added task #{task_id}")
    elif args.command == "list":
        _print_rows(list_tasks(conn, status=args.status))
    elif args.command == "search":
        _print_rows(search_tasks(conn, args.keyword))
    elif args.command == "overdue":
        rows = [row for row in list_tasks(conn) if is_overdue(row["due_date"])]
        _print_rows(rows)

    return 0


if __name__ == "__main__":
    sys.exit(main())
