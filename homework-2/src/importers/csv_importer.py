import csv
import io
from typing import List, Tuple

from src.importers.common import ImportParseError, build_ticket_or_error
from src.schemas import BulkImportErrorDetail, TicketCreate


def parse(content: bytes) -> Tuple[List[TicketCreate], List[BulkImportErrorDetail]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportParseError(f"CSV file is not valid UTF-8: {exc}") from exc

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ImportParseError("CSV file has no header row")

    required = {"customer_id", "customer_email", "customer_name", "subject", "description"}
    missing = required - set(reader.fieldnames)
    if missing:
        raise ImportParseError(f"CSV file is missing required column(s): {sorted(missing)}")

    tickets: List[TicketCreate] = []
    errors: List[BulkImportErrorDetail] = []
    for index, row in enumerate(reader):
        ticket, error = build_ticket_or_error(index, row)
        if ticket:
            tickets.append(ticket)
        else:
            errors.append(error)
    return tickets, errors
