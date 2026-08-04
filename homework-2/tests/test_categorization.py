from src.classification import classify
from src.schemas import Category, Priority


def test_account_access_category_detected():
    result = classify("Can't log in", "I forgot my password and cannot sign in")
    assert result.category == Category.account_access


def test_technical_issue_category_detected():
    result = classify("App crash", "The app keeps crashing with an error every time")
    assert result.category == Category.technical_issue


def test_billing_question_category_detected():
    result = classify("Invoice issue", "I was charged twice, please refund my last invoice")
    assert result.category == Category.billing_question


def test_feature_request_category_detected():
    result = classify("New idea", "Feature request: please add support for dark mode")
    assert result.category == Category.feature_request


def test_bug_report_takes_precedence_over_technical_issue():
    result = classify(
        "Export is broken",
        "This is a bug. Steps to reproduce: click export, expected behavior is a CSV download",
    )
    assert result.category == Category.bug_report


def test_other_category_fallback_when_no_keywords_match():
    result = classify("Hello", "Just wanted to say thanks for the great product")
    assert result.category == Category.other
    assert result.confidence == 0.3


def test_urgent_priority_keyword_detected():
    result = classify("Production down", "This is critical and affects everyone")
    assert result.priority == Priority.urgent


def test_high_priority_keyword_detected():
    result = classify("Please help", "This is important and somewhat asap for us")
    assert result.priority == Priority.high


def test_low_priority_keyword_detected():
    result = classify("Small idea", "This is just a minor cosmetic suggestion")
    assert result.priority == Priority.low


def test_medium_priority_is_default():
    result = classify("Question", "How do I update my display name on the account")
    assert result.priority == Priority.medium


def test_confidence_is_within_bounds():
    result = classify("Cannot log in", "Forgot password, cannot sign in, locked out, authentication failed")
    assert 0.0 <= result.confidence <= 1.0


def test_keywords_found_includes_matches():
    result = classify("Refund", "I need a refund for my last charge")
    assert "refund" in result.keywords_found
    assert "charge" in result.keywords_found


def test_reasoning_mentions_category_and_priority():
    result = classify("Critical bug", "Production down, critical issue with login")
    assert result.category.value in result.reasoning
    assert result.priority.value in result.reasoning
