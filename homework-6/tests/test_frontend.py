import json

import pytest
from fastapi.testclient import TestClient

from frontend import app as frontend_app


@pytest.fixture
def isolated_shared(tmp_path, monkeypatch, valid_transaction):
    shared_dir = tmp_path / "shared"
    results_dir = shared_dir / "results"
    input_path = tmp_path / "sample-transactions.json"
    input_path.write_text(json.dumps([valid_transaction]), encoding="utf-8")

    monkeypatch.setattr(frontend_app, "SHARED_DIR", shared_dir)
    monkeypatch.setattr(frontend_app, "RESULTS_DIR", results_dir)
    monkeypatch.setattr(frontend_app, "INPUT_PATH", input_path)
    return results_dir


@pytest.fixture
def client():
    return TestClient(frontend_app.app)


def test_index_serves_html(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Transaction Pipeline Dashboard" in response.text


def test_summary_empty_before_any_run(client, isolated_shared):
    response = client.get("/api/summary")

    assert response.status_code == 200
    assert response.json()["total_processed"] == 0


def test_results_empty_before_any_run(client, isolated_shared):
    response = client.get("/api/results")

    assert response.status_code == 200
    assert response.json() == []


def test_run_pipeline_then_read_results(client, isolated_shared):
    run_response = client.post("/api/run")
    assert run_response.status_code == 200
    assert run_response.json()["total_processed"] == 1

    results = client.get("/api/results").json()
    assert len(results) == 1
    assert results[0]["transaction_id"] == "TXN100"

    summary = client.get("/api/summary").json()
    assert summary["counts"]["approved"] == 1


def test_get_single_result_found(client, isolated_shared):
    client.post("/api/run")

    response = client.get("/api/results/TXN100")

    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_get_single_result_not_found(client, isolated_shared):
    response = client.get("/api/results/NOPE")

    assert response.status_code == 404
