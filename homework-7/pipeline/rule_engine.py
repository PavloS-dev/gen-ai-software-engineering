"""Declarative rule evaluation — the pure logic behind the `rule_engine`
microservice, kept alongside the other stages in `pipeline/` and following
the same convention as `validator.py`/`fraud_detector.py`/`compliance.py`:
a plain function that takes a dict and returns a dict, no filesystem or
network access, fully unit-testable on its own.

Rules are condition/action pairs loaded from `config/rules.json`. New
business logic is added by editing that JSON file — no code change needed:

    {"id": "...", "if": {"field": "record.amount", "op": ">=", "value": "50000"},
     "then": {"action": "annotate" | "override_status", ...}}

`field` is a dotted path into the pipeline context that the gateway builds up
as it calls each stage (e.g. `"record.amount"`, `"fraud_detector.risk_level"`).
"""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

_OPS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
}


def load_rules(path: Path) -> list[dict[str, Any]]:
    """Load the declarative rule list from a `config/rules.json`-shaped file."""
    return json.loads(path.read_text(encoding="utf-8")).get("rules", [])


def _get_path(context: dict[str, Any], dotted_path: str) -> Any:
    """Look up a dotted path (e.g. `"record.amount"`) in `context`.

    Returns `None` for any missing key along the way — a rule whose field
    isn't present (e.g. because the pipeline spec disabled or reordered the
    stage it depends on) simply doesn't apply, instead of raising. That's
    what keeps rules safe to use with an arbitrarily mixed step list.
    """
    value: Any = context
    for part in dotted_path.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _coerce_for_comparison(actual: Any, expected: Any) -> tuple[Any, Any]:
    """Compare as `Decimal` when both sides look numeric (so `"9999.99" >=
    "10000"` compares correctly instead of as strings), otherwise compare
    as-is. Mirrors `pipeline/validator.py`'s "parse from the original
    string" convention — never through `float`.
    """
    try:
        return Decimal(str(actual)), Decimal(str(expected))
    except (InvalidOperation, ValueError, TypeError):
        return actual, expected


def evaluate_rules(context: dict[str, Any], rules: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate every rule against `context`, in order.

    Returns `{"triggered": [rule_id, ...]}`, plus `status`/`reason` if any
    triggered rule's action is `override_status` (the last one to match
    wins — later rules can override an earlier rule's verdict, same as later
    pipeline stages can override an earlier stage's outcome).
    """
    triggered: list[str] = []
    override: dict[str, Any] = {}

    for rule in rules:
        condition = rule["if"]
        actual = _get_path(context, condition["field"])
        if actual is None:
            continue

        a, b = _coerce_for_comparison(actual, condition["value"])
        if not _OPS[condition["op"]](a, b):
            continue

        triggered.append(rule["id"])
        action = rule["then"]
        if action.get("action") == "override_status":
            override = {
                "status": action["status"],
                "reason": action.get("reason", f"custom rule '{rule['id']}' triggered"),
            }

    result: dict[str, Any] = {"triggered": triggered}
    result.update(override)
    return result
