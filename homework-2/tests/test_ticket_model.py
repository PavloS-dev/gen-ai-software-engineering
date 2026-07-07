import pytest
from pydantic import ValidationError

from src.schemas import TicketCreate

BASE = {
    "customer_id": "cust-1",
    "customer_email": "jane@example.com",
    "customer_name": "Jane Doe",
    "subject": "Cannot access my account",
    "description": "I can't log in with my password, please help.",
}


def make(**overrides):
    payload = dict(BASE)
    payload.update(overrides)
    return payload


def test_valid_ticket_passes():
    ticket = TicketCreate.model_validate(make())
    assert ticket.customer_email == "jane@example.com"
    assert ticket.status.value == "new"


def test_invalid_email_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(customer_email="not-an-email"))


def test_subject_too_long_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(subject="x" * 201))


def test_subject_empty_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(subject=""))


def test_description_too_short_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(description="short"))


def test_description_too_long_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(description="x" * 2001))


def test_invalid_category_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(category="not_a_category"))


def test_invalid_priority_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(priority="not_a_priority"))


def test_invalid_status_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(status="not_a_status"))


def test_invalid_metadata_device_type_rejected():
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(make(metadata={"device_type": "smart_fridge"}))


def test_tags_default_to_empty_list():
    ticket = TicketCreate.model_validate(make())
    assert ticket.tags == []
