"""Tests for mcp/server.py.

Loaded via importlib under a private module name because the project's
`mcp/` directory shares its name with the installed `mcp` SDK package that
FastMCP depends on — `import mcp.server` would resolve to the SDK instead of
our file. Running the file directly (as the MCP client does) has no such
collision; this only matters for importing it under test.
"""

import importlib.util
import json
from pathlib import Path

import pytest

SERVER_PATH = Path(__file__).resolve().parent.parent / "mcp" / "server.py"


@pytest.fixture
def server_module():
    spec = importlib.util.spec_from_file_location("pipeline_mcp_server_under_test", SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def results_dir(tmp_path, server_module, monkeypatch):
    directory = tmp_path / "results"
    directory.mkdir()
    monkeypatch.setattr(server_module, "RESULTS_DIR", directory)
    return directory


def _write_result(directory: Path, transaction_id: str, **fields):
    payload = {"transaction_id": transaction_id, "status": "approved", "stage_reached": "compliance", **fields}
    (directory / f"{transaction_id}.json").write_text(json.dumps(payload), encoding="utf-8")


def test_get_transaction_status_found(server_module, results_dir):
    _write_result(results_dir, "TXN001", reason=None, processed_at="2026-03-16T10:00:00Z")

    result = server_module.get_transaction_status("TXN001")

    assert result["found"] is True
    assert result["status"] == "approved"


def test_get_transaction_status_not_found(server_module, results_dir):
    result = server_module.get_transaction_status("NOPE")

    assert result["found"] is False


def test_list_pipeline_results_aggregates_counts(server_module, results_dir):
    _write_result(results_dir, "TXN001", status="approved")
    _write_result(results_dir, "TXN002", status="rejected", reason="bad currency")

    result = server_module.list_pipeline_results()

    assert result["total"] == 2
    assert result["counts"] == {"approved": 1, "rejected": 1}


def test_list_pipeline_results_empty_when_no_results_dir(server_module, tmp_path, monkeypatch):
    monkeypatch.setattr(server_module, "RESULTS_DIR", tmp_path / "does-not-exist")

    result = server_module.list_pipeline_results()

    assert result == {"total": 0, "counts": {}, "transactions": []}


def test_pipeline_summary_resource_missing_run(server_module, tmp_path, monkeypatch):
    monkeypatch.setattr(server_module, "RESULTS_DIR", tmp_path / "does-not-exist")

    text = server_module.pipeline_summary()

    assert "No pipeline run yet" in text


def test_pipeline_summary_resource_returns_summary_file(server_module, results_dir):
    summary = {"total_processed": 2, "counts": {"approved": 2}}
    (results_dir / "_summary.json").write_text(json.dumps(summary), encoding="utf-8")

    text = server_module.pipeline_summary()

    assert json.loads(text) == summary
