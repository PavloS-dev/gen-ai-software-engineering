import asyncio
import json
import os
import tempfile

from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base, get_db
from src.main import app


def test_complete_ticket_lifecycle(client, ticket_payload):
    create_response = client.post(
        "/tickets",
        json=ticket_payload(subject="Cannot log in", description="I forgot my password and cannot log in"),
    )
    assert create_response.status_code == 201
    ticket_id = create_response.json()["id"]

    classify_response = client.post(f"/tickets/{ticket_id}/auto-classify")
    assert classify_response.status_code == 200
    assert classify_response.json()["category"] == "account_access"

    update_response = client.put(f"/tickets/{ticket_id}", json={"status": "in_progress", "assigned_to": "agent-7"})
    assert update_response.json()["status"] == "in_progress"

    resolve_response = client.put(f"/tickets/{ticket_id}", json={"status": "resolved"})
    assert resolve_response.json()["resolved_at"] is not None

    delete_response = client.delete(f"/tickets/{ticket_id}")
    assert delete_response.status_code == 204
    assert client.get(f"/tickets/{ticket_id}").status_code == 404


def test_bulk_import_with_auto_classification_verification(client):
    payload = json.dumps(
        [
            {
                "customer_id": "cust-1",
                "customer_email": "a@example.com",
                "customer_name": "A",
                "subject": "Refund needed",
                "description": "I was overcharged on my invoice and need a refund",
            },
            {
                "customer_id": "cust-2",
                "customer_email": "b@example.com",
                "customer_name": "B",
                "subject": "App crashes",
                "description": "The app crashes every time I open it, this is critical",
            },
        ]
    ).encode()
    response = client.post(
        "/tickets/import",
        params={"format": "json", "auto_classify": "true"},
        files={"file": ("bulk.json", payload)},
    )
    body = response.json()
    assert body["successful"] == 2
    categories = {t["category"] for t in body["tickets"]}
    assert categories == {"billing_question", "technical_issue"}
    assert all(t["classification_source"] == "auto" for t in body["tickets"])


def test_combined_filtering_by_category_and_priority(client, create_ticket):
    create_ticket(category="billing_question", priority="urgent")
    create_ticket(category="billing_question", priority="low")
    create_ticket(category="technical_issue", priority="urgent")

    response = client.get("/tickets", params={"category": "billing_question", "priority": "urgent"})
    body = response.json()
    assert len(body) == 1
    assert body[0]["category"] == "billing_question"
    assert body[0]["priority"] == "urgent"


def test_pagination_limits_and_offsets_results(client, create_ticket):
    for i in range(5):
        create_ticket(customer_id=f"cust-{i}")

    first_page = client.get("/tickets", params={"limit": 2, "offset": 0}).json()
    second_page = client.get("/tickets", params={"limit": 2, "offset": 2}).json()
    assert len(first_page) == 2
    assert len(second_page) == 2
    assert {t["id"] for t in first_page}.isdisjoint({t["id"] for t in second_page})


async def test_concurrent_ticket_creation():
    db_path = tempfile.mktemp(suffix=".db")
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False, "timeout": 30})
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        session = TestSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as async_client:
            async def create(i):
                return await async_client.post(
                    "/tickets",
                    json={
                        "customer_id": f"cust-{i}",
                        "customer_email": f"user{i}@example.com",
                        "customer_name": f"User {i}",
                        "subject": f"Ticket {i}",
                        "description": "Concurrent request test description body",
                    },
                )

            responses = await asyncio.gather(*(create(i) for i in range(25)))
            assert all(r.status_code == 201 for r in responses)

            list_response = await async_client.get("/tickets", params={"limit": 100})
            assert len(list_response.json()) == 25
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
        if os.path.exists(db_path):
            os.remove(db_path)
