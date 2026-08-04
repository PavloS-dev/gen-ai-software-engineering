def test_create_ticket_returns_201(client, ticket_payload):
    response = client.post("/tickets", json=ticket_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["status"] == "new"
    assert body["category"] == "other"
    assert body["priority"] == "medium"


def test_create_ticket_with_invalid_payload_returns_422(client, ticket_payload):
    response = client.post("/tickets", json=ticket_payload(customer_email="not-an-email"))
    assert response.status_code == 422


def test_create_ticket_with_auto_classify_runs_classification(client, ticket_payload):
    response = client.post(
        "/tickets",
        params={"auto_classify": "true"},
        json=ticket_payload(subject="Cannot log in", description="I forgot my password and cannot log in"),
    )
    body = response.json()
    assert response.status_code == 201
    assert body["category"] == "account_access"
    assert body["classification_source"] == "auto"
    assert body["classification_confidence"] is not None


def test_get_ticket_by_id(client, create_ticket):
    created = create_ticket()
    response = client.get(f"/tickets/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_ticket_not_found_returns_404(client):
    response = client.get("/tickets/does-not-exist")
    assert response.status_code == 404


def test_list_tickets_returns_created_tickets(client, create_ticket):
    create_ticket(customer_id="cust-a")
    create_ticket(customer_id="cust-b")
    response = client.get("/tickets")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_tickets_filters_by_category(client, create_ticket):
    create_ticket(category="billing_question")
    create_ticket(category="technical_issue")
    response = client.get("/tickets", params={"category": "billing_question"})
    body = response.json()
    assert len(body) == 1
    assert body[0]["category"] == "billing_question"


def test_list_tickets_filters_by_priority(client, create_ticket):
    create_ticket(priority="urgent")
    create_ticket(priority="low")
    response = client.get("/tickets", params={"priority": "urgent"})
    body = response.json()
    assert len(body) == 1
    assert body[0]["priority"] == "urgent"


def test_update_ticket_changes_fields(client, create_ticket):
    created = create_ticket()
    response = client.put(f"/tickets/{created['id']}", json={"subject": "Updated subject", "assigned_to": "agent-1"})
    assert response.status_code == 200
    body = response.json()
    assert body["subject"] == "Updated subject"
    assert body["assigned_to"] == "agent-1"


def test_update_nonexistent_ticket_returns_404(client):
    response = client.put("/tickets/does-not-exist", json={"subject": "New"})
    assert response.status_code == 404


def test_update_status_to_resolved_sets_resolved_at(client, create_ticket):
    created = create_ticket()
    assert created["resolved_at"] is None
    response = client.put(f"/tickets/{created['id']}", json={"status": "resolved"})
    body = response.json()
    assert body["status"] == "resolved"
    assert body["resolved_at"] is not None


def test_delete_ticket_removes_it(client, create_ticket):
    created = create_ticket()
    response = client.delete(f"/tickets/{created['id']}")
    assert response.status_code == 204
    response = client.get(f"/tickets/{created['id']}")
    assert response.status_code == 404


def test_delete_nonexistent_ticket_returns_404(client):
    response = client.delete("/tickets/does-not-exist")
    assert response.status_code == 404


def test_list_tickets_filters_by_status(client, create_ticket):
    create_ticket(customer_id="cust-a")
    resolved = create_ticket(customer_id="cust-b")
    client.put(f"/tickets/{resolved['id']}", json={"status": "resolved"})

    response = client.get("/tickets", params={"status": "resolved"})
    body = response.json()
    assert len(body) == 1
    assert body[0]["id"] == resolved["id"]


def test_list_tickets_filters_by_customer_id(client, create_ticket):
    create_ticket(customer_id="cust-a")
    create_ticket(customer_id="cust-b")

    response = client.get("/tickets", params={"customer_id": "cust-a"})
    body = response.json()
    assert len(body) == 1
    assert body[0]["customer_id"] == "cust-a"


def test_list_tickets_filters_by_tag(client, create_ticket):
    create_ticket(tags=["urgent-review"])
    create_ticket(tags=["other-tag"])

    response = client.get("/tickets", params={"tag": "urgent-review"})
    body = response.json()
    assert len(body) == 1
    assert body[0]["tags"] == ["urgent-review"]


def test_list_tickets_filters_by_date_range(client, create_ticket):
    created = create_ticket()
    created_date = created["created_at"][:10]

    response = client.get("/tickets", params={"date_from": created_date, "date_to": created_date})
    assert len(response.json()) == 1

    response = client.get("/tickets", params={"date_from": "2099-01-01"})
    assert len(response.json()) == 0


def test_update_ticket_metadata(client, create_ticket):
    created = create_ticket()
    response = client.put(
        f"/tickets/{created['id']}",
        json={"metadata": {"source": "chat", "browser": "Firefox", "device_type": "tablet"}},
    )
    body = response.json()
    assert body["metadata"] == {"source": "chat", "browser": "Firefox", "device_type": "tablet"}


def test_manual_category_update_marks_classification_source_manual(client, create_ticket):
    created = create_ticket()
    response = client.put(f"/tickets/{created['id']}", json={"category": "billing_question"})
    body = response.json()
    assert body["category"] == "billing_question"
    assert body["classification_source"] == "manual"
