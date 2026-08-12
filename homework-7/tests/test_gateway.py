import json

import httpx
import pytest
from fastapi.testclient import TestClient

from gateway import app as gateway_app
from gateway import pipeline_runner, pipeline_spec

DEFAULT_SPEC = {
    "steps": [
        {"name": "validator", "url": "http://validator", "enabled": True},
        {"name": "fraud_detector", "url": "http://fraud", "enabled": True},
        {"name": "compliance", "url": "http://compliance", "enabled": True},
    ]
}


def _mock_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


# ---- gateway/pipeline_spec.py ----------------------------------------------

def test_validate_spec_rejects_empty_steps():
    with pytest.raises(pipeline_spec.InvalidSpecError, match="non-empty"):
        pipeline_spec.validate_spec({"steps": []})


def test_validate_spec_rejects_duplicate_step_names():
    spec = {"steps": [{"name": "validator", "url": "http://a"}, {"name": "validator", "url": "http://b"}]}
    with pytest.raises(pipeline_spec.InvalidSpecError, match="duplicate"):
        pipeline_spec.validate_spec(spec)


def test_validate_spec_rejects_non_dict_step():
    with pytest.raises(pipeline_spec.InvalidSpecError, match="must be an object"):
        pipeline_spec.validate_spec({"steps": ["not-a-dict"]})


def test_validate_spec_rejects_step_with_non_string_name():
    with pytest.raises(pipeline_spec.InvalidSpecError, match="missing a string 'name'"):
        pipeline_spec.validate_spec({"steps": [{"name": 123, "url": "http://a"}]})


def test_validate_spec_rejects_step_missing_url():
    with pytest.raises(pipeline_spec.InvalidSpecError, match="missing 'url'"):
        pipeline_spec.validate_spec({"steps": [{"name": "validator"}]})


def test_validate_spec_accepts_well_formed_spec():
    pipeline_spec.validate_spec(DEFAULT_SPEC)  # does not raise


def test_load_and_save_spec_roundtrip(tmp_path):
    path = tmp_path / "spec.json"

    pipeline_spec.save_spec(DEFAULT_SPEC, path)
    loaded = pipeline_spec.load_spec(path)

    assert loaded == DEFAULT_SPEC


def test_save_spec_rejects_invalid_spec_without_writing(tmp_path):
    path = tmp_path / "spec.json"

    with pytest.raises(pipeline_spec.InvalidSpecError):
        pipeline_spec.save_spec({"steps": []}, path)

    assert not path.exists()


def test_enabled_steps_filters_disabled_and_defaults_to_enabled():
    spec = {
        "steps": [
            {"name": "a", "url": "http://a", "enabled": True},
            {"name": "b", "url": "http://b", "enabled": False},
            {"name": "c", "url": "http://c"},  # no 'enabled' key -> defaults True
        ]
    }

    names = [s["name"] for s in pipeline_spec.enabled_steps(spec)]

    assert names == ["a", "c"]


# ---- gateway/pipeline_runner.py --------------------------------------------

def test_run_transaction_merges_context_and_takes_final_status_from_last_step():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if "validator" in str(request.url):
            return httpx.Response(200, json={"valid": True, "amount": "1500.00"})
        if "fraud" in str(request.url):
            return httpx.Response(200, json={"risk_score": 10, "risk_level": "low", "flagged_for_review": False})
        return httpx.Response(200, json={"status": "approved", "reason": None})

    client = _mock_client(handler)
    result = pipeline_runner.run_transaction({"transaction_id": "TXN1", "amount": "1500.00"}, DEFAULT_SPEC, client)

    assert result["status"] == "approved"
    assert result["stage_reached"] == "compliance"
    assert result["validator"] == {"valid": True, "amount": "1500.00"}
    assert result["fraud_detector"]["risk_level"] == "low"
    assert result["compliance"] == {"status": "approved", "reason": None}
    assert len(calls) == 3


def test_run_transaction_stops_after_terminal_step():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, json={"valid": False, "reason": "bad", "status": "rejected", "terminal": True})

    client = _mock_client(handler)
    spec = {"steps": [{"name": "validator", "url": "http://validator"}, {"name": "fraud_detector", "url": "http://fraud"}]}

    result = pipeline_runner.run_transaction({"transaction_id": "TXN2"}, spec, client)

    assert result["status"] == "rejected"
    assert result["stage_reached"] == "validator"
    assert len(calls) == 1  # fraud_detector never called


def test_run_transaction_defaults_to_approved_when_no_step_sets_status():
    client = _mock_client(lambda r: httpx.Response(200, json={"risk_score": 0, "risk_level": "low", "flagged_for_review": False}))
    spec = {"steps": [{"name": "fraud_detector", "url": "http://fraud"}]}

    result = pipeline_runner.run_transaction({"transaction_id": "TXN3"}, spec, client)

    assert result["status"] == "approved"
    assert result["reason"] is None


def test_run_transaction_disabled_step_is_skipped():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, json={"valid": True, "amount": "10.00"})

    client = _mock_client(handler)
    spec = {"steps": [{"name": "validator", "url": "http://validator"}, {"name": "compliance", "url": "http://compliance", "enabled": False}]}

    result = pipeline_runner.run_transaction({"transaction_id": "TXN4"}, spec, client)

    assert "compliance" not in result
    assert len(calls) == 1
    assert result["status"] == "approved"


def test_run_transaction_reordered_steps_run_in_spec_order():
    """Steps run in whatever order the spec lists them — proves the pipeline
    is genuinely mixable, not hardcoded to validator->fraud->compliance.
    """
    call_order: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if "compliance" in str(request.url):
            call_order.append("compliance")
            return httpx.Response(200, json={"status": "approved", "reason": None})
        call_order.append("validator")
        return httpx.Response(200, json={"valid": True, "amount": "5.00"})

    client = _mock_client(handler)
    spec = {"steps": [{"name": "compliance", "url": "http://compliance"}, {"name": "validator", "url": "http://validator"}]}

    pipeline_runner.run_transaction({"transaction_id": "TXN5"}, spec, client)

    assert call_order == ["compliance", "validator"]


def test_run_transaction_raises_service_call_error_on_downstream_failure():
    from gateway.client import ServiceCallError

    client = _mock_client(lambda r: httpx.Response(500, text="boom"))
    spec = {"steps": [{"name": "validator", "url": "http://validator"}]}

    with pytest.raises(ServiceCallError):
        pipeline_runner.run_transaction({"transaction_id": "TXN6"}, spec, client)


def test_call_service_wraps_connection_errors():
    from gateway.client import ServiceCallError, call_service

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = _mock_client(handler)

    with pytest.raises(ServiceCallError, match="could not reach"):
        call_service(client, "http://unreachable", {"record": {}})


# ---- gateway/app.py ---------------------------------------------------------

@pytest.fixture
def isolated_gateway(tmp_path, monkeypatch):
    shared_dir = tmp_path / "shared"
    results_dir = shared_dir / "results"
    spec_path = tmp_path / "pipeline-spec.json"
    input_path = tmp_path / "sample-transactions.json"

    spec_path.write_text(json.dumps(DEFAULT_SPEC), encoding="utf-8")

    monkeypatch.setattr(gateway_app, "SHARED_DIR", shared_dir)
    monkeypatch.setattr(gateway_app, "RESULTS_DIR", results_dir)
    monkeypatch.setattr(gateway_app, "AUDIT_LOG_PATH", shared_dir / "audit.log")
    monkeypatch.setattr(gateway_app, "DEFAULT_SPEC_PATH", spec_path)
    monkeypatch.setattr(gateway_app, "DEFAULT_INPUT_PATH", input_path)
    return {"input_path": input_path}


@pytest.fixture
def client():
    return TestClient(gateway_app.app)


def test_health(client):
    assert client.get("/health").json() == {"service": "gateway", "status": "ok"}


def test_get_pipeline_spec_returns_loaded_spec(client, isolated_gateway):
    assert client.get("/pipeline-spec").json() == DEFAULT_SPEC


def test_put_pipeline_spec_persists_and_returns_new_spec(client, isolated_gateway):
    new_spec = {"steps": [{"name": "validator", "url": "http://validator", "enabled": True}]}

    response = client.put("/pipeline-spec", json=new_spec)

    assert response.status_code == 200
    assert response.json() == new_spec
    assert client.get("/pipeline-spec").json() == new_spec


def test_put_pipeline_spec_rejects_invalid_spec(client, isolated_gateway):
    response = client.put("/pipeline-spec", json={"steps": []})

    assert response.status_code == 400
    # the on-disk spec is untouched by a rejected update
    assert client.get("/pipeline-spec").json() == DEFAULT_SPEC


def test_submit_transaction_writes_result_and_summary(client, isolated_gateway, valid_transaction, monkeypatch):
    def fake_call_service(_client, base_url, context):
        if "validator" in base_url:
            return {"valid": True, "amount": context["record"]["amount"]}
        if "fraud" in base_url:
            return {"risk_score": 0, "risk_level": "low", "flagged_for_review": False}
        return {"status": "approved", "reason": None}

    monkeypatch.setattr("gateway.pipeline_runner.call_service", fake_call_service)

    response = client.post("/transactions", json=valid_transaction)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "approved"
    assert body["transaction_id"] == valid_transaction["transaction_id"]

    summary = client.get("/summary").json()
    assert summary["total_processed"] == 1
    assert summary["counts"]["approved"] == 1


def test_submit_transaction_rejection_appears_in_summary(client, isolated_gateway, valid_transaction, monkeypatch):
    def fake_call_service(_client, base_url, context):
        return {"valid": False, "reason": "bad amount", "status": "rejected", "terminal": True}

    monkeypatch.setattr("gateway.pipeline_runner.call_service", fake_call_service)

    client.post("/transactions", json=valid_transaction)
    summary = client.get("/summary").json()

    assert summary["counts"]["rejected"] == 1
    assert summary["rejections"] == [
        {"transaction_id": valid_transaction["transaction_id"], "status": "rejected", "reason": "bad amount"}
    ]


def test_submit_transaction_returns_502_on_service_call_error(client, isolated_gateway, valid_transaction, monkeypatch):
    def raise_error(*args, **kwargs):
        from gateway.client import ServiceCallError

        raise ServiceCallError("downstream unreachable")

    monkeypatch.setattr("gateway.pipeline_runner.call_service", raise_error)

    response = client.post("/transactions", json=valid_transaction)

    assert response.status_code == 502


def test_run_full_pipeline_processes_every_record_in_input_file(client, isolated_gateway, valid_transaction, monkeypatch):
    isolated_gateway["input_path"].write_text(json.dumps([valid_transaction]), encoding="utf-8")

    def fake_call_service(_client, base_url, context):
        if "validator" in base_url:
            return {"valid": True, "amount": context["record"]["amount"]}
        if "fraud" in base_url:
            return {"risk_score": 0, "risk_level": "low", "flagged_for_review": False}
        return {"status": "approved", "reason": None}

    monkeypatch.setattr("gateway.pipeline_runner.call_service", fake_call_service)

    response = client.post("/pipeline/run")

    assert response.status_code == 200
    summary = response.json()
    assert summary["total_processed"] == 1
    assert summary["counts"]["approved"] == 1


def test_run_full_pipeline_returns_502_when_a_service_call_fails(client, isolated_gateway, valid_transaction, monkeypatch):
    isolated_gateway["input_path"].write_text(json.dumps([valid_transaction]), encoding="utf-8")

    def raise_error(*args, **kwargs):
        from gateway.client import ServiceCallError

        raise ServiceCallError("downstream unreachable")

    monkeypatch.setattr("gateway.pipeline_runner.call_service", raise_error)

    response = client.post("/pipeline/run")

    assert response.status_code == 502


def test_get_transaction_returns_persisted_result(client, isolated_gateway, valid_transaction, monkeypatch):
    def fake_call_service(_client, base_url, context):
        if "validator" in base_url:
            return {"valid": True, "amount": context["record"]["amount"]}
        if "fraud" in base_url:
            return {"risk_score": 0, "risk_level": "low", "flagged_for_review": False}
        return {"status": "approved", "reason": None}

    monkeypatch.setattr("gateway.pipeline_runner.call_service", fake_call_service)
    client.post("/transactions", json=valid_transaction)

    response = client.get(f"/transactions/{valid_transaction['transaction_id']}")

    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_get_transaction_not_found(client, isolated_gateway):
    response = client.get("/transactions/NOPE")

    assert response.status_code == 404


def test_get_summary_empty_before_any_run(client, isolated_gateway):
    response = client.get("/summary")

    assert response.status_code == 200
    assert response.json()["total_processed"] == 0
