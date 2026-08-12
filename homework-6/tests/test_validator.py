import json
from decimal import Decimal

import pytest

from pipeline.validator import _run_dry_run, main, validate_transaction


def test_valid_transaction_passes(valid_transaction):
    result = validate_transaction(valid_transaction)

    assert result["valid"] is True
    assert result["amount"] == Decimal("1500.00")


@pytest.mark.parametrize("field", [
    "transaction_id", "timestamp", "source_account", "destination_account",
    "amount", "currency", "transaction_type",
])
def test_missing_required_field_is_rejected(valid_transaction, field):
    del valid_transaction[field]

    result = validate_transaction(valid_transaction)

    assert result["valid"] is False
    assert field in result["reason"]


def test_blank_required_field_is_rejected(valid_transaction):
    valid_transaction["transaction_id"] = "   "

    result = validate_transaction(valid_transaction)

    assert result["valid"] is False


def test_negative_amount_is_rejected(valid_transaction):
    valid_transaction["amount"] = "-100.00"

    result = validate_transaction(valid_transaction)

    assert result["valid"] is False
    assert "positive" in result["reason"]


def test_zero_amount_is_rejected(valid_transaction):
    valid_transaction["amount"] = "0.00"

    result = validate_transaction(valid_transaction)

    assert result["valid"] is False


def test_non_numeric_amount_is_rejected(valid_transaction):
    valid_transaction["amount"] = "not-a-number"

    result = validate_transaction(valid_transaction)

    assert result["valid"] is False
    assert "decimal" in result["reason"]


def test_invalid_currency_is_rejected(valid_transaction):
    valid_transaction["currency"] = "XYZ"

    result = validate_transaction(valid_transaction)

    assert result["valid"] is False
    assert "currency" in result["reason"]


def test_dry_run_reports_valid_and_invalid_counts(tmp_path, capsys, valid_transaction):
    invalid = {**valid_transaction, "transaction_id": "TXN101", "currency": "XYZ"}
    input_path = tmp_path / "transactions.json"
    input_path.write_text(json.dumps([valid_transaction, invalid]), encoding="utf-8")

    exit_code = _run_dry_run(str(input_path))

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Total: 2  Valid: 1  Invalid: 1" in captured.out
    assert "TXN101" in captured.out


def test_main_requires_dry_run_flag(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["validator.py"])

    exit_code = main()

    assert exit_code == 1
    assert "--dry-run" in capsys.readouterr().out


def test_main_dry_run_runs_successfully(tmp_path, monkeypatch, capsys, valid_transaction):
    input_path = tmp_path / "transactions.json"
    input_path.write_text(json.dumps([valid_transaction]), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["validator.py", "--dry-run", "--input", str(input_path)])

    exit_code = main()

    assert exit_code == 0
    assert "Total: 1  Valid: 1  Invalid: 0" in capsys.readouterr().out
