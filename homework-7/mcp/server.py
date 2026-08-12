"""Custom MCP server (FastMCP) exposing the transaction pipeline's shared/results/
as queryable tools and a summary resource.

Tools are actions Claude calls to perform a lookup; the resource is a URI Claude
can read directly. See research-notes.md (context7 query 2) for the FastMCP
patterns applied here.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

RESULTS_DIR = PROJECT_ROOT / "shared" / "results"

mcp = FastMCP("Pipeline Status Server")


def _load_result(transaction_id: str) -> dict | None:
    path = RESULTS_DIR / f"{transaction_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _load_all_results() -> list[dict]:
    if not RESULTS_DIR.exists():
        return []
    return [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(RESULTS_DIR.glob("*.json"))
        if p.name != "_summary.json"
    ]


@mcp.tool()
def get_transaction_status(transaction_id: str) -> dict:
    """Return the current pipeline status for a single transaction ID."""
    result = _load_result(transaction_id)
    if result is None:
        return {"found": False, "transaction_id": transaction_id, "message": "no result yet — has the pipeline run?"}
    return {
        "found": True,
        "transaction_id": result["transaction_id"],
        "status": result["status"],
        "stage_reached": result.get("stage_reached"),
        "reason": result.get("reason"),
        "processed_at": result.get("processed_at"),
    }


@mcp.tool()
def list_pipeline_results() -> dict:
    """Return a summary of every transaction the pipeline has processed so far."""
    results = _load_all_results()
    counts: dict[str, int] = {}
    for r in results:
        counts[r.get("status", "unknown")] = counts.get(r.get("status", "unknown"), 0) + 1
    return {
        "total": len(results),
        "counts": counts,
        "transactions": [
            {"transaction_id": r["transaction_id"], "status": r["status"], "reason": r.get("reason")}
            for r in results
        ],
    }


@mcp.resource("pipeline://summary")
def pipeline_summary() -> str:
    """Return the latest pipeline run summary (shared/results/_summary.json) as text."""
    summary_path = RESULTS_DIR / "_summary.json"
    if not summary_path.exists():
        return "No pipeline run yet. Run orchestrator.py (or the /run-pipeline skill) first."
    return summary_path.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
