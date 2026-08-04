---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-08T00:21:05+02:00
last-modified: 2026-07-28T19:04:43Z
---

# Testing Guide

Audience: QA Engineers.

This guide describes the automated test suite that ships with the Intelligent
Customer Support System, how to run it, where the sample data lives, what to
verify by hand, and the performance envelope the suite currently enforces.

At the time of writing the suite contains **72 tests** and reports **98% line
coverage** of `src/` (`pytest --cov=src`). All 72 pass in well under a second on
the reference machine (in-memory SQLite, single process, Python 3.9).

---

## 1. Test pyramid

The suite is deliberately bottom-heavy: pure logic (schema validation and the
rule-based classifier) is exercised in fast unit tests, the HTTP surface and the
three file importers sit in the middle, and a small set of end-to-end lifecycle
and concurrency scenarios sit at the top. Performance checks are kept as their
own thin slice rather than folded into the functional tests.

```mermaid
graph TD
    subgraph Pyramid
        E2E["End-to-end / Integration &mdash; 5 tests<br/>test_integration.py<br/>lifecycle, bulk import + classify, filtering, pagination, concurrency"]
        MID["Service &amp; API &mdash; 43 tests<br/>test_ticket_api.py (19) &middot; CSV/JSON/XML importers (19) &middot; performance (5)"]
        BASE["Unit &mdash; 24 tests<br/>test_ticket_model.py (11) &middot; test_categorization.py (13)"]
    end
    E2E --> MID --> BASE

    classDef top fill:#f4c7c3,stroke:#c0392b,color:#000;
    classDef mid fill:#fce8b2,stroke:#b7950b,color:#000;
    classDef base fill:#b7e1cd,stroke:#1e8449,color:#000;
    class E2E top;
    class MID mid;
    class BASE base;
```

| Layer | Files | Count | What it proves |
|---|---|---:|---|
| Unit | `test_ticket_model.py`, `test_categorization.py` | 24 | Pydantic validation rules and the keyword classifier in isolation, no HTTP, no DB |
| Service & API | `test_ticket_api.py`, `test_import_csv.py`, `test_import_json.py`, `test_import_xml.py`, `test_performance.py` | 43 | Every route through the real app, all three importers, and wall-clock smoke checks |
| End-to-end | `test_integration.py` | 5 | Multi-step flows across the whole stack, including concurrent access |
| **Total** | | **72** | |

---

## 2. How to run the tests

All commands assume you are in the `homework-2/` directory and use the checked-in
virtualenv interpreter (`./.venv/bin/...`).

```bash
# Run the whole suite (quiet)
./.venv/bin/pytest -q

# Run one file, verbose
./.venv/bin/pytest tests/test_ticket_api.py -v

# Run a single test by node id
./.venv/bin/pytest tests/test_categorization.py::test_bug_report_takes_precedence_over_technical_issue

# Select tests by name substring
./.venv/bin/pytest -k "import and xml"

# Coverage to the terminal, with the exact lines still uncovered
./.venv/bin/pytest --cov=src --cov-report=term-missing -q

# Coverage as a browsable HTML report -> htmlcov/index.html
./.venv/bin/pytest --cov=src --cov-report=html
```

Coverage target for the project is **> 85%**; the suite currently reports
**98%**. The handful of uncovered lines are startup/branch edges
(`src/database.py` engine bootstrap, a couple of importer guard clauses); the
`--cov-report=term-missing` output above lists them precisely.

### Test isolation model (read this before extending tests)

Fixtures live in `tests/conftest.py`:

- `db_session` — spins up a **fresh in-memory SQLite** engine per test using
  `StaticPool` and `check_same_thread=False`, creates all tables, yields a
  session, then drops everything and disposes the engine. No test shares state
  with another; ordering does not matter.
- `client` — a FastAPI `TestClient` with `get_db` overridden to hand out the
  per-test session above.
- `ticket_payload` — returns a factory (`valid_ticket_payload(**overrides)`) that
  produces a known-good ticket dict; pass keyword overrides to mutate one field.
- `create_ticket` — posts a valid ticket through the client and asserts `201`,
  returning the created JSON. Use it whenever a test needs pre-existing data.

> **Concurrency caveat.** `test_integration.py::test_concurrent_ticket_creation`
> fires 25 simultaneous async requests. It deliberately does **not** use the
> shared in-memory fixture — it stands up its own **file-based** SQLite engine in
> a temp file (and tears it down in a `finally`). This is intentional: a single
> in-memory SQLite connection driven concurrently from multiple threads can
> segfault, not merely error. If you extend the concurrency coverage, keep the
> file-backed engine (or a real DB) and do not point it at the shared
> `sqlite://` connection.

---

## 3. Sample test data

There are two distinct data locations. Do not confuse them.

### `tests/fixtures/` — small, hand-crafted, per-parser

Used directly by the importer unit tests. Each is tiny and purpose-built so a
failure points at one behavior.

| File | Purpose |
|---|---|
| `valid_tickets.csv` / `.json` / `.xml` | Happy-path parse (2–3 records each), tag and metadata mapping |
| `rows_invalid_tickets.csv` / `.json` / `.xml` | Well-formed file, but every row fails validation → per-row `errors` |
| `missing_column_tickets.csv` | CSV missing a required column → HTTP 400 |
| `malformed.json` / `malformed.xml` | Syntactically broken → HTTP 400 |
| `empty_tickets.xml` | Well-formed XML with no `<ticket>` elements → HTTP 400 |

### `data/` — larger deliverable sample sets

Used for manual/demo testing and the assignment deliverable. Record counts are
fixed and asserted in the manual checklist below.

| File | Records | Purpose |
|---|---:|---|
| `sample_tickets.csv` | 50 | Bulk import demo (CSV) |
| `sample_tickets.json` | 20 | Bulk import demo (JSON) |
| `sample_tickets.xml` | 30 | Bulk import demo (XML) |
| `invalid_tickets.csv` / `.json` | — | Negative testing: partial failure with per-record errors |
| `invalid_tickets.xml` | — | Negative testing: malformed syntax → HTTP 400 |

Regenerate the `data/` set at any time with:

```bash
./.venv/bin/python scripts/generate_sample_data.py
```

---

## 4. Manual testing checklist

Automated tests cover the logic; this checklist is for verifying the running
service end-to-end (e.g. before a demo or release). Start the API, open
`/docs` (Swagger UI), and walk through the following.

**Server & docs**
- [ ] Service starts and `GET /docs` renders the Swagger UI
- [ ] `GET /health` (or the root) responds

**Create & validate**
- [ ] `POST /tickets` with a valid payload returns **201**; response `status` is `new`, defaults are `category=other`, `priority=medium`
- [ ] `POST /tickets` with a malformed email returns **422**
- [ ] `POST /tickets` with a 201-char subject or a <10-char description returns **422**

**Classification**
- [ ] `POST /tickets?auto_classify=true` on a login/password ticket returns `category=account_access`, `classification_source=auto`, non-null `classification_confidence`
- [ ] `POST /tickets/{id}/auto-classify` reclassifies an existing ticket and returns 200
- [ ] A billing/refund ticket classifies as `billing_question`; a crash/error ticket as `technical_issue`; a ticket that says "bug / steps to reproduce" as `bug_report`

**Import (happy path)**
- [ ] `POST /tickets/import?format=csv` with `data/sample_tickets.csv` reports `successful: 50`, `failed: 0`
- [ ] `POST /tickets/import?format=json` with `data/sample_tickets.json` reports `successful: 20`
- [ ] `POST /tickets/import?format=xml` with `data/sample_tickets.xml` reports `successful: 30`
- [ ] `import?...&auto_classify=true` sets `classification_source=auto` on every imported ticket

**Import (negative)**
- [ ] `data/invalid_tickets.csv` and `.json` import with `failed > 0` and a populated `errors` array (per-record `index` + message)
- [ ] `data/invalid_tickets.xml` (malformed) returns HTTP **400**
- [ ] A CSV missing a required column returns HTTP **400** naming the column

**Query & filter**
- [ ] `GET /tickets?category=...&priority=...` narrows results as expected
- [ ] Filtering by `status`, `customer_id`, `tag`, and `date_from`/`date_to` each returns only matching tickets
- [ ] `limit` / `offset` paginate correctly (disjoint pages)

**Update & delete**
- [ ] `PUT /tickets/{id}` with `{"status": "resolved"}` sets a non-null `resolved_at`
- [ ] `PUT /tickets/{id}` with a `{"category": ...}` override sets `classification_source=manual`
- [ ] `DELETE /tickets/{id}` returns **204**; a subsequent `GET` returns **404**
- [ ] Update / delete of a non-existent id returns **404**

**Coverage artifact**
- [x] `docs/screenshots/test_coverage.png` — captured from `htmlcov/index.html` (98% overall). Regenerate with `./.venv/bin/pytest --cov=src --cov-report=html` any time the suite changes.

---

## 5. Performance benchmarks

`test_performance.py` contains 5 wall-clock smoke checks. Thresholds are
intentionally generous — the goal is to catch order-of-magnitude regressions on
CI, not to publish precise benchmarks. The "Observed" column is what was measured
on the reference machine (in-memory SQLite, single process, Python 3.9); expect
some variance run to run.

| Operation | Observed | Test threshold |
|---|---|---|
| Create 1 ticket | ~18 ms | < 500 ms |
| Bulk import 100 records (JSON) | ~35 ms | < 5 s |
| Bulk import 500 records (JSON) | ~160 ms | (see List 500 test) |
| List 500 tickets | ~10 ms | < 1 s |
| Auto-classify 1 ticket | ~3 ms | < 200 ms |
| Filtered query (25 of 500 tickets) | ~9 ms | < 500 ms |

Notes for QA:

- The 500-record import time is not asserted on its own — it is the setup step
  for `test_list_500_tickets_is_fast`, which imports 500 tickets and then asserts
  the *list* call returns all 500 in under 1 s.
- The filtered-query check creates 50 tickets (half `billing_question`, half
  `technical_issue`) and asserts the filter returns exactly 25 quickly.
- These numbers reflect in-memory SQLite. A file-backed or networked database
  will be slower; re-baseline the "Observed" column against the deployment target
  before treating any of these as an SLA.
