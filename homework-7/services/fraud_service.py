"""Fraud-detection microservice: HTTP wrapper around
`pipeline.fraud_detector.score_fraud_risk`. Scoring logic is untouched.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.fraud_detector import score_fraud_risk  # noqa: E402
from services.common import make_service_app  # noqa: E402

app = make_service_app("fraud_detector")


@app.post("/process")
def process(payload: dict[str, Any]) -> dict[str, Any]:
    """Score the transaction at `payload["context"]["record"]` for fraud risk.

    Returns `{risk_score, risk_level, flagged_for_review, factors}` — no
    `status` key, since fraud scoring alone never finalizes an outcome; that's
    left to whatever compliance/rule step runs after it in the spec.
    """
    record = payload["context"]["record"]
    return score_fraud_risk(record)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8002)
