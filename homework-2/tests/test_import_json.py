import json
import os

import pytest

from src.importers import json_importer
from src.importers.common import ImportParseError

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def import_json_file(client, filename, **params):
    path = os.path.join(FIXTURES, filename)
    with open(path, "rb") as f:
        return client.post("/tickets/import", params={"format": "json", **params}, files={"file": (filename, f.read())})


def test_valid_json_import_succeeds(client):
    response = import_json_file(client, "valid_tickets.json")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["successful"] == 2
    assert body["failed"] == 0


def test_json_import_with_invalid_rows_reports_errors(client):
    response = import_json_file(client, "rows_invalid_tickets.json")
    body = response.json()
    assert body["total"] == 2
    assert body["successful"] == 0
    assert body["failed"] == 2


def test_json_import_with_malformed_syntax_returns_400(client):
    response = import_json_file(client, "malformed.json")
    assert response.status_code == 400
    assert "Invalid JSON" in response.json()["detail"]


def test_json_import_preserves_nested_metadata(client):
    response = import_json_file(client, "valid_tickets.json")
    tickets = response.json()["tickets"]
    ticket = next(t for t in tickets if t["customer_id"] == "cust-1")
    assert ticket["metadata"]["source"] == "web_form"
    assert ticket["metadata"]["browser"] == "Chrome"


def test_json_import_accepts_object_with_tickets_key(client):
    wrapped = json.dumps({"tickets": [
        {
            "customer_id": "cust-9",
            "customer_email": "z@example.com",
            "customer_name": "Z",
            "subject": "Question about pricing",
            "description": "How much does the pro plan cost per month?",
        }
    ]}).encode()
    response = client.post("/tickets/import", params={"format": "json"}, files={"file": ("wrapped.json", wrapped)})
    body = response.json()
    assert response.status_code == 200
    assert body["successful"] == 1


def test_json_parser_rejects_non_list_payload():
    with pytest.raises(ImportParseError):
        json_importer.parse(b'{"foo": "bar"}')


def test_json_parser_reports_error_for_non_object_records():
    tickets, errors = json_importer.parse(b'["just a string"]')
    assert tickets == []
    assert errors[0].error == "record is not a JSON object"
