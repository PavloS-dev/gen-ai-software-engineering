"""Audit trail logging.

Every stage reports outcomes through `log_event` so the audit log has one
consistent shape. PII (account numbers, names, free-text descriptions) must
never be passed in as `detail` — only stage decisions and reasons belong here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pipeline.messages import utc_now_iso

DEFAULT_AUDIT_LOG = Path("shared") / "audit.log"


def log_event(
    stage: str,
    transaction_id: str,
    outcome: str,
    detail: str | None = None,
    audit_log_path: Path = DEFAULT_AUDIT_LOG,
) -> dict[str, Any]:
    """Append one structured audit entry and return it.

    `audit_log_path`'s parent directory is created if missing.
    """
    entry = {
        "timestamp": utc_now_iso(),
        "stage": stage,
        "transaction_id": transaction_id,
        "outcome": outcome,
    }
    if detail:
        entry["detail"] = detail

    audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    return entry
