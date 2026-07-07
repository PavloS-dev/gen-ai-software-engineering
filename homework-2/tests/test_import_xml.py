import os

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def import_xml(client, filename, **params):
    path = os.path.join(FIXTURES, filename)
    with open(path, "rb") as f:
        return client.post("/tickets/import", params={"format": "xml", **params}, files={"file": (filename, f.read())})


def test_valid_xml_import_succeeds(client):
    response = import_xml(client, "valid_tickets.xml")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["successful"] == 2
    assert body["failed"] == 0


def test_xml_import_with_invalid_rows_reports_errors(client):
    response = import_xml(client, "rows_invalid_tickets.xml")
    body = response.json()
    assert body["total"] == 2
    assert body["successful"] == 0
    assert body["failed"] == 2


def test_xml_import_with_malformed_syntax_returns_400(client):
    response = import_xml(client, "malformed.xml")
    assert response.status_code == 400
    assert "Invalid XML" in response.json()["detail"]


def test_xml_import_with_no_ticket_elements_returns_400(client):
    response = import_xml(client, "empty_tickets.xml")
    assert response.status_code == 400


def test_xml_import_parses_tags_both_nested_and_comma_form(client):
    response = import_xml(client, "valid_tickets.xml")
    tickets = response.json()["tickets"]
    nested_ticket = next(t for t in tickets if t["customer_id"] == "cust-1")
    comma_ticket = next(t for t in tickets if t["customer_id"] == "cust-2")
    assert nested_ticket["tags"] == ["login"]
    assert set(comma_ticket["tags"]) == {"crash", "mobile"}
