import json

import httpx
import pytest
from fastapi.testclient import TestClient

from frontend import app as frontend_app


@pytest.fixture
def isolated_shared(tmp_path, monkeypatch):
    shared_dir = tmp_path / "shared"
    results_dir = shared_dir / "results"
    results_dir.mkdir(parents=True)

    monkeypatch.setattr(frontend_app, "SHARED_DIR", shared_dir)
    monkeypatch.setattr(frontend_app, "RESULTS_DIR", results_dir)
    return results_dir


@pytest.fixture
def client():
    return TestClient(frontend_app.app)


def _fake_response(payload: dict, status_code: int = 200) -> httpx.Response:
    return httpx.Response(status_code, json=payload, request=httpx.Request("POST", "http://gateway/pipeline/run"))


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


def test_results_empty_when_results_dir_does_not_exist_yet(client, tmp_path, monkeypatch):
    monkeypatch.setattr(frontend_app, "RESULTS_DIR", tmp_path / "never-created")

    response = client.get("/api/results")

    assert response.status_code == 200
    assert response.json() == []


def test_summary_returns_persisted_summary_file(client, isolated_shared):
    summary = {"generated_at": "2026-01-01T00:00:00Z", "total_processed": 3, "counts": {"approved": 3}, "rejections": []}
    (isolated_shared / "_summary.json").write_text(json.dumps(summary), encoding="utf-8")

    response = client.get("/api/summary")

    assert response.status_code == 200
    assert response.json() == summary


def test_results_skips_the_summary_file_itself(client, isolated_shared, valid_transaction):
    (isolated_shared / "_summary.json").write_text(json.dumps({"total_processed": 1}), encoding="utf-8")
    (isolated_shared / f"{valid_transaction['transaction_id']}.json").write_text(
        json.dumps({**valid_transaction, "status": "approved"}), encoding="utf-8"
    )

    results = client.get("/api/results").json()

    assert len(results) == 1
    assert results[0]["transaction_id"] == valid_transaction["transaction_id"]


def test_run_pipeline_calls_gateway_and_relays_summary(client, isolated_shared, valid_transaction, monkeypatch):
    """/api/run now delegates to the gateway over HTTP instead of running the
    pipeline in-process — this test stands in for the gateway with a fake
    `httpx.post`, since the gateway itself is exercised in test_gateway.py.
    """
    result_path = isolated_shared / f"{valid_transaction['transaction_id']}.json"
    summary = {"generated_at": "2026-01-01T00:00:00Z", "total_processed": 1, "counts": {"approved": 1}, "rejections": []}

    def fake_post(url, timeout=None):
        assert url == f"{frontend_app.GATEWAY_URL}/pipeline/run"
        result_path.write_text(json.dumps({**valid_transaction, "status": "approved"}), encoding="utf-8")
        return _fake_response(summary)

    monkeypatch.setattr(frontend_app.httpx, "post", fake_post)

    run_response = client.post("/api/run")
    assert run_response.status_code == 200
    assert run_response.json() == summary

    results = client.get("/api/results").json()
    assert len(results) == 1
    assert results[0]["transaction_id"] == valid_transaction["transaction_id"]


def test_run_pipeline_reports_502_when_gateway_unreachable(client, isolated_shared, monkeypatch):
    def fake_post(url, timeout=None):
        raise httpx.ConnectError("connection refused", request=httpx.Request("POST", url))

    monkeypatch.setattr(frontend_app.httpx, "post", fake_post)

    response = client.post("/api/run")

    assert response.status_code == 502
    assert "unreachable" in response.json()["detail"]


def test_get_single_result_found(client, isolated_shared, valid_transaction):
    (isolated_shared / f"{valid_transaction['transaction_id']}.json").write_text(
        json.dumps({**valid_transaction, "status": "approved"}), encoding="utf-8"
    )

    response = client.get(f"/api/results/{valid_transaction['transaction_id']}")

    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_get_single_result_not_found(client, isolated_shared):
    response = client.get("/api/results/NOPE")

    assert response.status_code == 404
