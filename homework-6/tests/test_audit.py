import json

from pipeline.audit import log_event


def test_log_event_appends_json_line(tmp_path):
    log_path = tmp_path / "audit.log"

    log_event("validator", "TXN001", "validated", audit_log_path=log_path)

    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["stage"] == "validator"
    assert entry["transaction_id"] == "TXN001"
    assert entry["outcome"] == "validated"
    assert "timestamp" in entry
    assert "detail" not in entry


def test_log_event_includes_detail_when_given(tmp_path):
    log_path = tmp_path / "audit.log"

    log_event("validator", "TXN002", "rejected", detail="bad currency", audit_log_path=log_path)

    entry = json.loads(log_path.read_text(encoding="utf-8").splitlines()[0])
    assert entry["detail"] == "bad currency"


def test_log_event_creates_parent_directories(tmp_path):
    log_path = tmp_path / "nested" / "dir" / "audit.log"

    log_event("compliance", "TXN003", "approved", audit_log_path=log_path)

    assert log_path.exists()


def test_log_event_never_contains_account_fields(tmp_path):
    log_path = tmp_path / "audit.log"

    log_event("validator", "TXN004", "validated", audit_log_path=log_path)

    raw = log_path.read_text(encoding="utf-8")
    assert "ACC-" not in raw
