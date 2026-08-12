"""API gateway: the HTTP front door that replaces the old file-drop
orchestrator. Transactions are submitted and results retrieved via REST
calls instead of JSON files landing in `shared/input/`.

The gateway itself holds no pipeline business logic — it loads the dynamic
spec (`gateway/pipeline_spec.py`), walks it (`gateway/pipeline_runner.py`),
and persists results to `shared/results/` in the same shape `orchestrator.py`
always has, so `frontend/` and `mcp/server.py` don't need to change at all.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import httpx
from fastapi import Body, FastAPI, HTTPException

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from gateway.client import ServiceCallError  # noqa: E402
from gateway.pipeline_runner import run_transaction  # noqa: E402
from gateway.pipeline_spec import DEFAULT_SPEC_PATH, InvalidSpecError, load_spec, save_spec  # noqa: E402
from pipeline import audit  # noqa: E402
from pipeline.messages import utc_now_iso  # noqa: E402

SHARED_DIR = PROJECT_ROOT / "shared"
RESULTS_DIR = SHARED_DIR / "results"
AUDIT_LOG_PATH = SHARED_DIR / "audit.log"
DEFAULT_INPUT_PATH = PROJECT_ROOT / "sample-transactions.json"

app = FastAPI(title="Transaction Pipeline Gateway")

# One shared httpx.Client for the gateway's lifetime — connection pooling
# across requests, and the one seam tests replace with a MockTransport-backed
# client (see tests/test_gateway.py) to avoid hitting real sockets.
_client = httpx.Client()


def get_client() -> httpx.Client:
    return _client


def _write_result(result: dict[str, Any]) -> dict[str, Any]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    result = {**result, "processed_at": utc_now_iso()}
    path = RESULTS_DIR / f"{result['transaction_id']}.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    audit.log_event(
        stage=result["stage_reached"],
        transaction_id=result["transaction_id"],
        outcome=result["status"],
        detail=result.get("reason"),
        audit_log_path=AUDIT_LOG_PATH,
    )
    return result


def _build_summary() -> dict[str, Any]:
    results = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(RESULTS_DIR.glob("*.json"))
        if p.name != "_summary.json"
    ]
    counts = {"approved": 0, "requires_review": 0, "rejected": 0}
    rejections = []
    for r in results:
        status = r.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1
        if status in ("rejected", "requires_review"):
            rejections.append({"transaction_id": r["transaction_id"], "status": status, "reason": r.get("reason")})

    summary = {
        "generated_at": utc_now_iso(),
        "total_processed": len(results),
        "counts": counts,
        "rejections": rejections,
    }
    (RESULTS_DIR / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


@app.get("/health")
def health() -> dict:
    return {"service": "gateway", "status": "ok"}


@app.get("/pipeline-spec")
def get_pipeline_spec() -> dict:
    return load_spec(DEFAULT_SPEC_PATH)


@app.put("/pipeline-spec")
def put_pipeline_spec(spec: dict[str, Any] = Body(...)) -> dict:
    """Hot-swap the pipeline spec at runtime — no gateway restart needed.

    This is what makes the spec *dynamic* rather than just configuration
    read once at startup: the very next `/transactions` or `/pipeline/run`
    call picks up the new step order/selection.
    """
    try:
        save_spec(spec, DEFAULT_SPEC_PATH)
    except InvalidSpecError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return load_spec(DEFAULT_SPEC_PATH)


@app.post("/transactions")
def submit_transaction(record: dict[str, Any] = Body(...)) -> dict:
    spec = load_spec(DEFAULT_SPEC_PATH)
    try:
        result = run_transaction(record, spec, get_client())
    except ServiceCallError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    result = _write_result(result)
    _build_summary()
    return result


@app.post("/pipeline/run")
def run_full_pipeline(input_path: str | None = None) -> dict:
    """Load every transaction from `input_path` (default
    `sample-transactions.json`) and run each through the current spec —
    the gateway-backed equivalent of `orchestrator.run_pipeline()`, called by
    `demo.sh` and the frontend's "Run Pipeline" button.
    """
    path = Path(input_path) if input_path else DEFAULT_INPUT_PATH
    with open(path, encoding="utf-8") as f:
        records = json.load(f)

    spec = load_spec(DEFAULT_SPEC_PATH)
    for record in records:
        try:
            result = run_transaction(record, spec, get_client())
        except ServiceCallError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        _write_result(result)

    return _build_summary()


@app.get("/transactions/{transaction_id}")
def get_transaction(transaction_id: str) -> dict:
    path = RESULTS_DIR / f"{transaction_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"no result for transaction '{transaction_id}'")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/summary")
def get_summary() -> dict:
    summary_path = RESULTS_DIR / "_summary.json"
    if not summary_path.exists():
        return {"generated_at": None, "total_processed": 0, "counts": {}, "rejections": []}
    return json.loads(summary_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8080)
