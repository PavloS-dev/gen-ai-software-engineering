"""Standard message envelope passed between pipeline stages via shared/ directories."""

from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    """Current UTC time as an ISO 8601 string with a `Z` suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_message(source_stage: str, target_stage: str, data: dict[str, Any]) -> dict[str, Any]:
    """Wrap `data` in the standard stage-to-stage message envelope.

    Does not mutate `data` — the envelope carries a deep copy.
    """
    return {
        "message_id": str(uuid.uuid4()),
        "timestamp": utc_now_iso(),
        "source_stage": source_stage,
        "target_stage": target_stage,
        "message_type": "transaction",
        "data": copy.deepcopy(data),
    }
