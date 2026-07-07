import json
import time


def test_create_ticket_is_fast(client, ticket_payload):
    start = time.perf_counter()
    response = client.post("/tickets", json=ticket_payload())
    elapsed = time.perf_counter() - start
    assert response.status_code == 201
    assert elapsed < 0.5


def test_bulk_import_100_records_is_fast(client):
    records = [
        {
            "customer_id": f"cust-{i}",
            "customer_email": f"user{i}@example.com",
            "customer_name": f"User {i}",
            "subject": f"Ticket subject {i}",
            "description": "A sufficiently long description for performance testing purposes",
        }
        for i in range(100)
    ]
    payload = json.dumps(records).encode()

    start = time.perf_counter()
    response = client.post("/tickets/import", params={"format": "json"}, files={"file": ("bulk.json", payload)})
    elapsed = time.perf_counter() - start

    assert response.json()["successful"] == 100
    assert elapsed < 5.0


def test_list_500_tickets_is_fast(client):
    records = [
        {
            "customer_id": f"cust-{i}",
            "customer_email": f"user{i}@example.com",
            "customer_name": f"User {i}",
            "subject": f"Ticket subject {i}",
            "description": "A sufficiently long description for performance testing purposes",
        }
        for i in range(500)
    ]
    payload = json.dumps(records).encode()
    client.post("/tickets/import", params={"format": "json"}, files={"file": ("bulk.json", payload)})

    start = time.perf_counter()
    response = client.get("/tickets", params={"limit": 500})
    elapsed = time.perf_counter() - start

    assert len(response.json()) == 500
    assert elapsed < 1.0


def test_auto_classify_single_ticket_is_fast(client, create_ticket):
    created = create_ticket()

    start = time.perf_counter()
    response = client.post(f"/tickets/{created['id']}/auto-classify")
    elapsed = time.perf_counter() - start

    assert response.status_code == 200
    assert elapsed < 0.2


def test_filtered_query_is_fast(client, create_ticket):
    for i in range(50):
        create_ticket(customer_id=f"cust-{i}", category="billing_question" if i % 2 == 0 else "technical_issue")

    start = time.perf_counter()
    response = client.get("/tickets", params={"category": "billing_question", "limit": 500})
    elapsed = time.perf_counter() - start

    assert len(response.json()) == 25
    assert elapsed < 0.5
