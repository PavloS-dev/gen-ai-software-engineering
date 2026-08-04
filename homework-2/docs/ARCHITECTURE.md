---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-08T00:21:05+02:00
last-modified: 2026-07-28T19:04:43Z
---

# Architecture — Intelligent Customer Support System

**Audience:** Technical Leads
**Scope:** System structure, data flow, and the engineering trade-offs behind them.

This document describes the architecture of the Intelligent Customer Support System: a FastAPI service that ingests support tickets (individually or in bulk), persists them in SQLite via SQLAlchemy, and classifies them using a deterministic, rule-based engine. It is grounded in the current implementation under `src/` — every behavior described here maps to code, not aspiration.

---

## 1. Architectural Overview

The system is a single-process, layered REST API. Requests enter through one router, validation is enforced by Pydantic schemas at the edge, business logic lives in a thin repository layer, and persistence is handled by SQLAlchemy over SQLite. Classification is an in-process pure function — there is **no external LLM, ML model, or network dependency** anywhere in the request path.

```mermaid
graph TD
    Client["Client<br/>(HTTP / file upload)"]

    subgraph API["FastAPI Application (single process)"]
        Main["main.py<br/>app bootstrap · /health · create_all"]
        Router["routers/tickets.py<br/>7 endpoints · HTTP mapping"]

        subgraph Edge["Validation Edge"]
            Schemas["schemas.py<br/>Pydantic models · Enums"]
        end

        subgraph Logic["Domain Logic"]
            Classify["classification.py<br/>rule-based keyword engine"]
            Importers["importers/<br/>csv · json · xml (defusedxml)"]
        end

        subgraph Data["Data Access"]
            Repo["repository.py<br/>CRUD · schema↔ORM mapping"]
            ORM["orm.py<br/>Ticket · ClassificationLog"]
        end

        DB["database.py<br/>engine · SessionLocal · get_db"]
    end

    Store[("SQLite<br/>tickets.db")]

    Client -->|request| Router
    Main --> Router
    Router -->|parse & validate| Schemas
    Router -->|bulk parse| Importers
    Router -->|auto-classify| Classify
    Router -->|persist / query| Repo
    Importers --> Schemas
    Repo --> ORM
    Repo --> DB
    ORM --> DB
    DB --> Store
```

**Design principle:** dependencies point inward and downward. The router knows about schemas, importers, classification, and the repository; the repository knows only about the ORM and schemas; the classification engine knows nothing about HTTP or the database. This keeps the classifier and importers unit-testable in isolation.

---

## 2. Component Descriptions

### 2.1 Application bootstrap — `src/main.py`
Instantiates the `FastAPI` app, mounts the tickets router, exposes a `/health` liveness probe, and calls `Base.metadata.create_all(bind=engine)` at import time. Schema creation is idempotent, so the database file is provisioned on first run with no migration step.

### 2.2 Database layer — `src/database.py`
Owns the SQLAlchemy `engine`, the `SessionLocal` factory, the declarative `Base`, and the `get_db` dependency. The database URL is read from `DATABASE_URL` (default `sqlite:///./tickets.db`). For SQLite, `check_same_thread=False` is set so a connection can be used across FastAPI's threadpool workers. `get_db` yields a session per request and always closes it in a `finally` block — this is the unit of transactional scope.

### 2.3 ORM models — `src/orm.py`
Two tables:

| Table | Purpose |
|-------|---------|
| `tickets` | The canonical ticket record — customer info, content, category/priority/status, timestamps, denormalized metadata columns, and cached classification results. |
| `classification_logs` | **Append-only audit trail.** One row is written for every auto-classify decision, capturing category, priority, confidence, reasoning text, matched keywords, and timestamp. This satisfies the assignment's "log all decisions" requirement. |

The two are linked by a `ticket_id` foreign key with a `cascade="all, delete-orphan"` relationship, so deleting a ticket removes its log rows.

### 2.4 Validation schemas — `src/schemas.py`
Pydantic models define the API contract and enforce constraints at the boundary: `EmailStr` for email, length bounds (e.g. `description` 10–2000 chars), and enums for `Category`, `Priority`, `Status`, `Source`, and `DeviceType`. `TicketMetadata` is a nested object (`source`, `browser`, `device_type`). `BulkImportSummary` and `BulkImportErrorDetail` define the shape of the import response, including per-record error reporting.

### 2.5 Repository — `src/repository.py`
The single place that talks to the database. It provides `create_ticket`, `get_ticket`, `list_tickets`, `update_ticket`, `delete_ticket`, `apply_classification`, and the `to_schema` mapper. It also owns two pieces of domain policy:
- **Resolution tracking:** when a ticket moves to `resolved`/`closed`, `resolved_at` is stamped; moving away clears it.
- **Classification provenance:** a manual edit to `category`/`priority` sets `classification_source = "manual"`, while `apply_classification` sets it to `"auto"` — so you can always tell whether a label came from a human or the engine.

### 2.6 Classification engine — `src/classification.py`
A pure, deterministic function `classify(subject, description) -> ClassificationResult`. It lowercases `subject + description` and matches against curated keyword lists:

- **Category:** `bug_report` wins first if any of its signal phrases (e.g. "steps to reproduce", "regression") appear. Otherwise the category with the most keyword matches wins, with ties broken by a fixed priority order (`account_access` > `technical_issue` > `billing_question` > `feature_request`). No match falls back to `other`.
- **Priority:** first matching tier in `urgent → high → low` order wins; default is `medium`.
- **Confidence:** `0.3` for the `other` fallback, otherwise `min(1.0, 0.5 + 0.15 × match_count)`.

Every result carries human-readable `reasoning` and the exact `keywords_found`, which is what makes the audit log meaningful. See §5.1 for why this design was chosen over an LLM.

### 2.7 Importers — `src/importers/`
Three format parsers (`csv_importer`, `json_importer`, `xml_importer`) share a common contract: `parse(content: bytes) -> (List[TicketCreate], List[BulkImportErrorDetail])`. Shared logic lives in `common.py`:
- `normalize_record` folds the flat wire shapes (CSV columns like `metadata_source`, comma-separated `tags`) into the nested schema shape, and coerces empty strings to `None`.
- `build_ticket_or_error` validates one record and returns either a `TicketCreate` or a structured error — never raising for a single bad record.
- `ImportParseError` is reserved for **file-level** failures (see §4).

The XML importer uses **`defusedxml`** rather than the stdlib `xml.etree` specifically to block XXE and entity-expansion attacks (see §6.1).

### 2.8 Router — `src/routers/tickets.py`
Maps HTTP to the layers above and owns status codes and error translation. Endpoints:

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/tickets` | Create one ticket; optional `?auto_classify=true`. Returns `201`. |
| `POST` | `/tickets/import` | Bulk import via file upload; `?format=csv\|json\|xml`, optional `auto_classify`. |
| `GET` | `/tickets` | List with filtering (category, priority, status, customer, tag, date range) and pagination (`limit` 1–500, `offset`). |
| `GET` | `/tickets/{id}` | Fetch one; `404` if missing. |
| `PUT` | `/tickets/{id}` | Partial update (`exclude_unset`); manual category/priority edits flip provenance to `manual`. |
| `DELETE` | `/tickets/{id}` | Delete; `204`, cascades to logs. |
| `POST` | `/tickets/{id}/auto-classify` | Run the engine, persist results, write a log row, return the `ClassificationResult`. |

---

## 3. Data Flow

### 3.1 Ticket creation with auto-classification

`POST /tickets?auto_classify=true` — the create-then-classify path, showing both table writes.

```mermaid
sequenceDiagram
    actor Client
    participant R as Router
    participant P as Pydantic (schemas)
    participant Repo as Repository
    participant C as Classifier
    participant DB as SQLite

    Client->>R: POST /tickets?auto_classify=true (JSON body)
    R->>P: validate body → TicketCreate
    alt validation fails
        P-->>Client: 422 Unprocessable Entity
    else valid
        R->>Repo: create_ticket(data)
        Repo->>Repo: map nested metadata → meta_* columns
        Repo->>DB: INSERT into tickets (commit)
        R->>C: classify(subject, description)
        C-->>R: ClassificationResult (category, priority, confidence, reasoning, keywords)
        R->>Repo: apply_classification(ticket, result)
        Repo->>DB: UPDATE tickets (source="auto")
        Repo->>DB: INSERT into classification_logs
        Repo-->>R: refreshed ticket
        R->>Repo: to_schema(ticket)
        R-->>Client: 201 Created (TicketResponse)
    end
```

Without `auto_classify`, the classifier and log-write steps are skipped and the ticket keeps its supplied (or default `other`/`medium`) labels.

### 3.2 Bulk import with per-record fault isolation

`POST /tickets/import` — the key behavior is that a bad *record* does not fail the *batch*, but a bad *file* fails immediately.

```mermaid
sequenceDiagram
    actor Client
    participant R as Router
    participant I as Importer
    participant Repo as Repository
    participant DB as SQLite

    Client->>R: POST /tickets/import?format=csv (file upload)
    R->>I: parse(content)
    alt file is malformed (bad syntax / missing columns)
        I-->>R: raise ImportParseError
        R-->>Client: 400 Bad Request (whole file rejected)
    else file well-formed
        I->>I: per record → normalize + validate
        Note over I: valid → TicketCreate<br/>invalid → BulkImportErrorDetail
        I-->>R: (valid_tickets, errors)
        loop each valid ticket
            R->>Repo: create_ticket (+ optional classify)
            Repo->>DB: INSERT
        end
        R-->>Client: 200 BulkImportSummary<br/>{total, successful, failed, errors[], tickets[]}
    end
```

---

## 4. Error-Handling Model

The system distinguishes two classes of ingestion failure by design:

- **File-level failure → `400 Bad Request`.** Malformed JSON/XML syntax, non-UTF-8 CSV, a missing header row, or missing required CSV columns raise `ImportParseError`, which the router converts to a `400`. Nothing is persisted.
- **Record-level failure → reported, not fatal.** A single record that fails Pydantic validation (bad email, description too short, unknown enum value) is caught inside the importer and appended to `errors[]` with its index and message. The rest of the batch still imports, and the caller receives a `200` with an accurate `successful`/`failed` breakdown.

This split lets clients safely re-submit only the failed records without re-processing the whole file, while still failing loudly on a genuinely broken upload. Single-ticket validation errors surface as FastAPI's standard `422`.

---

## 5. Design Decisions and Trade-offs

### 5.1 Rule-based classification instead of an LLM/ML model
The classifier is deterministic keyword matching. This was a deliberate choice with clear trade-offs:

| Benefit | Cost |
|---------|------|
| Zero latency, zero cost, no API keys | Cannot generalize beyond curated keywords |
| Fully offline and reproducible in CI | Misses paraphrases/synonyms not in the lists |
| Every decision is explainable (reasoning + keywords) | Keyword lists need manual curation over time |
| No network dependency or vendor lock-in | Confidence is heuristic, not probabilistic |

Because the output is deterministic, tests can assert exact categories (e.g. "I forgot my password" → `account_access`) without mocking any external service. Explainability is a first-class property, not an afterthought — the reasoning string and matched keywords are what get written to the audit log. If richer semantic classification is ever needed, the `classify()` boundary is the single, well-defined seam to swap.

### 5.2 SQLite for persistence
SQLite was chosen for zero-setup, file-based persistence — no separate database server to provision. The trade-off is SQLite's **single-writer** limitation: concurrent writes are serialized. For this workload (a homework-scale support tool) this is acceptable, and the `DATABASE_URL` env var means the same SQLAlchemy code can point at PostgreSQL later with no application changes.

### 5.3 The `metadata` naming collision (schema ↔ ORM mapping)
The API contract exposes a nested `metadata` object, but **`metadata` is a reserved attribute on SQLAlchemy's declarative `Base`** and cannot be used as a mapped column name. The system resolves this by:
- storing metadata as three flat columns on the ORM model — `meta_source`, `meta_browser`, `meta_device_type`;
- keeping the nested `TicketMetadata` object in the Pydantic layer;
- **manually mapping between the two shapes in the repository** (`to_schema` reassembles the nested object on the way out; `create_ticket`/`update_ticket` decompose it on the way in).

The trade-off is a small amount of hand-written mapping code in exchange for a clean external contract that is not leaked by an ORM implementation constraint. The importers' `normalize_record` performs the analogous fold for flat CSV/XML inputs.

### 5.4 Repository layer over "fat" route handlers
Route handlers stay thin and delegate all persistence and mapping to `repository.py`. This concentrates transaction boundaries and the schema↔ORM translation in one place, and keeps the HTTP layer easy to reason about. The cost is one extra layer of indirection, which is worth it for testability and for the clean swap seams noted above.

### 5.5 Classification provenance tracking
Rather than treating category/priority as plain fields, the system records *how* each label was set (`classification_source` = `auto` | `manual`). This means a human override is never silently overwritten and is visible to downstream consumers — a small amount of bookkeeping that prevents a real correctness/UX problem.

---

## 6. Security Considerations

### 6.1 XML external entity (XXE) protection
The XML importer imports `ElementTree` from **`defusedxml`**, not the standard library. This is the single most important security control in the ingestion path: it disables external entity resolution and entity-expansion ("billion laughs") attacks that the stdlib XML parser is vulnerable to when parsing untrusted uploads. Parse failures (including `DefusedXmlException`) are converted to a clean `400`.

### 6.2 Input validation at the edge
All ticket input is validated by Pydantic before it reaches the domain or the database: email format via `EmailStr`, string length bounds, and closed enums for category/priority/status/source/device type. Invalid input cannot reach persistence. Bulk records are validated with the same models, so import is not a validation bypass.

### 6.3 SQL injection surface
All database access goes through SQLAlchemy Core/ORM constructs (`select()`, parameterized filters) — no string-concatenated SQL exists in the codebase, so the standard SQL injection surface is closed.

### 6.4 Known gaps (out of scope for this build)
For transparency to reviewers: there is **no authentication/authorization**, no rate limiting, and no upload size cap on `/tickets/import`. These are acceptable for an educational build but would be prerequisites for any real deployment; auth would slot in as FastAPI dependencies on the router, and an upload cap would guard the `file.read()` in the import handler.

---

## 7. Performance Considerations

### 7.1 Classification cost
Classification is O(text length × keyword count) string matching in-process — effectively free and with no I/O. It never dominates request latency, and unlike an LLM call it adds no tail-latency variance or external-failure mode.

### 7.2 Query and pagination behavior
List queries push category/priority/status/customer/date filters into SQL `WHERE` clauses and use `ORDER BY created_at DESC` with `LIMIT/OFFSET` (`limit` capped at 500). One caveat worth flagging: **tag filtering is applied in Python after the page is fetched** (`tag in t.tags`), because tags are stored as a JSON column. This means the tag filter operates on the already-limited result window rather than the full table — correct for the current scale, but something to revisit (a proper JSON/array index or a join table) if tag search becomes a primary access pattern.

### 7.3 Bulk import
Import is synchronous and processes records sequentially, committing per ticket inside the request. For large files this holds the request open; it is simple and correct for the intended batch sizes but is the natural first candidate for batching commits or moving to a background job if throughput ever matters.

### 7.4 Concurrency and the SQLite threading trade-off (verified by tests)
This is the most consequential runtime trade-off in the system, and the test suite documents it explicitly.

Most tests run against an **in-memory SQLite database using `StaticPool`** — a single shared connection — which is fast and isolated. But the concurrency test (`test_concurrent_ticket_creation`, firing 25 simultaneous requests) deliberately does **not** use that setup. Instead it provisions a **file-based SQLite database with its own engine and a fresh session per request** (`connect_args={"check_same_thread": False, "timeout": 30}`).

The reason: **a single shared SQLite connection accessed concurrently from multiple threads can segfault.** SQLite connection objects are not safe to share across threads under concurrent access, and FastAPI dispatches sync endpoints across a threadpool. Using a file-based database with a per-request session sidesteps the shared-connection hazard (each thread gets its own connection), and the `timeout` lets writers wait for SQLite's single-writer lock rather than erroring immediately. The test confirms all 25 creates return `201` and all 25 rows are persisted.

The takeaway for operators: the app tolerates concurrent requests, but writes are serialized by SQLite's single-writer lock. Under genuinely high write concurrency the correct move is to point `DATABASE_URL` at a server-based database (e.g. PostgreSQL) — for which the code is already written against portable SQLAlchemy constructs.

---

## 8. Summary for Technical Leads

- **Shape:** a clean layered monolith — router → schemas/importers/classifier → repository → ORM → SQLite — with dependencies pointing inward.
- **Distinctive choices:** deterministic explainable classification (no LLM), an append-only decision audit log, provenance tracking on labels, and a security-hardened XML path via `defusedxml`.
- **Honest trade-offs:** SQLite's single-writer model, in-Python tag filtering on the page window, synchronous bulk import, and no auth — each with a clear, low-friction upgrade path when scale or production requirements demand it.
