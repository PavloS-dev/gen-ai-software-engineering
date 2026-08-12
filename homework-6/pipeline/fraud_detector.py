"""Fraud detection stage: risk-scores an already-validated transaction."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pipeline.currency import home_countries_for

HIGH_VALUE_THRESHOLD = Decimal("10000")
UNUSUAL_HOUR_START = 0
UNUSUAL_HOUR_END = 5  # inclusive: 00:00-05:59 UTC counts as unusual timing

HIGH_VALUE_POINTS = 40
UNUSUAL_TIMING_POINTS = 25
CROSS_BORDER_POINTS = 20

RISK_LEVEL_HIGH = 60
RISK_LEVEL_MEDIUM = 30


def _is_high_value(amount: Decimal) -> bool:
    return amount >= HIGH_VALUE_THRESHOLD


def _is_unusual_timing(timestamp: str) -> bool:
    try:
        cleaned = timestamp.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
    except ValueError:
        return False
    return UNUSUAL_HOUR_START <= dt.hour <= UNUSUAL_HOUR_END


def _is_cross_border(currency: str, metadata: dict[str, Any]) -> bool:
    country = (metadata or {}).get("country")
    if not country:
        return False
    home_countries = home_countries_for(currency)
    if not home_countries:
        return False
    return country.strip().upper() not in home_countries


def score_fraud_risk(record: dict[str, Any]) -> dict[str, Any]:
    """Score a validated transaction for fraud risk.

    `record` is expected to already have a valid `amount`, `currency`, and
    `timestamp` (i.e. it has passed `validate_transaction`).
    """
    amount = Decimal(str(record["amount"]))
    currency = record["currency"]
    metadata = record.get("metadata") or {}

    factors: list[str] = []
    score = 0

    if _is_high_value(amount):
        score += HIGH_VALUE_POINTS
        factors.append("high_value")

    if _is_unusual_timing(record.get("timestamp", "")):
        score += UNUSUAL_TIMING_POINTS
        factors.append("unusual_timing")

    if _is_cross_border(currency, metadata):
        score += CROSS_BORDER_POINTS
        factors.append("cross_border")

    score = min(score, 100)

    if score >= RISK_LEVEL_HIGH:
        risk_level = "high"
    elif score >= RISK_LEVEL_MEDIUM:
        risk_level = "medium"
    else:
        risk_level = "low"

    flagged_for_review = _is_high_value(amount) or risk_level == "high"

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "flagged_for_review": flagged_for_review,
        "factors": factors,
    }
