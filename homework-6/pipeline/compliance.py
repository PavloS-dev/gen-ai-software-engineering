"""Compliance stage: restricted-country screening + fraud-review routing."""

from __future__ import annotations

from typing import Any

# Demonstration sanctions-style list — extend as needed. Not a real regulatory list.
RESTRICTED_COUNTRIES = frozenset({"KP", "IR", "SY", "CU"})


def check_compliance(record: dict[str, Any], fraud_result: dict[str, Any]) -> dict[str, Any]:
    """Run the compliance check on a validated, fraud-scored transaction.

    Returns `{"status": "approved" | "requires_review" | "rejected", "reason": str | None}`.
    """
    country = ((record.get("metadata") or {}).get("country") or "").strip().upper()

    if country in RESTRICTED_COUNTRIES:
        return {
            "status": "rejected",
            "reason": f"destination country '{country}' is on the restricted-country list",
        }

    if fraud_result.get("flagged_for_review"):
        return {
            "status": "requires_review",
            "reason": f"flagged for manual fraud review (risk_level={fraud_result.get('risk_level')})",
        }

    return {"status": "approved", "reason": None}
