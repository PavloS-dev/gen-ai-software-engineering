import uuid
from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.orm import ClassificationLog, Ticket, utcnow
from src.schemas import (
    ClassificationResult,
    Status,
    TicketCreate,
    TicketMetadata,
    TicketResponse,
    TicketUpdate,
)

RESOLVED_STATUSES = {Status.resolved.value, Status.closed.value}


def to_schema(ticket: Ticket) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        customer_id=ticket.customer_id,
        customer_email=ticket.customer_email,
        customer_name=ticket.customer_name,
        subject=ticket.subject,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        resolved_at=ticket.resolved_at,
        assigned_to=ticket.assigned_to,
        tags=ticket.tags or [],
        metadata=TicketMetadata(
            source=ticket.meta_source,
            browser=ticket.meta_browser,
            device_type=ticket.meta_device_type,
        ),
        classification_confidence=ticket.classification_confidence,
        classification_reasoning=ticket.classification_reasoning,
        classification_keywords=ticket.classification_keywords,
        classification_source=ticket.classification_source,
    )


def create_ticket(db: Session, data: TicketCreate) -> Ticket:
    now = utcnow()
    meta = data.metadata or TicketMetadata()
    ticket = Ticket(
        id=str(uuid.uuid4()),
        customer_id=data.customer_id,
        customer_email=data.customer_email,
        customer_name=data.customer_name,
        subject=data.subject,
        description=data.description,
        category=(data.category or "other").value if hasattr(data.category, "value") else (data.category or "other"),
        priority=(data.priority or "medium").value if hasattr(data.priority, "value") else (data.priority or "medium"),
        status=data.status.value if hasattr(data.status, "value") else data.status,
        created_at=now,
        updated_at=now,
        resolved_at=now if (data.status and data.status.value in RESOLVED_STATUSES) else None,
        assigned_to=data.assigned_to,
        tags=list(data.tags or []),
        meta_source=meta.source.value if meta.source else None,
        meta_browser=meta.browser,
        meta_device_type=meta.device_type.value if meta.device_type else None,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def get_ticket(db: Session, ticket_id: str) -> Optional[Ticket]:
    return db.get(Ticket, ticket_id)


def list_tickets(
    db: Session,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    customer_id: Optional[str] = None,
    tag: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[Ticket]:
    stmt = select(Ticket)
    if category:
        stmt = stmt.where(Ticket.category == category)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)
    if status:
        stmt = stmt.where(Ticket.status == status)
    if customer_id:
        stmt = stmt.where(Ticket.customer_id == customer_id)
    if date_from:
        stmt = stmt.where(Ticket.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        stmt = stmt.where(Ticket.created_at <= datetime.combine(date_to, datetime.max.time()))
    stmt = stmt.order_by(Ticket.created_at.desc()).offset(offset).limit(limit)
    results = list(db.scalars(stmt).all())
    if tag:
        results = [t for t in results if tag in (t.tags or [])]
    return results


def update_ticket(db: Session, ticket: Ticket, data: TicketUpdate) -> Ticket:
    updates = data.model_dump(exclude_unset=True)

    if "metadata" in updates:
        meta = updates.pop("metadata")
        if meta:
            if meta.get("source") is not None:
                ticket.meta_source = meta["source"]
            if meta.get("browser") is not None:
                ticket.meta_browser = meta["browser"]
            if meta.get("device_type") is not None:
                ticket.meta_device_type = meta["device_type"]

    manual_override = False
    for field in ("category", "priority"):
        if field in updates and updates[field] is not None:
            manual_override = True

    for field, value in updates.items():
        if value is None and field not in ("assigned_to",):
            continue
        setattr(ticket, field, value)

    if manual_override:
        ticket.classification_source = "manual"

    if "status" in updates:
        if updates["status"] in RESOLVED_STATUSES:
            ticket.resolved_at = ticket.resolved_at or utcnow()
        else:
            ticket.resolved_at = None

    ticket.updated_at = utcnow()
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def delete_ticket(db: Session, ticket: Ticket) -> None:
    db.delete(ticket)
    db.commit()


def apply_classification(db: Session, ticket: Ticket, result: ClassificationResult) -> Ticket:
    ticket.category = result.category.value
    ticket.priority = result.priority.value
    ticket.classification_confidence = result.confidence
    ticket.classification_reasoning = result.reasoning
    ticket.classification_keywords = result.keywords_found
    ticket.classification_source = "auto"
    ticket.updated_at = utcnow()
    db.add(ticket)

    log = ClassificationLog(
        ticket_id=ticket.id,
        category=result.category.value,
        priority=result.priority.value,
        confidence=result.confidence,
        reasoning=result.reasoning,
        keywords=result.keywords_found,
        created_at=utcnow(),
    )
    db.add(log)
    db.commit()
    db.refresh(ticket)
    return ticket
