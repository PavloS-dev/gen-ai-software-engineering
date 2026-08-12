"""Orchestrator: drives transactions through validator -> fraud_detector -> compliance
over the file-based shared/ protocol described in specification.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from pipeline import audit
from pipeline.compliance import check_compliance
from pipeline.fraud_detector import score_fraud_risk
from pipeline.messages import build_message, utc_now_iso
from pipeline.validator import validate_transaction

DEFAULT_INPUT_PATH = Path("sample-transactions.json")
DEFAULT_BASE_DIR = Path("shared")

SUBDIRS = ("input", "processing", "output", "results")


def setup_directories(base_dir: Path) -> dict[str, Path]:
    """Create (if missing) and return the shared/{input,processing,output,results} paths."""
    dirs = {name: base_dir / name for name in SUBDIRS}
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs


def _load_queue(dir_path: Path, target_stage: str | None = None) -> list[tuple[Path, dict[str, Any]]]:
    """Return (path, message) pairs for every *.json file in dir_path, optionally
    filtered to messages addressed to `target_stage`.
    """
    queue = []
    for path in sorted(dir_path.glob("*.json")):
        message = json.loads(path.read_text(encoding="utf-8"))
        if target_stage is None or message.get("target_stage") == target_stage:
            queue.append((path, message))
    return queue


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _seed_input(records: list[dict[str, Any]], dirs: dict[str, Path]) -> None:
    for record in records:
        message = build_message("orchestrator", "validator", record)
        _write_json(dirs["input"] / f"{record['transaction_id']}.json", message)


def _finalize(dirs: dict[str, Path], transaction_id: str, result: dict[str, Any], audit_log_path: Path) -> None:
    result["processed_at"] = utc_now_iso()
    _write_json(dirs["results"] / f"{transaction_id}.json", result)
    audit.log_event(
        stage=result["stage_reached"],
        transaction_id=transaction_id,
        outcome=result["status"],
        detail=result.get("reason"),
        audit_log_path=audit_log_path,
    )


def _run_validation_stage(dirs: dict[str, Path], audit_log_path: Path) -> None:
    for path, message in _load_queue(dirs["input"]):
        processing_path = dirs["processing"] / path.name
        path.rename(processing_path)
        data = message["data"]

        result = validate_transaction(data)
        if not result["valid"]:
            _finalize(
                dirs,
                data["transaction_id"],
                {**data, "status": "rejected", "stage_reached": "validator", "reason": result["reason"]},
                audit_log_path,
            )
        else:
            data["amount"] = str(result["amount"])
            next_message = build_message("validator", "fraud_detector", data)
            _write_json(dirs["output"] / path.name, next_message)
            audit.log_event("validator", data["transaction_id"], "validated", audit_log_path=audit_log_path)

        processing_path.unlink()


def _run_fraud_stage(dirs: dict[str, Path], audit_log_path: Path) -> None:
    for path, message in _load_queue(dirs["output"], target_stage="fraud_detector"):
        processing_path = dirs["processing"] / path.name
        path.rename(processing_path)
        data = message["data"]

        fraud_result = score_fraud_risk(data)
        data["fraud"] = fraud_result
        next_message = build_message("fraud_detector", "compliance", data)
        _write_json(dirs["output"] / path.name, next_message)
        audit.log_event(
            "fraud_detector",
            data["transaction_id"],
            fraud_result["risk_level"],
            detail=f"risk_score={fraud_result['risk_score']}",
            audit_log_path=audit_log_path,
        )

        processing_path.unlink()


def _run_compliance_stage(dirs: dict[str, Path], audit_log_path: Path) -> None:
    for path, message in _load_queue(dirs["output"], target_stage="compliance"):
        processing_path = dirs["processing"] / path.name
        path.rename(processing_path)
        data = message["data"]

        compliance_result = check_compliance(data, data["fraud"])
        data["compliance"] = compliance_result
        _finalize(
            dirs,
            data["transaction_id"],
            {**data, "status": compliance_result["status"], "stage_reached": "compliance", "reason": compliance_result["reason"]},
            audit_log_path,
        )

        processing_path.unlink()
        path.unlink(missing_ok=True)


def _build_summary(dirs: dict[str, Path]) -> dict[str, Any]:
    results = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(dirs["results"].glob("*.json"))
        if p.name != "_summary.json"
    ]

    counts = {"approved": 0, "requires_review": 0, "rejected": 0}
    rejections = []
    for r in results:
        status = r.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1
        if status in ("rejected", "requires_review"):
            rejections.append(
                {"transaction_id": r["transaction_id"], "status": status, "reason": r.get("reason")}
            )

    return {
        "generated_at": utc_now_iso(),
        "total_processed": len(results),
        "counts": counts,
        "rejections": rejections,
    }


def run_pipeline(input_path: Path = DEFAULT_INPUT_PATH, base_dir: Path = DEFAULT_BASE_DIR) -> dict[str, Any]:
    """Run all transactions in `input_path` through the full pipeline.

    `base_dir` is overridable so tests can point it at a temp directory instead
    of the repo's real `shared/`.
    """
    dirs = setup_directories(base_dir)
    audit_log_path = base_dir / "audit.log"

    with open(input_path, encoding="utf-8") as f:
        records = json.load(f)

    _seed_input(records, dirs)
    _run_validation_stage(dirs, audit_log_path)
    _run_fraud_stage(dirs, audit_log_path)
    _run_compliance_stage(dirs, audit_log_path)

    summary = _build_summary(dirs)
    _write_json(dirs["results"] / "_summary.json", summary)
    return summary


def main() -> int:
    summary = run_pipeline()
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
