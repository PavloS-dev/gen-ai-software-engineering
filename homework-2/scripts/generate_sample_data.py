"""One-off generator for the homework's sample data deliverables.

Run with: python scripts/generate_sample_data.py
Writes data/sample_tickets.{csv,json,xml} (50/20/30 records) and
data/invalid_tickets.{csv,json,xml} (negative-test fixtures).
"""
import csv
import json
import os
import random
from xml.sax.saxutils import escape

random.seed(42)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

TEMPLATES = [
    ("account_access", "medium", "Can't log in to my account", "I keep getting an error when I try to log in with my password, can you help?"),
    ("account_access", "urgent", "Locked out - can't access account", "This is critical, I can't access my account and need to submit a report today."),
    ("account_access", "medium", "2FA code not arriving", "I never receive the two-factor authentication code by SMS."),
    ("account_access", "low", "Suggestion for password reset flow", "Minor suggestion: the forgot password email could be clearer."),
    ("technical_issue", "high", "App crashes on startup", "The app crashes every time I open it, this is blocking my whole team."),
    ("technical_issue", "medium", "Error message on checkout page", "I get an error when trying to check out, not sure what it means."),
    ("bug_report", "high", "Dashboard totals are wrong", "Steps to reproduce: load dashboard, expected behavior is totals match invoices, actual behavior shows zero."),
    ("bug_report", "medium", "Regression in export feature", "This used to work last week; steps to reproduce: export report as CSV, it now downloads an empty file."),
    ("billing_question", "medium", "Question about last invoice", "Can you explain the charge on my last invoice? I don't recognize one line item."),
    ("billing_question", "high", "Overcharged on subscription", "I was overcharged for my subscription this month, this is important and needs a refund asap."),
    ("feature_request", "low", "Suggestion: dark mode", "It would be nice to have a dark mode option, just a minor cosmetic suggestion."),
    ("feature_request", "medium", "Please add CSV export", "Feature request: please add support for exporting data to CSV."),
    ("other", "medium", "General feedback", "Just wanted to say the new UI looks nice, no specific issue to report."),
    ("technical_issue", "urgent", "Production down for our team", "Production down, this is a security concern and critical for our business."),
]

SOURCES = ["web_form", "email", "api", "chat", "phone"]
DEVICES = ["desktop", "mobile", "tablet"]
BROWSERS = ["Chrome", "Firefox", "Safari", "Edge", None]


def make_record(i):
    category, priority, subject, description = TEMPLATES[i % len(TEMPLATES)]
    return {
        "customer_id": f"cust-{1000 + i}",
        "customer_email": f"customer{i}@example.com",
        "customer_name": f"Customer {i}",
        "subject": f"{subject} (#{i})",
        "description": description,
        "category": category,
        "priority": priority,
        "status": "new",
        "assigned_to": None,
        "tags": ["sample", category],
        "metadata": {
            "source": random.choice(SOURCES),
            "browser": random.choice(BROWSERS),
            "device_type": random.choice(DEVICES),
        },
    }


def write_json(records, path):
    with open(path, "w") as f:
        json.dump(records, f, indent=2)


def write_csv(records, path):
    fieldnames = [
        "customer_id", "customer_email", "customer_name", "subject", "description",
        "category", "priority", "status", "assigned_to", "tags",
        "metadata_source", "metadata_browser", "metadata_device_type",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in records:
            writer.writerow({
                "customer_id": r["customer_id"],
                "customer_email": r["customer_email"],
                "customer_name": r["customer_name"],
                "subject": r["subject"],
                "description": r["description"],
                "category": r["category"],
                "priority": r["priority"],
                "status": r["status"],
                "assigned_to": r["assigned_to"] or "",
                "tags": ",".join(r["tags"]),
                "metadata_source": r["metadata"]["source"] or "",
                "metadata_browser": r["metadata"]["browser"] or "",
                "metadata_device_type": r["metadata"]["device_type"] or "",
            })


def write_xml(records, path):
    lines = ["<tickets>"]
    for r in records:
        lines.append("  <ticket>")
        for field in ("customer_id", "customer_email", "customer_name", "subject", "description", "category", "priority", "status"):
            lines.append(f"    <{field}>{escape(str(r[field]))}</{field}>")
        lines.append("    <tags>" + "".join(f"<tag>{escape(t)}</tag>" for t in r["tags"]) + "</tags>")
        meta = r["metadata"]
        lines.append("    <metadata>")
        for key in ("source", "browser", "device_type"):
            if meta.get(key):
                lines.append(f"      <{key}>{escape(str(meta[key]))}</{key}>")
        lines.append("    </metadata>")
        lines.append("  </ticket>")
    lines.append("</tickets>")
    with open(path, "w") as f:
        f.write("\n".join(lines))


def main():
    os.makedirs(DATA_DIR, exist_ok=True)

    csv_records = [make_record(i) for i in range(50)]
    json_records = [make_record(i) for i in range(20)]
    xml_records = [make_record(i) for i in range(30)]

    write_csv(csv_records, os.path.join(DATA_DIR, "sample_tickets.csv"))
    write_json(json_records, os.path.join(DATA_DIR, "sample_tickets.json"))
    write_xml(xml_records, os.path.join(DATA_DIR, "sample_tickets.xml"))

    # Negative fixtures: a mix of per-record validation failures and,
    # for JSON/XML, one file that fails to parse at all.
    invalid_csv_rows = [
        {"customer_id": "c1", "customer_email": "not-an-email", "customer_name": "A", "subject": "x", "description": "too short", "category": "", "priority": "", "status": "", "assigned_to": "", "tags": "", "metadata_source": "", "metadata_browser": "", "metadata_device_type": ""},
        {"customer_id": "", "customer_email": "b@example.com", "customer_name": "", "subject": "", "description": "", "category": "not_a_category", "priority": "", "status": "", "assigned_to": "", "tags": "", "metadata_source": "", "metadata_browser": "", "metadata_device_type": ""},
    ]
    with open(os.path.join(DATA_DIR, "invalid_tickets.csv"), "w", newline="") as f:
        fieldnames = list(invalid_csv_rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(invalid_csv_rows)

    invalid_json = [
        {"customer_id": "c1", "customer_email": "not-an-email", "customer_name": "A", "subject": "x", "description": "too short"},
        {"customer_id": "c2", "customer_email": "b@example.com", "customer_name": "B", "subject": "ok subject", "description": "a fine description here", "category": "not_a_real_category"},
    ]
    write_json(invalid_json, os.path.join(DATA_DIR, "invalid_tickets.json"))

    with open(os.path.join(DATA_DIR, "invalid_tickets.xml"), "w") as f:
        f.write("<tickets><ticket><customer_id>c1</customer_id><unclosed></ticket></tickets>")

    print(f"Wrote {len(csv_records)} CSV, {len(json_records)} JSON, {len(xml_records)} XML sample tickets to {DATA_DIR}")


if __name__ == "__main__":
    main()
