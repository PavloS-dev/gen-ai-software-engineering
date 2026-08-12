from pipeline.fraud_detector import score_fraud_risk


def test_low_risk_transaction(valid_transaction):
    result = score_fraud_risk(valid_transaction)

    assert result["risk_score"] == 0
    assert result["risk_level"] == "low"
    assert result["flagged_for_review"] is False
    assert result["factors"] == []


def test_high_value_transaction_is_flagged(valid_transaction):
    valid_transaction["amount"] = "25000.00"

    result = score_fraud_risk(valid_transaction)

    assert "high_value" in result["factors"]
    assert result["risk_score"] >= 40
    assert result["flagged_for_review"] is True


def test_unusual_timing_transaction(valid_transaction):
    valid_transaction["timestamp"] = "2026-03-16T02:47:00Z"

    result = score_fraud_risk(valid_transaction)

    assert "unusual_timing" in result["factors"]
    assert result["risk_score"] == 25


def test_malformed_timestamp_is_not_flagged_for_timing(valid_transaction):
    valid_transaction["timestamp"] = "not-a-timestamp"

    result = score_fraud_risk(valid_transaction)

    assert "unusual_timing" not in result["factors"]


def test_normal_hour_is_not_flagged_for_timing(valid_transaction):
    valid_transaction["timestamp"] = "2026-03-16T14:00:00Z"

    result = score_fraud_risk(valid_transaction)

    assert "unusual_timing" not in result["factors"]


def test_cross_border_transaction(valid_transaction):
    valid_transaction["currency"] = "USD"
    valid_transaction["metadata"]["country"] = "DE"

    result = score_fraud_risk(valid_transaction)

    assert "cross_border" in result["factors"]
    assert result["risk_score"] == 20


def test_same_country_is_not_cross_border(valid_transaction):
    result = score_fraud_risk(valid_transaction)

    assert "cross_border" not in result["factors"]


def test_unknown_currency_is_not_flagged_cross_border(valid_transaction):
    valid_transaction["currency"] = "XYZ"
    valid_transaction["metadata"]["country"] = "DE"

    result = score_fraud_risk(valid_transaction)

    assert "cross_border" not in result["factors"]


def test_missing_metadata_does_not_raise(valid_transaction):
    del valid_transaction["metadata"]

    result = score_fraud_risk(valid_transaction)

    assert "cross_border" not in result["factors"]


def test_high_risk_level_when_multiple_factors_combine(valid_transaction):
    valid_transaction["amount"] = "25000.00"
    valid_transaction["timestamp"] = "2026-03-16T02:47:00Z"
    valid_transaction["metadata"]["country"] = "DE"

    result = score_fraud_risk(valid_transaction)

    assert result["risk_score"] == 85
    assert result["risk_level"] == "high"
    assert result["flagged_for_review"] is True


def test_score_is_capped_at_100(valid_transaction):
    valid_transaction["amount"] = "999999.00"
    valid_transaction["timestamp"] = "2026-03-16T02:47:00Z"
    valid_transaction["metadata"]["country"] = "DE"

    result = score_fraud_risk(valid_transaction)

    assert result["risk_score"] <= 100


def test_boundary_just_under_high_value_threshold(valid_transaction):
    valid_transaction["amount"] = "9999.99"

    result = score_fraud_risk(valid_transaction)

    assert "high_value" not in result["factors"]
    assert result["flagged_for_review"] is False
