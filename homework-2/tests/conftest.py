import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base, get_db
from src.main import app


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def valid_ticket_payload(**overrides):
    payload = {
        "customer_id": "cust-1",
        "customer_email": "customer@example.com",
        "customer_name": "Jane Doe",
        "subject": "Cannot access my account",
        "description": "I can't log in with my password, please help urgently.",
        "tags": ["login"],
        "metadata": {"source": "web_form", "browser": "Chrome", "device_type": "desktop"},
    }
    payload.update(overrides)
    return payload


@pytest.fixture()
def ticket_payload():
    return valid_ticket_payload


@pytest.fixture()
def create_ticket(client):
    def _create(**overrides):
        response = client.post("/tickets", json=valid_ticket_payload(**overrides))
        assert response.status_code == 201, response.text
        return response.json()

    return _create
