from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError

from src.schemas import BulkImportErrorDetail, TicketCreate


class ImportParseError(Exception):
    """Raised when the uploaded file itself is not well-formed (not a per-record issue)."""


def _split_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [v.strip() for v in str(value).split(",") if v.strip()]


def normalize_record(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Fold flat metadata_* / comma-separated tags (CSV/XML shape) into the nested schema shape."""
    record = dict(raw)

    if "tags" in record:
        record["tags"] = _split_list(record["tags"])

    metadata = record.get("metadata")
    if not isinstance(metadata, dict):
        metadata = {}
        for key in ("source", "browser", "device_type"):
            flat_key = f"metadata_{key}"
            if record.get(flat_key):
                metadata[key] = record[flat_key]
        for flat_key in ("metadata_source", "metadata_browser", "metadata_device_type"):
            record.pop(flat_key, None)
    if metadata:
        record["metadata"] = metadata
    else:
        record.pop("metadata", None)

    for key in list(record.keys()):
        if record[key] == "":
            record[key] = None

    return record


def build_ticket_or_error(
    index: int, raw: Dict[str, Any]
) -> Tuple[Optional[TicketCreate], Optional[BulkImportErrorDetail]]:
    try:
        record = normalize_record(raw)
        ticket = TicketCreate.model_validate(record)
        return ticket, None
    except ValidationError as exc:
        messages = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors())
        return None, BulkImportErrorDetail(index=index, error=messages, record=raw)
    except Exception as exc:  # noqa: BLE001 - surface any unexpected per-record issue as a failure
        return None, BulkImportErrorDetail(index=index, error=str(exc), record=raw)
