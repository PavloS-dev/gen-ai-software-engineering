"""Simple FastAPI dashboard for the transaction processing pipeline.

Serves a static HTML page plus a tiny JSON API that reads shared/results/ and
can trigger a fresh pipeline run. See research-notes.md (context7 query 1) for
why StaticFiles + plain path operations are combined this way.

Homework 7 change: "Run Pipeline" no longer calls `orchestrator.run_pipeline()`
in-process — it now POSTs to the gateway's `/pipeline/run`, which drives the
same three stages as HTTP microservices per the dynamic spec in
`config/pipeline-spec.json`. Everything downstream of that (reading
`shared/results/`) is unchanged, since the gateway writes the exact same
result-file shape `orchestrator.py` always has.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

GATEWAY_URL = os.environ.get("GATEWAY_URL", "http://127.0.0.1:8080")

SHARED_DIR = PROJECT_ROOT / "shared"
RESULTS_DIR = SHARED_DIR / "results"
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Transaction Pipeline Dashboard")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/summary")
def get_summary() -> dict:
    summary_path = RESULTS_DIR / "_summary.json"
    if not summary_path.exists():
        return {"generated_at": None, "total_processed": 0, "counts": {}, "rejections": []}
    return json.loads(summary_path.read_text(encoding="utf-8"))


@app.get("/api/results")
def get_results() -> list[dict]:
    if not RESULTS_DIR.exists():
        return []
    results = []
    for path in sorted(RESULTS_DIR.glob("*.json")):
        if path.name == "_summary.json":
            continue
        results.append(json.loads(path.read_text(encoding="utf-8")))
    return results


@app.get("/api/results/{transaction_id}")
def get_result(transaction_id: str) -> dict:
    path = RESULTS_DIR / f"{transaction_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"no result for transaction '{transaction_id}'")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/run")
def run_pipeline_endpoint() -> dict:
    try:
        response = httpx.post(f"{GATEWAY_URL}/pipeline/run", timeout=30.0)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"gateway at {GATEWAY_URL} unreachable or failed: {exc}",
        ) from exc
    return response.json()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
