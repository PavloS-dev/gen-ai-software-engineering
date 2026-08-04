"""Deterministic, rule-based ticket classification.

No external calls — category and priority are derived purely from keyword
matches in the ticket's subject + description, per the rules in TASKS.md.
"""
from typing import Dict, List, Tuple

from src.schemas import Category, ClassificationResult, Priority

CATEGORY_KEYWORDS: Dict[Category, List[str]] = {
    Category.bug_report: [
        "steps to reproduce",
        "reproduce",
        "reproducible",
        "expected behavior",
        "actual behavior",
        "regression",
    ],
    Category.account_access: [
        "login",
        "log in",
        "password",
        "2fa",
        "two-factor",
        "two factor",
        "sign in",
        "locked out",
        "authentication",
        "forgot password",
    ],
    Category.billing_question: [
        "payment",
        "invoice",
        "refund",
        "charge",
        "charged",
        "billing",
        "subscription",
        "overcharged",
    ],
    Category.feature_request: [
        "feature request",
        "enhancement",
        "suggestion",
        "would be nice",
        "please add",
        "add support",
        "improvement",
    ],
    Category.technical_issue: [
        "bug",
        "error",
        "crash",
        "crashed",
        "crashing",
        "broken",
        "not working",
        "exception",
        "freeze",
        "frozen",
        "glitch",
    ],
}

# Order in which non-bug_report categories are checked, and used to break ties.
CATEGORY_TIE_ORDER = [
    Category.account_access,
    Category.technical_issue,
    Category.billing_question,
    Category.feature_request,
]

PRIORITY_KEYWORDS: Dict[Priority, List[str]] = {
    Priority.urgent: ["can't access", "cant access", "critical", "production down", "security"],
    Priority.high: ["important", "blocking", "asap"],
    Priority.low: ["minor", "cosmetic", "suggestion"],
}
PRIORITY_ORDER = [Priority.urgent, Priority.high, Priority.low]


def _find_matches(text: str, keywords: List[str]) -> List[str]:
    return [kw for kw in keywords if kw in text]


def _classify_category(text: str) -> Tuple[Category, List[str]]:
    bug_report_matches = _find_matches(text, CATEGORY_KEYWORDS[Category.bug_report])
    if bug_report_matches:
        return Category.bug_report, bug_report_matches

    matches_by_category: Dict[Category, List[str]] = {
        cat: _find_matches(text, CATEGORY_KEYWORDS[cat]) for cat in CATEGORY_TIE_ORDER
    }
    best_category = max(
        CATEGORY_TIE_ORDER,
        key=lambda cat: (len(matches_by_category[cat]), -CATEGORY_TIE_ORDER.index(cat)),
    )
    if matches_by_category[best_category]:
        return best_category, matches_by_category[best_category]
    return Category.other, []


def _classify_priority(text: str) -> Tuple[Priority, List[str]]:
    for priority in PRIORITY_ORDER:
        matches = _find_matches(text, PRIORITY_KEYWORDS[priority])
        if matches:
            return priority, matches
    return Priority.medium, []


def _confidence_for(match_count: int, is_fallback: bool) -> float:
    if is_fallback:
        return 0.3
    return round(min(1.0, 0.5 + 0.15 * match_count), 2)


def classify(subject: str, description: str) -> ClassificationResult:
    text = f"{subject} {description}".lower()

    category, category_matches = _classify_category(text)
    priority, priority_matches = _classify_priority(text)

    confidence = _confidence_for(len(category_matches), is_fallback=(category == Category.other))

    if category_matches:
        category_reason = f"category '{category.value}' matched keyword(s): {category_matches}"
    else:
        category_reason = f"no category keywords matched; defaulted to '{category.value}'"

    if priority_matches:
        priority_reason = f"priority '{priority.value}' matched keyword(s): {priority_matches}"
    else:
        priority_reason = f"no priority keywords matched; defaulted to '{priority.value}'"

    reasoning = f"{category_reason}. {priority_reason}."

    keywords_found = list(dict.fromkeys(category_matches + priority_matches))

    return ClassificationResult(
        category=category,
        priority=priority,
        confidence=confidence,
        reasoning=reasoning,
        keywords_found=keywords_found,
    )
