import json
from decimal import Decimal

from pipeline import rule_engine


def test_get_path_resolves_nested_dotted_path():
    context = {"record": {"amount": "100"}, "fraud_detector": {"risk_level": "high"}}

    assert rule_engine._get_path(context, "fraud_detector.risk_level") == "high"


def test_get_path_returns_none_for_missing_key():
    context = {"record": {"amount": "100"}}

    assert rule_engine._get_path(context, "fraud_detector.risk_level") is None
    assert rule_engine._get_path(context, "record.missing.deeper") is None


def test_coerce_for_comparison_parses_numeric_strings_as_decimal():
    a, b = rule_engine._coerce_for_comparison("9999.99", "10000")

    assert isinstance(a, Decimal) and isinstance(b, Decimal)
    assert a < b


def test_coerce_for_comparison_falls_back_to_raw_values_for_non_numeric():
    a, b = rule_engine._coerce_for_comparison("high", "medium")

    assert (a, b) == ("high", "medium")


def test_evaluate_rules_annotate_action_records_trigger_without_status():
    context = {"record": {"amount": "75000.00"}}
    rules = [{"id": "big", "if": {"field": "record.amount", "op": ">=", "value": "50000"}, "then": {"action": "annotate"}}]

    result = rule_engine.evaluate_rules(context, rules)

    assert result == {"triggered": ["big"]}


def test_evaluate_rules_below_threshold_does_not_trigger():
    context = {"record": {"amount": "100.00"}}
    rules = [{"id": "big", "if": {"field": "record.amount", "op": ">=", "value": "50000"}, "then": {"action": "annotate"}}]

    result = rule_engine.evaluate_rules(context, rules)

    assert result == {"triggered": []}


def test_evaluate_rules_override_status_action_sets_status_and_reason():
    context = {"fraud_detector": {"risk_level": "high"}}
    rules = [
        {
            "id": "high-risk-block",
            "if": {"field": "fraud_detector.risk_level", "op": "==", "value": "high"},
            "then": {"action": "override_status", "status": "requires_review", "reason": "too risky"},
        }
    ]

    result = rule_engine.evaluate_rules(context, rules)

    assert result == {"triggered": ["high-risk-block"], "status": "requires_review", "reason": "too risky"}


def test_evaluate_rules_override_status_defaults_reason_when_not_given():
    context = {"fraud_detector": {"risk_level": "high"}}
    rules = [{"id": "high-risk", "if": {"field": "fraud_detector.risk_level", "op": "==", "value": "high"}, "then": {"action": "override_status", "status": "rejected"}}]

    result = rule_engine.evaluate_rules(context, rules)

    assert result["status"] == "rejected"
    assert "high-risk" in result["reason"]


def test_evaluate_rules_missing_field_is_a_no_op_not_an_error():
    context = {"record": {"amount": "100"}}
    rules = [{"id": "needs-fraud", "if": {"field": "fraud_detector.risk_level", "op": "==", "value": "high"}, "then": {"action": "annotate"}}]

    result = rule_engine.evaluate_rules(context, rules)

    assert result == {"triggered": []}


def test_evaluate_rules_last_matching_override_wins():
    context = {"record": {"amount": "2000000"}}
    rules = [
        {"id": "first", "if": {"field": "record.amount", "op": ">=", "value": "1000"}, "then": {"action": "override_status", "status": "requires_review"}},
        {"id": "second", "if": {"field": "record.amount", "op": ">=", "value": "1000000"}, "then": {"action": "override_status", "status": "rejected", "reason": "mega transfer"}},
    ]

    result = rule_engine.evaluate_rules(context, rules)

    assert result["triggered"] == ["first", "second"]
    assert result["status"] == "rejected"


def test_evaluate_rules_in_operator():
    context = {"record": {"metadata": {"country": "KP"}}}
    rules = [{"id": "sanctioned", "if": {"field": "record.metadata", "op": "in", "value": [{"country": "KP"}]}, "then": {"action": "annotate"}}]

    # "in" here checks membership of the resolved value within `value`'s list —
    # exercised with a simpler scalar case below for clarity.
    scalar_context = {"record": {"currency": "XYZ"}}
    scalar_rules = [{"id": "unsupported", "if": {"field": "record.currency", "op": "in", "value": ["XYZ", "ABC"]}, "then": {"action": "annotate"}}]

    result = rule_engine.evaluate_rules(scalar_context, scalar_rules)

    assert result == {"triggered": ["unsupported"]}


def test_load_rules_reads_rules_list_from_file(tmp_path):
    rules_path = tmp_path / "rules.json"
    rules_path.write_text(json.dumps({"rules": [{"id": "x", "if": {}, "then": {}}]}), encoding="utf-8")

    rules = rule_engine.load_rules(rules_path)

    assert rules == [{"id": "x", "if": {}, "then": {}}]


def test_load_rules_missing_rules_key_returns_empty_list(tmp_path):
    rules_path = tmp_path / "rules.json"
    rules_path.write_text(json.dumps({"description": "no rules yet"}), encoding="utf-8")

    assert rule_engine.load_rules(rules_path) == []
