import json

import pytest

import orchestrator


@pytest.fixture
def transactions_file(tmp_path, valid_transaction):
    records = [
        valid_transaction,
        {**valid_transaction, "transaction_id": "TXN101", "amount": "50000.00"},  # high value -> review
        {**valid_transaction, "transaction_id": "TXN102", "currency": "XYZ"},  # rejected: currency
        {**valid_transaction, "transaction_id": "TXN103", "amount": "-5.00"},  # rejected: amount
        {**valid_transaction, "transaction_id": "TXN104", "metadata": {"channel": "online", "country": "IR"}},  # rejected: restricted country
    ]
    path = tmp_path / "transactions.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_load_queue_filters_by_target_stage(tmp_path):
    directory = tmp_path / "output"
    directory.mkdir()
    (directory / "a.json").write_text(json.dumps({"target_stage": "fraud_detector", "data": {}}), encoding="utf-8")
    (directory / "b.json").write_text(json.dumps({"target_stage": "compliance", "data": {}}), encoding="utf-8")

    matched = orchestrator._load_queue(directory, target_stage="fraud_detector")

    assert len(matched) == 1
    assert matched[0][1]["target_stage"] == "fraud_detector"


def test_run_pipeline_writes_a_result_per_transaction(tmp_path, transactions_file):
    base_dir = tmp_path / "shared"

    orchestrator.run_pipeline(input_path=transactions_file, base_dir=base_dir)

    assert (base_dir / "results" / "TXN100.json").exists()
    assert (base_dir / "results" / "TXN101.json").exists()
    assert (base_dir / "results" / "TXN102.json").exists()
    assert (base_dir / "results" / "TXN103.json").exists()
    assert (base_dir / "results" / "TXN104.json").exists()


def test_run_pipeline_summary_counts(tmp_path, transactions_file):
    base_dir = tmp_path / "shared"

    summary = orchestrator.run_pipeline(input_path=transactions_file, base_dir=base_dir)

    assert summary["total_processed"] == 5
    assert summary["counts"]["approved"] == 1
    assert summary["counts"]["requires_review"] == 1
    assert summary["counts"]["rejected"] == 3


def test_run_pipeline_rejection_reasons_present(tmp_path, transactions_file):
    base_dir = tmp_path / "shared"

    summary = orchestrator.run_pipeline(input_path=transactions_file, base_dir=base_dir)

    reasons = {r["transaction_id"]: r["reason"] for r in summary["rejections"]}
    assert "currency" in reasons["TXN102"]
    assert "positive" in reasons["TXN103"]
    assert "restricted" in reasons["TXN104"]


def test_run_pipeline_intermediate_directories_end_empty(tmp_path, transactions_file):
    base_dir = tmp_path / "shared"

    orchestrator.run_pipeline(input_path=transactions_file, base_dir=base_dir)

    assert list((base_dir / "input").glob("*.json")) == []
    assert list((base_dir / "processing").glob("*.json")) == []
    assert list((base_dir / "output").glob("*.json")) == []


def test_run_pipeline_never_writes_outside_base_dir(tmp_path, transactions_file):
    real_shared = orchestrator.DEFAULT_BASE_DIR
    base_dir = tmp_path / "shared"

    orchestrator.run_pipeline(input_path=transactions_file, base_dir=base_dir)

    assert not real_shared.exists() or list(real_shared.glob("results/TXN10*.json")) == []


def test_run_pipeline_result_has_no_pii_in_audit_log(tmp_path, transactions_file):
    base_dir = tmp_path / "shared"

    orchestrator.run_pipeline(input_path=transactions_file, base_dir=base_dir)

    audit_text = (base_dir / "audit.log").read_text(encoding="utf-8")
    assert "ACC-" not in audit_text


def test_main_runs_against_real_sample_file(tmp_path, monkeypatch, capsys):
    # Copy the repo's real sample-transactions.json into an isolated cwd so main()
    # (which uses relative default paths) never touches the real shared/ directory.
    import shutil
    from pathlib import Path

    repo_root = Path(__file__).resolve().parent.parent
    shutil.copy(repo_root / "sample-transactions.json", tmp_path / "sample-transactions.json")
    monkeypatch.chdir(tmp_path)

    exit_code = orchestrator.main()

    assert exit_code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["total_processed"] == 8
    assert (tmp_path / "shared" / "results" / "_summary.json").exists()
