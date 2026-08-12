"""Validation stage: required fields, positive Decimal amount, ISO 4217 currency."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from typing import Any

from pipeline.currency import is_valid_currency

REQUIRED_FIELDS = (
    "transaction_id",
    "timestamp",
    "source_account",
    "destination_account",
    "amount",
    "currency",
    "transaction_type",
)


def validate_transaction(record: dict[str, Any]) -> dict[str, Any]:
    """Validate a raw transaction record.

    Returns `{"valid": True, "amount": Decimal}` on success, or
    `{"valid": False, "reason": str}` on failure. Never raises for malformed
    input — validation failures are data, not exceptions.
    """
    for field in REQUIRED_FIELDS:
        value = record.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            return {"valid": False, "reason": f"missing required field: {field}"}

    amount_raw = record["amount"]
    try:
        amount = Decimal(str(amount_raw))
    except (InvalidOperation, ValueError):
        return {"valid": False, "reason": f"amount is not a valid decimal: {amount_raw!r}"}

    if amount <= 0:
        return {"valid": False, "reason": f"amount must be positive, got {amount}"}

    currency = record["currency"]
    if not is_valid_currency(currency):
        return {"valid": False, "reason": f"unsupported currency code: {currency!r}"}

    return {"valid": True, "amount": amount}


def _run_dry_run(input_path: str) -> int:
    with open(input_path, encoding="utf-8") as f:
        records = json.load(f)

    rows = []
    for record in records:
        result = validate_transaction(record)
        rows.append(
            {
                "transaction_id": record.get("transaction_id", "?"),
                "valid": result["valid"],
                "reason": result.get("reason", ""),
            }
        )

    valid_count = sum(1 for row in rows if row["valid"])
    invalid_count = len(rows) - valid_count

    print(f"Total: {len(rows)}  Valid: {valid_count}  Invalid: {invalid_count}\n")
    print(f"{'transaction_id':<15} {'valid':<7} reason")
    print("-" * 60)
    for row in rows:
        print(f"{row['transaction_id']:<15} {str(row['valid']):<7} {row['reason']}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate transactions without running the full pipeline")
    parser.add_argument("--input", default="sample-transactions.json", help="Path to the transactions JSON file")
    parser.add_argument("--dry-run", action="store_true", help="Report validity only; write nothing to disk")
    args = parser.parse_args()

    if not args.dry_run:
        print("Only --dry-run mode is supported by this CLI; use orchestrator.py to run the full pipeline.")
        return 1

    return _run_dry_run(args.input)


if __name__ == "__main__":
    sys.exit(main())
