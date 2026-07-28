---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-07-08T00:21:05+02:00
last-modified: 2026-07-28T19:04:43Z
---

# API Reference

Base URL: `http://localhost:8000`. Interactive Swagger docs are available at `/docs`
(and ReDoc at `/redoc`) once the server is running.

## Data models

### Ticket

```json
{
  "id": "3fa2c1e0-...-uuid",
  "customer_id": "cust-100",
  "customer_email": "demo@example.com",
  "customer_name": "Demo User",
  "subject": "Cannot log in to my account",
  "description": "I forgot my password and this is critical, I cannot access my account",
  "category": "account_access",
  "priority": "urgent",
  "status": "new",
  "created_at": "2026-07-07T12:00:00Z",
  "updated_at": "2026-07-07T12:00:00Z",
  "resolved_at": null,
  "assigned_to": null,
  "tags": ["login"],
  "metadata": { "source": "web_form", "browser": "Chrome", "device_type": "desktop" },
  "classification_confidence": 0.95,
  "classification_reasoning": "category 'account_access' matched keyword(s): ['login', 'password']. priority 'urgent' matched keyword(s): ['critical'].",
  "classification_keywords": ["login", "password", "critical"],
  "classification_source": "auto"
}
```

`category`: `account_access | technical_issue | billing_question | feature_request | bug_report | other`
`priority`: `urgent | high | medium | low`
`status`: `new | in_progress | waiting_customer | resolved | closed`
`metadata.source`: `web_form | email | api | chat | phone`
`metadata.device_type`: `desktop | mobile | tablet`

The `classification_*` fields are extensions beyond the base ticket model, needed to
persist Task 2's "store classification confidence" requirement; they are `null` until
a ticket has been auto-classified (on creation with `?auto_classify=true`, on import,
or via `POST /tickets/:id/auto-classify`), and `classification_source` flips to
`"manual"` if a human later sets `category`/`priority` directly via `PUT`.

### Error format

Validation errors (422) follow FastAPI/Pydantic's standard shape:

```json
{
  "detail": [
    {"loc": ["body", "customer_email"], "msg": "value is not a valid email address", "type": "value_error"}
  ]
}
```

Not-found and malformed-upload errors (404/400) return:

```json
{ "detail": "Ticket not found" }
```

---

## `POST /tickets`

Create a ticket.

**Query params:** `auto_classify` (bool, default `false`) — run the rule-based
classifier immediately after creation.

```bash
curl -X POST "http://localhost:8000/tickets?auto_classify=true" \
  -H "Content-Type: application/json" \
  -d '{
        "customer_id": "cust-100",
        "customer_email": "demo@example.com",
        "customer_name": "Demo User",
        "subject": "Cannot log in to my account",
        "description": "I forgot my password and this is critical",
        "tags": ["login"],
        "metadata": {"source": "web_form", "device_type": "desktop"}
      }'
```

Returns `201` with the created ticket, or `422` on validation failure.

---

## `POST /tickets/import`

Bulk import from CSV, JSON, or XML.

**Query params:** `format` (required: `csv|json|xml`), `auto_classify` (bool, default `false`)
**Body:** `multipart/form-data` with a `file` field.

```bash
curl -X POST "http://localhost:8000/tickets/import?format=csv" \
  -F "file=@data/sample_tickets.csv"
```

Returns `200` with a bulk summary — a malformed file (unparseable structure) returns
`400` instead; individual bad records inside an otherwise valid file are reported per
record without failing the batch:

```json
{
  "total": 50,
  "successful": 48,
  "failed": 2,
  "errors": [
    {"index": 12, "error": "customer_email: value is not a valid email address", "record": {"...": "..."}}
  ],
  "tickets": [ { "...": "created ticket objects..." } ]
}
```

**CSV shape** (nested fields flattened): `customer_id,customer_email,customer_name,
subject,description,category,priority,status,assigned_to,tags,metadata_source,
metadata_browser,metadata_device_type` — `tags` is comma-separated.

**JSON shape**: a top-level array of ticket objects (or `{"tickets": [...]}`), matching
the nested `Ticket` schema above.

**XML shape**: `<tickets><ticket>...</ticket></tickets>`, with `<tags>` as either
`<tag>x</tag>` children or comma-separated text, and a nested `<metadata>` element.

---

## `GET /tickets`

List tickets with optional filtering and pagination.

**Query params:** `category`, `priority`, `status`, `customer_id`, `tag`, `date_from`,
`date_to` (ISO dates), `limit` (default 50, max 500), `offset` (default 0).

```bash
curl "http://localhost:8000/tickets?category=billing_question&priority=high&limit=20"
```

Returns `200` with an array of tickets.

---

## `GET /tickets/:id`

```bash
curl "http://localhost:8000/tickets/3fa2c1e0-...-uuid"
```

Returns `200` with the ticket, or `404` if it doesn't exist.

---

## `PUT /tickets/:id`

Partial update — send only the fields you want to change.

```bash
curl -X PUT "http://localhost:8000/tickets/3fa2c1e0-...-uuid" \
  -H "Content-Type: application/json" \
  -d '{"status": "resolved", "assigned_to": "agent-7"}'
```

Returns `200` with the updated ticket, or `404` if it doesn't exist. Setting `status`
to `resolved` or `closed` stamps `resolved_at`; moving away from those clears it.
Setting `category` or `priority` manually marks `classification_source: "manual"`.

---

## `DELETE /tickets/:id`

```bash
curl -X DELETE "http://localhost:8000/tickets/3fa2c1e0-...-uuid"
```

Returns `204` on success, `404` if the ticket doesn't exist.

---

## `POST /tickets/:id/auto-classify`

Runs the rule-based classifier against the ticket's current subject/description,
persists the result onto the ticket, and writes an audit row to
`classification_logs`.

```bash
curl -X POST "http://localhost:8000/tickets/3fa2c1e0-...-uuid/auto-classify"
```

Returns `200`:

```json
{
  "category": "account_access",
  "priority": "urgent",
  "confidence": 0.95,
  "reasoning": "category 'account_access' matched keyword(s): ['login', 'password']. priority 'urgent' matched keyword(s): ['critical'].",
  "keywords_found": ["login", "password", "critical"]
}
```

Returns `404` if the ticket doesn't exist.
