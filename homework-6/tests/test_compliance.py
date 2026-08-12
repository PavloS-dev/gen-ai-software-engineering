from pipeline.compliance import check_compliance

NOT_FLAGGED = {"risk_score": 0, "risk_level": "low", "flagged_for_review": False, "factors": []}
FLAGGED = {"risk_score": 65, "risk_level": "high", "flagged_for_review": True, "factors": ["high_value"]}


def test_approves_low_risk_transaction(valid_transaction):
    result = check_compliance(valid_transaction, NOT_FLAGGED)

    assert result == {"status": "approved", "reason": None}


def test_routes_flagged_transaction_to_review(valid_transaction):
    result = check_compliance(valid_transaction, FLAGGED)

    assert result["status"] == "requires_review"
    assert "high" in result["reason"]


def test_rejects_restricted_country(valid_transaction):
    valid_transaction["metadata"]["country"] = "IR"

    result = check_compliance(valid_transaction, NOT_FLAGGED)

    assert result["status"] == "rejected"
    assert "IR" in result["reason"]


def test_restricted_country_takes_priority_over_review(valid_transaction):
    valid_transaction["metadata"]["country"] = "KP"

    result = check_compliance(valid_transaction, FLAGGED)

    assert result["status"] == "rejected"


def test_missing_metadata_defaults_to_non_restricted(valid_transaction):
    del valid_transaction["metadata"]

    result = check_compliance(valid_transaction, NOT_FLAGGED)

    assert result["status"] == "approved"
