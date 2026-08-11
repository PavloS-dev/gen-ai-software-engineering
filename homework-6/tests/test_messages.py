from pipeline.messages import build_message


def test_build_message_envelope_shape(valid_transaction):
    message = build_message("orchestrator", "validator", valid_transaction)

    assert message["source_stage"] == "orchestrator"
    assert message["target_stage"] == "validator"
    assert message["message_type"] == "transaction"
    assert message["data"] == valid_transaction
    assert message["message_id"]
    assert message["timestamp"].endswith("Z")


def test_build_message_does_not_mutate_input(valid_transaction):
    message = build_message("orchestrator", "validator", valid_transaction)
    message["data"]["amount"] = "999999.99"

    assert valid_transaction["amount"] == "1500.00"


def test_build_message_generates_unique_ids(valid_transaction):
    first = build_message("orchestrator", "validator", valid_transaction)
    second = build_message("orchestrator", "validator", valid_transaction)

    assert first["message_id"] != second["message_id"]
