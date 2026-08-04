from typing import List, Tuple

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from src.importers.common import ImportParseError, build_ticket_or_error
from src.schemas import BulkImportErrorDetail, TicketCreate

SIMPLE_FIELDS = (
    "customer_id",
    "customer_email",
    "customer_name",
    "subject",
    "description",
    "category",
    "priority",
    "status",
    "assigned_to",
)


def _element_to_record(ticket_el) -> dict:
    record: dict = {}
    for field in SIMPLE_FIELDS:
        el = ticket_el.find(field)
        if el is not None and el.text is not None:
            record[field] = el.text.strip()

    tags_el = ticket_el.find("tags")
    if tags_el is not None:
        tag_children = tags_el.findall("tag")
        if tag_children:
            record["tags"] = [t.text.strip() for t in tag_children if t.text]
        elif tags_el.text:
            record["tags"] = tags_el.text.strip()

    metadata_el = ticket_el.find("metadata")
    if metadata_el is not None:
        metadata = {}
        for key in ("source", "browser", "device_type"):
            el = metadata_el.find(key)
            if el is not None and el.text:
                metadata[key] = el.text.strip()
        if metadata:
            record["metadata"] = metadata

    return record


def parse(content: bytes) -> Tuple[List[TicketCreate], List[BulkImportErrorDetail]]:
    try:
        root = ET.fromstring(content)
    except (ET.ParseError, DefusedXmlException) as exc:
        raise ImportParseError(f"Invalid XML file: {exc}") from exc

    ticket_elements = root.findall("ticket")
    if not ticket_elements:
        raise ImportParseError("XML file must have a <tickets> root containing one or more <ticket> elements")

    tickets: List[TicketCreate] = []
    errors: List[BulkImportErrorDetail] = []
    for index, ticket_el in enumerate(ticket_elements):
        raw = _element_to_record(ticket_el)
        ticket, error = build_ticket_or_error(index, raw)
        if ticket:
            tickets.append(ticket)
        else:
            errors.append(error)
    return tickets, errors
