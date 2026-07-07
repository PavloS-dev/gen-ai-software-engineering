import os

import pytest

from src.importers import csv_importer
from src.importers.common import ImportParseError

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def import_csv(client, filename, **params):
    path = os.path.join(FIXTURES, filename)
    with open(path, "rb") as f:
        return client.post("/tickets/import", params={"format": "csv", **params}, files={"file": (filename, f.read())})


def test_valid_csv_import_succeeds(client):
    response = import_csv(client, "valid_tickets.csv")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["successful"] == 3
    assert body["failed"] == 0


def test_csv_import_with_invalid_rows_reports_errors(client):
    response = import_csv(client, "rows_invalid_tickets.csv")
    body = response.json()
    assert body["total"] == 2
    assert body["successful"] == 0
    assert body["failed"] == 2
    assert body["errors"][0]["index"] == 0


def test_csv_import_missing_required_column_returns_400(client):
    response = import_csv(client, "missing_column_tickets.csv")
    assert response.status_code == 400
    assert "customer_email" in response.json()["detail"]


def test_csv_import_tags_are_parsed_from_comma_separated_column(client):
    response = import_csv(client, "valid_tickets.csv")
    tickets = response.json()["tickets"]
    login_ticket = next(t for t in tickets if t["customer_id"] == "cust-1")
    assert login_ticket["tags"] == ["login"]


def test_csv_import_metadata_columns_are_mapped(client):
    response = import_csv(client, "valid_tickets.csv")
    tickets = response.json()["tickets"]
    ticket = next(t for t in tickets if t["customer_id"] == "cust-1")
    assert ticket["metadata"]["source"] == "web_form"
    assert ticket["metadata"]["browser"] == "Chrome"
    assert ticket["metadata"]["device_type"] == "desktop"


def test_csv_import_with_auto_classify_flag_classifies_each_row(client):
    response = import_csv(client, "valid_tickets.csv", auto_classify="true")
    tickets = response.json()["tickets"]
    assert all(t["classification_source"] == "auto" for t in tickets)


def test_csv_parser_rejects_empty_file():
    with pytest.raises(ImportParseError):
        csv_importer.parse(b"")
