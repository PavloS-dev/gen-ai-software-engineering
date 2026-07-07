import logging
from datetime import date
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from src import repository
from src.classification import classify
from src.database import get_db
from src.importers import csv_importer, json_importer, xml_importer
from src.importers.common import ImportParseError
from src.schemas import (
    BulkImportSummary,
    ClassificationResult,
    TicketCreate,
    TicketResponse,
    TicketUpdate,
)

logger = logging.getLogger("tickets")

router = APIRouter(prefix="/tickets", tags=["tickets"])

IMPORTERS = {"csv": csv_importer, "json": json_importer, "xml": xml_importer}


def _get_ticket_or_404(db: Session, ticket_id: str):
    ticket = repository.get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


def _maybe_classify(db: Session, ticket, auto_classify: bool):
    if not auto_classify:
        return ticket
    result = classify(ticket.subject, ticket.description)
    logger.info(
        "auto-classified ticket %s -> category=%s priority=%s confidence=%.2f",
        ticket.id,
        result.category.value,
        result.priority.value,
        result.confidence,
    )
    return repository.apply_classification(db, ticket, result)


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    auto_classify: bool = Query(False),
    db: Session = Depends(get_db),
):
    ticket = repository.create_ticket(db, payload)
    ticket = _maybe_classify(db, ticket, auto_classify)
    return repository.to_schema(ticket)


@router.post("/import", response_model=BulkImportSummary)
async def import_tickets(
    format: Literal["csv", "json", "xml"] = Query(...),
    auto_classify: bool = Query(False),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        parsed_tickets, errors = IMPORTERS[format].parse(content)
    except ImportParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    created: List[TicketResponse] = []
    for ticket_data in parsed_tickets:
        ticket = repository.create_ticket(db, ticket_data)
        ticket = _maybe_classify(db, ticket, auto_classify)
        created.append(repository.to_schema(ticket))

    total = len(parsed_tickets) + len(errors)
    return BulkImportSummary(
        total=total,
        successful=len(created),
        failed=len(errors),
        errors=errors,
        tickets=created,
    )


@router.get("", response_model=List[TicketResponse])
def list_tickets(
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status_: Optional[str] = Query(None, alias="status"),
    customer_id: Optional[str] = None,
    tag: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    tickets = repository.list_tickets(
        db,
        category=category,
        priority=priority,
        status=status_,
        customer_id=customer_id,
        tag=tag,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return [repository.to_schema(t) for t in tickets]


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = _get_ticket_or_404(db, ticket_id)
    return repository.to_schema(ticket)


@router.put("/{ticket_id}", response_model=TicketResponse)
def update_ticket(ticket_id: str, payload: TicketUpdate, db: Session = Depends(get_db)):
    ticket = _get_ticket_or_404(db, ticket_id)
    ticket = repository.update_ticket(db, ticket, payload)
    return repository.to_schema(ticket)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = _get_ticket_or_404(db, ticket_id)
    repository.delete_ticket(db, ticket)


@router.post("/{ticket_id}/auto-classify", response_model=ClassificationResult)
def auto_classify_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = _get_ticket_or_404(db, ticket_id)
    result = classify(ticket.subject, ticket.description)
    logger.info(
        "auto-classify decision for ticket %s: category=%s priority=%s confidence=%.2f reasoning=%s",
        ticket.id,
        result.category.value,
        result.priority.value,
        result.confidence,
        result.reasoning,
    )
    repository.apply_classification(db, ticket, result)
    return result
