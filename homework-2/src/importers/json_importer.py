import json
from typing import List, Tuple

from src.importers.common import ImportParseError, build_ticket_or_error
from src.schemas import BulkImportErrorDetail, TicketCreate


def parse(content: bytes) -> Tuple[List[TicketCreate], List[BulkImportErrorDetail]]:
    try:
        data = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ImportParseError(f"Invalid JSON file: {exc}") from exc

    if isinstance(data, dict) and "tickets" in data:
        data = data["tickets"]
    if not isinstance(data, list):
        raise ImportParseError("JSON file must contain a list of tickets (or {'tickets': [...]})")

    tickets: List[TicketCreate] = []
    errors: List[BulkImportErrorDetail] = []
    for index, raw in enumerate(data):
        if not isinstance(raw, dict):
            errors.append(BulkImportErrorDetail(index=index, error="record is not a JSON object", record=None))
            continue
        ticket, error = build_ticket_or_error(index, raw)
        if ticket:
            tickets.append(ticket)
        else:
            errors.append(error)
    return tickets, errors
