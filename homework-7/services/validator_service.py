"""Validator microservice: HTTP wrapper around `pipeline.validator.validate_transaction`.

The validation logic itself is untouched — this module only adds the HTTP
boundary (JSON in, JSON out) that turns the existing pure function into one of
the pipeline's independently-deployable stages.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.validator import validate_transaction  # noqa: E402
from services.common import make_service_app  # noqa: E402

app = make_service_app("validator")


@app.post("/process")
def process(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate the transaction found at `payload["context"]["record"]`.

    Returns `{"valid": bool, "reason"?: str, "amount"?: str, "status"?: "rejected"}`.
    `status` is only set on rejection — the gateway's rule engine treats a
    step response with no `status` as "not yet decided," so a valid record
    simply flows on to whatever step comes next in the configured spec.
    """
    record = payload["context"]["record"]
    result = validate_transaction(record)

    if not result["valid"]:
        return {"valid": False, "reason": result["reason"], "status": "rejected", "terminal": True}

    # `amount` comes back as a Decimal; the JSON boundary only ever carries
    # the string form (same convention as orchestrator.py's file-based hop).
    return {"valid": True, "amount": str(result["amount"])}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
