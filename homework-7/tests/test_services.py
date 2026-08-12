import json

from fastapi.testclient import TestClient

from services.validator_service import app as validator_app
from services.fraud_service import app as fraud_app
from services.compliance_service import app as compliance_app
from services import rule_engine_service
from services.rule_engine_service import app as rule_engine_app


# Validator Service Tests

def test_validator_health():
    client = TestClient(validator_app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"service": "validator", "status": "ok"}


def test_validator_process_valid_transaction(valid_transaction):
    client = TestClient(validator_app)
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["amount"] == "1500.00"
    assert "status" not in data


def test_validator_process_missing_amount(valid_transaction):
    client = TestClient(validator_app)
    del valid_transaction["amount"]
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert "amount" in data["reason"]
    assert data["status"] == "rejected"
    assert data["terminal"] is True


def test_validator_process_negative_amount(valid_transaction):
    client = TestClient(validator_app)
    valid_transaction["amount"] = "-500.00"
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert "positive" in data["reason"]
    assert data["status"] == "rejected"


def test_validator_process_invalid_currency(valid_transaction):
    client = TestClient(validator_app)
    valid_transaction["currency"] = "INVALID"
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert "currency" in data["reason"]
    assert data["status"] == "rejected"


def test_validator_process_missing_transaction_id(valid_transaction):
    client = TestClient(validator_app)
    del valid_transaction["transaction_id"]
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert "transaction_id" in data["reason"]
    assert data["status"] == "rejected"


# Fraud Service Tests

def test_fraud_health():
    client = TestClient(fraud_app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"service": "fraud_detector", "status": "ok"}


def test_fraud_process_low_risk_transaction(valid_transaction):
    client = TestClient(fraud_app)
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] == 0
    assert data["risk_level"] == "low"
    assert data["flagged_for_review"] is False
    assert data["factors"] == []
    assert "status" not in data


def test_fraud_process_high_value_transaction(valid_transaction):
    client = TestClient(fraud_app)
    valid_transaction["amount"] = "25000.00"
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert "high_value" in data["factors"]
    assert data["risk_score"] >= 40
    assert data["flagged_for_review"] is True


def test_fraud_process_unusual_timing(valid_transaction):
    client = TestClient(fraud_app)
    valid_transaction["timestamp"] = "2026-03-16T02:47:00Z"
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert "unusual_timing" in data["factors"]
    assert data["risk_score"] == 25
    assert data["risk_level"] == "low"


# Compliance Service Tests

def test_compliance_health():
    client = TestClient(compliance_app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"service": "compliance", "status": "ok"}


def test_compliance_process_approved_transaction(valid_transaction):
    client = TestClient(compliance_app)
    payload = {
        "context": {
            "record": valid_transaction,
            "fraud_detector": {"flagged_for_review": False, "risk_level": "low"},
        }
    }

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "approved"
    assert data["reason"] is None


def test_compliance_process_restricted_country(valid_transaction):
    client = TestClient(compliance_app)
    valid_transaction["metadata"]["country"] = "KP"
    payload = {
        "context": {
            "record": valid_transaction,
            "fraud_detector": {},
        }
    }

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "rejected"
    assert "KP" in data["reason"]
    assert "restricted" in data["reason"]


def test_compliance_process_flagged_for_fraud_review(valid_transaction):
    client = TestClient(compliance_app)
    payload = {
        "context": {
            "record": valid_transaction,
            "fraud_detector": {
                "flagged_for_review": True,
                "risk_level": "high",
                "risk_score": 75,
            },
        }
    }

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "requires_review"
    assert "fraud" in data["reason"].lower()


def test_compliance_process_missing_fraud_detector_key(valid_transaction):
    client = TestClient(compliance_app)
    payload = {"context": {"record": valid_transaction}}

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "approved"
    assert data["reason"] is None


def test_compliance_process_iran_restricted_country(valid_transaction):
    client = TestClient(compliance_app)
    valid_transaction["metadata"]["country"] = "IR"
    payload = {
        "context": {
            "record": valid_transaction,
            "fraud_detector": {},
        }
    }

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "rejected"
    assert "IR" in data["reason"]


def test_compliance_process_allowed_country_approved(valid_transaction):
    client = TestClient(compliance_app)
    valid_transaction["metadata"]["country"] = "DE"
    payload = {
        "context": {
            "record": valid_transaction,
            "fraud_detector": {"flagged_for_review": False},
        }
    }

    response = client.post("/process", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "approved"


# Rule Engine Service Tests

def test_rule_engine_health():
    client = TestClient(rule_engine_app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"service": "rule_engine", "status": "ok"}


def test_rule_engine_process_reads_rules_from_configured_path(tmp_path, monkeypatch):
    rules_path = tmp_path / "rules.json"
    rules_path.write_text(
        json.dumps({"rules": [{"id": "big", "if": {"field": "record.amount", "op": ">=", "value": "50000"}, "then": {"action": "annotate"}}]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(rule_engine_service, "RULES_PATH", rules_path)
    client = TestClient(rule_engine_app)

    response = client.post("/process", json={"context": {"record": {"amount": "75000.00"}}})

    assert response.status_code == 200
    assert response.json() == {"triggered": ["big"]}


def test_rule_engine_process_no_rules_triggered(tmp_path, monkeypatch):
    rules_path = tmp_path / "rules.json"
    rules_path.write_text(
        json.dumps({"rules": [{"id": "big", "if": {"field": "record.amount", "op": ">=", "value": "50000"}, "then": {"action": "annotate"}}]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(rule_engine_service, "RULES_PATH", rules_path)
    client = TestClient(rule_engine_app)

    response = client.post("/process", json={"context": {"record": {"amount": "10.00"}}})

    assert response.status_code == 200
    assert response.json() == {"triggered": []}
