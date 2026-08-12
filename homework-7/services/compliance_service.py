"""Compliance microservice: HTTP wrapper around
`pipeline.compliance.check_compliance`. Compliance logic is untouched.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.compliance import check_compliance  # noqa: E402
from services.common import make_service_app  # noqa: E402

app = make_service_app("compliance")


@app.post("/process")
def process(payload: dict[str, Any]) -> dict[str, Any]:
    """Run the compliance check for `payload["context"]["record"]`.

    Reads `context["fraud_detector"]` for the prior risk result, but doesn't
    require it — if the spec reorders/omits the fraud step, an absent result
    is treated as "not flagged" rather than raising, so steps stay mixable.
    Returns `{"status": ..., "reason": ...}`, same shape as
    `check_compliance`'s own return value.
    """
    context = payload["context"]
    record = context["record"]
    fraud_result = context.get("fraud_detector") or {}
    return check_compliance(record, fraud_result)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8003)
